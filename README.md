# LINBIT Common Collection

The `linbit.common` Ansible collection providing shared utilities for the [LINBIT®](https://linbit.com) Ansible collections:

- [`linbit.drbd`](https://github.com/LINBIT/ansible-drbd-collection)
- [`linbit.drbd_reactor`](https://github.com/LINBIT/ansible-drbd_reactor-collection)
- [`linbit.linstor`](https://github.com/LINBIT/ansible-linstor-collection)

Includes LINBIT customer portal registration, public package repository setup for Ubuntu LTS and Proxmox VE, non-LINBIT High Availability repository setup, [DRBD®](https://linbit.com/drbd/) Proxy license retrieval, and filter plugins that detect the running kernel.

## Requirements

- ansible-core 2.16 or newer
- Debian and Ubuntu targets need the `python3-debian` package for the [`deb822_repository`](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/deb822_repository_module.html) module that the `customer_repo`, `public_repo`, and `zfs_install` roles use to write APT sources.
  The roles install it from the distribution archive before the first repository task, so minimal cloud images that omit it work without preparation.

## Installation

Install the collection with the Ansible Galaxy command-line tool:

```bash
# Install from GitHub until published in Ansible Galaxy
ansible-galaxy collection install git+https://github.com/LINBIT/ansible-common-collection.git
```

You can also include it in a `requirements.yml` file and install it with `ansible-galaxy collection install -r requirements.yml`:

```yaml
collections:
  - name: linbit.common
    source: https://github.com/LINBIT/ansible-common-collection.git
    type: git
```

To upgrade to the latest available version:

```bash
# Upgrade from GitHub until published in Ansible Galaxy
ansible-galaxy collection install --upgrade git+https://github.com/LINBIT/ansible-common-collection.git
```

See [using Ansible collections](https://docs.ansible.com/ansible/latest/collections_guide/) for more details.

## Roles

| Role | Description |
|---|---|
| [`customer_repo`](roles/customer_repo/README.md) | Register nodes with the LINBIT subscription portal (`my.linbit.com`) |
| [`public_repo`](roles/public_repo/README.md) | Configure the LINBIT public APT repository for Ubuntu (PPA) and Proxmox VE |
| [`zfs_install`](roles/zfs_install/README.md) | Install OpenZFS packages and load the `zfs` kernel module across distributions |
| [`vdo_install`](roles/vdo_install/README.md) | Install the VDO userspace tools and load the VDO kernel module |
| [`ha_repo`](roles/ha_repo/README.md) | Enable the distribution High Availability repository unless a LINBIT `pacemaker-*` repository is enabled |

## Modules

| Module | Description |
|---|---|
| `linbit_register_node` | Register a node with the LINBIT customer portal API. Used internally by `customer_repo`; can also be invoked directly for advanced workflows. |
| `linbit_proxy_license` | Fetch the DRBD Proxy license file for a registered node. Reads identity from `/var/lib/drbd-support/registration.json` and POSTs to `https://api.linbit.com/v1/license-from-nodehash`. |

## Filter plugins

| Filter | Description |
|---|---|
| `is_pve` | Returns true when running on a Proxmox VE kernel (`'pve'` in `ansible_kernel`). Used to gate Proxmox-specific tasks. |
| `is_uek` | Returns true when running on an Oracle Linux UEK kernel (`'uek'` in `ansible_kernel`). Used to choose between RHCK and UEK kernel-devel packages. |
| `in_network` | Returns the addresses from a list that are inside the network of an address in CIDR notation, for IPv4 and IPv6. |
| `dkms_kernel_headers` | Returns the kernel header packages DKMS needs to build modules for the running kernel, for the Debian and Red Hat families and Proxmox VE. |

## Licensing

This collection is primarily licensed and distributed as a whole under the MIT License.
See [LICENSE](LICENSE) for the full text.

The files in the following directories use the GNU General Public License v3.0 or later, as the Ansible community package inclusion rules require.
See [LICENSES/GPL-3.0-or-later.txt](LICENSES/GPL-3.0-or-later.txt) for the full text.

- [`plugins/filter/`](plugins/filter/)

## Authors

Created in 2026 by [Ryan Ronnander](https://github.com/ryan-ronnander) on behalf of [LINBIT](https://linbit.com).

Inspired by earlier Ansible contributions from [Matt Kereczman](https://github.com/kermat), [Ryan Ronnander](https://github.com/ryan-ronnander), [Michael Troutman](https://github.com/emteelb), and [Devin Vance](https://github.com/dvance).
