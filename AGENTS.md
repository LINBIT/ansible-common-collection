# AGENTS.md

`linbit.common` holds the roles, modules and filter plugins the other LINBIT collections share.
Its roles set up the LINBIT package repositories, through the LINBIT portal or the public repositories.
Optional roles install OpenZFS and VDO for storage pools that use them, and `customer_repo` can also fetch a DRBD Proxy license.
`ha_repo` enables the distribution High Availability repository for the roles that install Pacemaker packages or `resource-agents`.

## Roles

### `customer_repo`

Registers the node with the `linbit_register_node` module.
With `customer_repo_install_proxy_license: true`, it writes the license from `drbd_proxy_license` if set.
Otherwise, it fetches the license with `linbit_proxy_license`, once per registration.
Set `linbit_username` and `linbit_password` before an unattended run: without a terminal its prompts get no input, and the role stops when either is empty.

### `public_repo`

Dispatches by `ansible_facts['distribution']`: Debian for Proxmox VE, Ubuntu for the PPA.
On plain Debian it warns and still configures the Proxmox VE repository, which a Debian QDevice host in a Proxmox VE cluster needs.
`drbd_install` and later roles are untested there.

## Filter plugins

- `is_pve`: Proxmox VE detection in `linbit.common` and `linbit.drbd` task conditions and variable expressions.
- `is_uek`: gates the UEK-only steps: the running kernel's `kernel-uek-modules` prerequisite in `linbit.drbd.drbd_install`, the `gcc-toolset` DKMS path in `zfs_install`, and the `install-uek.yml` path in `vdo_install`.
- `dkms_kernel_headers`: supplies the header package names to `linbit.drbd.drbd_install`, `linbit.drbd_reactor.scst_install` and `zfs_install`.
- `in_network`: checks subnets in the `linbit.linstor` `ha_gateway` and `ha_database` roles.

## Modules

- Both modules use only the Python standard library and `ansible.module_utils`.
- `linbit_register_node` caches the registration in `/var/lib/drbd-support/registration.json` for idempotency. `linbit_proxy_license` reads the node identity from that file and fails if the node is not registered.
- `linbit_proxy_license` sends the node hash and the MAC addresses saved in `registration.json` to `https://api.linbit.com/v1/license-from-nodehash`, and records the answer in that file.
- The API accepts a node hash only with the exact MAC list it was registered with, and answers `no valid nodehash` (code 1101) to any other list.
- A DRBD Proxy license belongs to a cluster ID, not a contract. When the cluster has none, the API answers `no license found` (code 1102), which the module treats as success.

## Conventions

- **File naming**: Ansible filenames use dashes (`vars/ubuntu-24.yml`). Underscores only for role names, variable names, and files Ansible requires by name (`tasks/main.yml`, `defaults/main.yml`, `vars/main.yml`, `handlers/main.yml`).
- **Documentation style**: no em dashes. Use `:` between label and description in lists, and `,` or `.` in prose. Write one sentence per line in README prose paragraphs.
- **Admonitions**: READMEs use GitHub alerts (`> [!NOTE]`, `> [!TIP]`, `> [!IMPORTANT]`, `> [!WARNING]`).
- **Option references**: role argument specs and plugin docs name an option of the same role or plugin as `O(name)`, never `C(name)`. The antsibull-docs CI job fails on `C()` for a role's own option.
- **README examples**: use `hosts: all` as the placeholder.
- **Handlers**: set `listen: snake_case_name` and notify that key. The handler `name:` is prose.
- **Tags**: a single tag stays inline (`tags: linstor`). Multiple tags use a YAML list.
- **Network retry**: package installs, including RPMs from a URL, use `register: <name>`, `until: <name> is succeeded` and `retries: 3`. Fetches (`get_url`, `uri`, `apt: deb: <URL>`, modules that call LINBIT, Galaxy or GitHub) use the same three keys and add `delay: 10`. `retries` and `delay` do nothing without `until`.
- **High Availability repository**: the logic that enables the distribution High Availability repository lives only in `linbit.common.ha_repo`. `linbit.drbd_reactor.resource_agents_distro` includes it before it installs `resource-agents`.
- **ZFS and VDO**: install logic lives only in `linbit.common.zfs_install` and `linbit.common.vdo_install`. Roles that need them include them behind their own toggle (`satellite_install_zfs`, `satellite_install_vdo` in `linbit.linstor.satellite_install`).
- **Changelog**: each user-visible change gets an [antsibull-changelog](https://github.com/ansible-community/antsibull-changelog) fragment in `changelogs/fragments/`. Commits are merged without squashing, so each commit stands alone and carries its own fragment.

## SPDX headers

The license depends only on the folder a file sits in:

| Path | Contents | License |
|---|---|---|
| `plugins/action/` | Action plugins | GPL-3.0-or-later |
| `plugins/doc_fragments/` | Shared module documentation | GPL-3.0-or-later |
| `plugins/filter/` | Jinja filter plugins | GPL-3.0-or-later |
| `plugins/lookup/` | Lookup plugins | GPL-3.0-or-later |
| `plugins/plugin_utils/` | Shared plugin code | GPL-3.0-or-later |
| `plugins/modules/` | Modules | MIT |
| `plugins/module_utils/` | Shared module code | MIT |
| Everything else | Roles, playbooks, templates | MIT |

> [!IMPORTANT]
> Action, filter and lookup plugins must be GPL-3.0-or-later for a collection to join the Ansible community package. The plugin utilities and doc fragments in `plugins/` follow them. Galaxy accepts either license, so no Galaxy check catches a wrong one. Never change one of these files to MIT.

The [Ansible collection requirements](https://docs.ansible.com/ansible/latest/community/collection_contributors/collection_requirements.html#collection-licensing-requirements) set this split.

Start every new file in a GPL-3.0-or-later folder with this block.
`ansible-test sanity` (`validate-modules:missing-gplv3-license`) matches the second line, so keep it:

```python
# SPDX-License-Identifier: GPL-3.0-or-later
# GNU General Public License v3.0+ (https://www.gnu.org/licenses/gpl-3.0.txt)
# Non-module plugins run in the Ansible controller process and must be
# GPL-3.0-or-later per the Ansible community package inclusion rules.
# The rest of the linbit.* collections remain MIT-licensed.
```

Every other file starts with `# SPDX-License-Identifier: MIT`, or `{# SPDX-License-Identifier: MIT #}` in a Jinja template.

Exceptions:

- `changelogs/changelog.yaml` is generated and has no header.

## Dependency floors

- `requires_ansible: '>=2.16.0'` is a hard floor.
- This collection requires community.general `'>=11.0.0'` in `galaxy.yml`. community.general 11 requires ansible-core 2.16, so do not lower `requires_ansible`.
- Upper bounds belong in a consumer's `requirements.yml`, never in `galaxy.yml`. community.general 12 requires ansible-core 2.17, which drops Python 3.6 managed nodes (RHEL 8 era).
- CI runs `ansible-test sanity` on ansible-core 2.16, 2.20 and 2.22.

## EL 8 managed nodes

If any host in the inventory runs EL 8, use ansible-core 2.16 on the control node.
You can install it in a Python virtual environment, for example:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install 'ansible-core>=2.16,<2.17'
```

ansible-core 2.17 and later require Python 3.7 or later on managed nodes.
EL 8 runs Ansible modules with Python 3.6, the only Python version there with dnf bindings.
A newer Python interpreter on the node does not work around this requirement.

- Install the `ansible-core` package, not `ansible`. The Ansible 9 package bundles community.general 8, which is below this collection's minimum version.
- Keep community.general below version 12. Version 12 requires ansible-core 2.17.

## SUSE

- SLES 16 has no service packs, so `customer_repo` maps SLES and openSUSE Leap 16 to `sles{version}` (`sles16.0`) and earlier releases to `sles{major}-sp{minor}`.
- Role `meta/main.yml` lists SUSE as `SLES` `"16"`, with a comment that it covers openSUSE Leap 16. ansible-lint `schema[meta]` rejects `opensuse` versions newer than `15.5`.

## Related LINBIT collections

| Collection | Source |
|---|---|
| `linbit.common` | [LINBIT/ansible-common-collection](https://github.com/LINBIT/ansible-common-collection) |
| `linbit.drbd` | [LINBIT/ansible-drbd-collection](https://github.com/LINBIT/ansible-drbd-collection) |
| `linbit.drbd_reactor` | [LINBIT/ansible-drbd_reactor-collection](https://github.com/LINBIT/ansible-drbd_reactor-collection) |
| `linbit.linstor` | [LINBIT/ansible-linstor-collection](https://github.com/LINBIT/ansible-linstor-collection) |

### LINBIT collection dependencies

None.
