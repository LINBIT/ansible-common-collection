#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r'''
---
module: linbit_proxy_license
short_description: Fetch and write the DRBD Proxy license for a registered node
version_added: "0.9.7"
description:
  - Fetches the DRBD Proxy license file from the LINBIT customer portal
    for a node already registered with M(linbit.common.linbit_register_node).
  - Reads node identity (nodehash, cluster_id, contract_id, hostname, MAC addresses) from
    C(/var/lib/drbd-support/registration.json) written by registration.
  - Sends the MAC addresses saved at registration, because the portal accepts only the list the
    node registered with. Interfaces added later, such as bridges, do not change it. The module
    reads the MAC addresses from the network interfaces only when the file has none.
  - DRBD Proxy licenses are associated with clusters, not individual nodes. The module fetches
    the license of the cluster the node is registered in.
  - If the cluster has no DRBD Proxy license, the module saves no DRBD Proxy license.
  - Writes the decoded license to the configured destination path.
  - After the portal answers, with a license or without one, the module records the result in
    C(registration.json) and skips the API call while that record stands, unless O(force) is
    true. A failed fetch leaves the record as it was, so a node without one fetches again on the
    next run.
  - M(linbit.common.linbit_register_node) rewrites C(registration.json) at every registration,
    which clears the record, so a node that registers again gets its license fetched again.
options:
  dest:
    description:
      - Destination path for the DRBD Proxy license file.
      - Keep the default, which is where DRBD Proxy reads its license.
    type: path
    default: /etc/drbd-proxy.license
    required: false
  api_url:
    description: LINBIT API base URL.
    type: str
    default: https://api.linbit.com
    required: false
  force:
    description:
      - Fetch the license again even when the portal already answered for this registration.
    type: bool
    default: false
    required: false
notes:
  - Fully idempotent. Skips the API call once the portal answered for this registration, and
    fetches again when the saved license file is missing, unless O(force) is true.
  - Supports C(check_mode).
seealso:
  - module: linbit.common.linbit_register_node
author:
  - Ryan Ronnander (@rronnander)
'''

EXAMPLES = r'''
- name: Fetch the DRBD Proxy license to /etc/drbd-proxy.license
  linbit.common.linbit_proxy_license:

- name: Replace an expired DRBD Proxy license
  linbit.common.linbit_proxy_license:
    force: true
'''

RETURN = r'''
license_path:
  description: Path of the DRBD Proxy license file.
  type: str
  returned: always
'''

import base64
import json
import os
import tempfile

from ansible.module_utils.basic import AnsibleModule
from ansible.module_utils.urls import open_url

from urllib.error import HTTPError, URLError


REGISTRATION_FILE = '/var/lib/drbd-support/registration.json'
FETCHED_KEY = 'proxy_license_saved'
NO_LICENSE_ERROR_CODE = 1102
EXCLUDE_PREFIXES = ('vir', 'vnet', 'bond')


def get_mac_addresses():
    """Gather permanent Ethernet MAC addresses from sysfs."""
    macs = []
    net_dir = '/sys/class/net'

    if not os.path.isdir(net_dir):
        return macs

    for iface in sorted(os.listdir(net_dir)):
        if iface.startswith(EXCLUDE_PREFIXES):
            continue

        iface_path = os.path.join(net_dir, iface)

        # type == 1 means Ethernet
        try:
            with open(os.path.join(iface_path, 'type')) as f:
                if f.read().strip() != '1':
                    continue
        except (IOError, OSError):
            continue

        # addr_assign_type - 0 = permanent, 3 = set by dev_set_mac_address
        try:
            with open(os.path.join(iface_path, 'addr_assign_type')) as f:
                if int(f.read().strip()) not in (0, 3):
                    continue
        except (IOError, OSError, ValueError):
            continue

        try:
            with open(os.path.join(iface_path, 'address')) as f:
                mac = f.read().strip()
                if mac and mac != '00:00:00:00:00:00':
                    macs.append(mac)
        except (IOError, OSError):
            continue

    return macs


def record_fetch(module, reg, license_saved):
    """Record in the registration file that the portal answered, and return whether it changed."""
    if reg.get(FETCHED_KEY) is license_saved:
        return False

    reg[FETCHED_KEY] = license_saved
    tmp = None
    try:
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(REGISTRATION_FILE), prefix='.registration.')
        with os.fdopen(fd, 'w') as f:
            json.dump(reg, f, indent=2, sort_keys=True)
        module.atomic_move(tmp, REGISTRATION_FILE)
        os.chmod(REGISTRATION_FILE, 0o600)
    except Exception as e:
        module.fail_json(
            msg='Failed to record the portal answer in %s: %s' % (REGISTRATION_FILE, str(e)))
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)
    return True


def main():
    module = AnsibleModule(
        argument_spec=dict(
            dest=dict(type='path', default='/etc/drbd-proxy.license'),
            api_url=dict(type='str', default='https://api.linbit.com'),
            force=dict(type='bool', default=False),
        ),
        supports_check_mode=True,
    )

    dest = module.params['dest']
    api_url = module.params['api_url'].rstrip('/')
    force = module.params['force']

    try:
        with open(REGISTRATION_FILE) as f:
            reg = json.load(f)
    except (IOError, OSError):
        # linbit_register_node does not write the file in check mode
        if module.check_mode:
            module.exit_json(
                changed=True,
                license_path=dest,
                msg='Would fetch license to %s once the node is registered' % dest,
            )
        module.fail_json(
            msg='Registration data not found at %s - run linbit_register_node first' % REGISTRATION_FILE)
    except ValueError as e:
        module.fail_json(msg='Failed to parse %s: %s' % (REGISTRATION_FILE, str(e)))
    if not isinstance(reg, dict):
        module.fail_json(msg='%s does not hold a JSON object' % REGISTRATION_FILE)

    nodehash = reg.get('nodehash')
    if not nodehash:
        module.fail_json(msg='nodehash missing from %s' % REGISTRATION_FILE)

    record = reg.get(FETCHED_KEY)
    already_answered = record is False or (record is True and os.path.exists(dest))
    if not force and already_answered:
        module.exit_json(
            changed=False,
            license_path=dest,
            msg='The portal already answered for this registration',
        )

    # The portal accepts only the exact MAC list the node registered with
    macs = reg.get('mac_addresses')
    if isinstance(macs, str):
        macs = [mac.strip() for mac in macs.split(',') if mac.strip()]
    if not macs:
        macs = get_mac_addresses()
    if not macs:
        module.fail_json(msg='No permanent Ethernet MAC addresses found')

    payload = {
        'nodehash': nodehash,
        'mac_addresses': macs,
    }
    if reg.get('hostname'):
        payload['hostname'] = reg['hostname']
    if reg.get('contract_id'):
        payload['contract_id'] = int(reg['contract_id'])
    if reg.get('cluster_id'):
        payload['cluster_id'] = int(reg['cluster_id'])

    if module.check_mode:
        module.exit_json(
            changed=True,
            license_path=dest,
            msg='Would fetch license to %s' % dest,
        )

    url = api_url + '/v1/license-from-nodehash'
    headers = {
        'Content-Type': 'application/json',
        'User-agent': 'linbit_proxy_license-ansible-module',
    }

    try:
        response = open_url(
            url, method='POST',
            data=json.dumps(payload).encode('utf-8'),
            headers=headers, validate_certs=True, timeout=30,
        )
        result = json.loads(response.read())
    except HTTPError as e:
        body_text = ''
        try:
            body_text = e.read().decode('utf-8', errors='replace')
        except Exception:
            pass
        module.fail_json(
            msg='Proxy license API request failed: POST %s returned %d: %s' % (
                url, e.code, body_text))
    except URLError as e:
        module.fail_json(
            msg='Proxy license API request failed: POST %s: %s' % (url, str(e.reason)))
    except Exception as e:
        module.fail_json(
            msg='Proxy license API request failed: POST %s: %s' % (url, str(e)))

    if 'error' in result:
        error = result['error']
        if isinstance(error, dict) and error.get('code') == NO_LICENSE_ERROR_CODE:
            module.exit_json(
                changed=record_fetch(module, reg, False),
                license_path=dest,
                msg='The cluster of this node has no DRBD Proxy license',
            )
        module.fail_json(
            msg='Proxy license API returned error: %s' % json.dumps(result['error']))

    data = result.get('data', {})
    license_b64 = data.get('license_file_content')
    if not license_b64:
        module.fail_json(
            msg='Proxy license API response missing license_file_content: %s' % json.dumps(result))

    try:
        license_bytes = base64.b64decode(license_b64)
    except Exception as e:
        module.fail_json(msg='Failed to base64-decode license content: %s' % str(e))

    try:
        with open(dest, 'rb') as f:
            written = f.read() != license_bytes
    except (IOError, OSError):
        written = True

    if written:
        try:
            parent = os.path.dirname(dest)
            if parent and not os.path.isdir(parent):
                os.makedirs(parent, 0o755)

            fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, 'wb') as f:
                f.write(license_bytes)
        except (IOError, OSError) as e:
            module.fail_json(msg='Failed to write license to %s: %s' % (dest, str(e)))

    mode_fixed = os.stat(dest).st_mode & 0o777 != 0o600
    if mode_fixed:
        os.chmod(dest, 0o600)

    recorded = record_fetch(module, reg, True)
    module.exit_json(
        changed=written or mode_fixed or recorded,
        license_path=dest,
        msg='License written to %s' % dest if written else 'License at %s is current' % dest,
    )


if __name__ == '__main__':
    main()
