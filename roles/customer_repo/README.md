# customer_repo

Register nodes with the LINBIT customer portal and configure LINBIT package repositories.

This role uses the `linbit.common.linbit_register_node` module to authenticate against the LINBIT customer portal API, register nodes, and write the package repository configuration for each node's OS.

Use [my.linbit.com](https://my.linbit.com/) to manage credentials, nodes, and clusters.
See [packages.linbit.com](https://packages.linbit.com/) to register nodes manually using [`linbit-manage-node.py`](https://packages.linbit.com/public/linbit-manage-node.py).

Registration data is cached in `/var/lib/drbd-support/registration.json` for idempotency.
Force a new registration by setting `customer_repo_force_register: true`.

## Requirements

LINBIT customer portal credentials must be provided as Ansible variables (for example in `group_vars`, `host_vars`, or `--extra-vars`):

| Variable | Required | Description |
|---|---|---|
| `linbit_username` | yes | LINBIT portal username |
| `linbit_password` | yes | LINBIT portal password |
| `linbit_contract_id` | no | Contract ID; when it is unset, the role uses the newest (highest ID) active contract on the account; look up your contract IDs at [my.linbit.com](https://my.linbit.com/contracts) |
| `linbit_cluster_id` | no | Cluster ID; when it is unset, the role uses the cluster the node is already registered in, then the most recent cluster, then a new cluster when none exists; look up your cluster IDs at [my.linbit.com](https://my.linbit.com/contracts) (see [Clusters and DRBD Proxy licenses](#clusters-and-drbd-proxy-licenses)) |

If `linbit_username` or `linbit_password` is undefined or empty, the role prompts for it interactively at runtime.
It then also prompts for `linbit_contract_id` and `linbit_cluster_id` when they are not set, and an empty answer keeps the automatic choice.
Prompts run once regardless of how many hosts are in the play.
The password prompt is suppressed from Ansible output (`no_log: true`).
Without a terminal, as in CI or an agent's run, the prompts get no input, and the role stops before registering when the username or password is still empty.

### Clusters and DRBD Proxy licenses

Without `linbit_cluster_id`, a node joins the cluster the portal already has it in, or else the most recent cluster on the contract, or a new cluster when none exists.
The role registers the first host of the play on its own, then the others in parallel into the cluster that host got, so on a contract without a cluster they all join the one new cluster.
The portal associates each node with its cluster by the node's hostname and MAC addresses.
Setting `linbit_cluster_id`, even with `customer_repo_force_register: true`, does not move a node the portal has already registered.
To move a node, remove it from its cluster at [my.linbit.com](https://my.linbit.com/contracts), then run the role again with `customer_repo_force_register: true`.

DRBD Proxy licenses are associated with clusters, not individual nodes.
The role fetches the DRBD Proxy license of each node's cluster after registration, as `linbit-manage-node.py` does.
It asks the portal once per registration: a rerun asks again only after the node registers again, when the last fetch failed, or when the saved license file is missing.
To fetch a new or renewed license, run the role with `customer_repo_force_register: true`.
If the cluster has no DRBD Proxy license, the role saves no DRBD Proxy license.
Set `customer_repo_install_proxy_license: false` to skip the fetch.

> [!TIP]
> Set `linbit_cluster_id`, especially when you use DRBD Proxy.
> Without it, a new node can join a cluster that has no DRBD Proxy license.
> Find your cluster IDs, and which clusters have a DRBD Proxy license, at [my.linbit.com](https://my.linbit.com/contracts).

## Role variables

| Variable | Default | Description |
|---|---|---|
| `customer_repo_force_register` | `false` | Register the node again even if it is already registered, and fetch its DRBD Proxy license again |
| `customer_repo_el_minor` | `false` | Pin Enterprise Linux repo URLs to the specific minor version (for example `9.3`) rather than the major stream |
| `customer_repo_includes` | `[]` | List of glob patterns; only repos matching at least one pattern are enabled, empty list enables all repos |
| `customer_repo_default_excludes` | `['drbd-8*', 'drbd-9.0*', 'drbd-proxy-3*']` | Default repo exclusion patterns shipped by the collection; override to `[]` to disable |
| `customer_repo_user_excludes` | `[]` | User-defined repo exclusion patterns, merged with `customer_repo_default_excludes` |
| `customer_repo_staging` | `false` | Also write a supplemental staging repo file alongside the production repository file (see [Staging repositories](#staging-repositories)) |
| `customer_repo_staging_repos` | `['drbd-9']` | Anchored glob patterns selecting which repos go in the staging file |
| `customer_repo_install_proxy_license` | `true` | Fetch the DRBD Proxy license of the node's cluster with the `linbit.common.linbit_proxy_license` module, or write `drbd_proxy_license` when set (see [Clusters and DRBD Proxy licenses](#clusters-and-drbd-proxy-licenses)) |
| `customer_repo_proxy_license_path` | `/etc/drbd-proxy.license` | Destination path for the fetched DRBD Proxy license file |

### Staging repositories

LINBIT staging repositories are supplemental, not a mirror of production.
They ship only the small subset of packages under active testing, so the production repository must stay enabled for everything else to resolve.
Setting `customer_repo_staging: true` writes a second repo file (`linbit-staging.repo` on RPM distributions, `linbit-staging.sources` on Debian and Ubuntu) alongside the production repository file, containing staging versions of the repos matching `customer_repo_staging_repos`.
That pattern list is authoritative for the staging file: `customer_repo_default_excludes` and `customer_repo_user_excludes` do not apply to it, so a repo excluded in production can still be pulled from staging by adding it here.
Staging metadata is not signed consistently, so RPM staging sections are suffixed with `-staging` and set `repo_gpgcheck=0`, and APT staging sets `Trusted: yes`.

## Facts

| Fact | Values | Description |
|---|---|---|
| `linbit_repo_simulated` | `true`, `false` | `true` in check mode on a host without the LINBIT repository file, so the package manager cannot find LINBIT packages yet. `false` otherwise, including in check mode on a host that already has the repository. Plays that install LINBIT packages can skip them on `true` |

## Dependencies

None.

## Example playbook

Enable all available LINBIT repositories:

```yaml
- name: Register LINBIT nodes
  hosts: all
  any_errors_fatal: true
  become: true
  vars:
    linbit_username: 'myuser@example.com'
    linbit_password: 'secretpassword'
  tasks:
    - name: Register and configure LINBIT repos
      ansible.builtin.import_role:
        name: linbit.common.customer_repo
```

Store credentials with Ansible Vault:

```sh
ansible-vault create group_vars/all/vault.yaml
```

```yaml
# group_vars/all/vault.yaml (encrypted)
linbit_username: 'myuser@example.com'
linbit_password: 'secretpassword'
```

```sh
ansible-playbook playbook.yaml --ask-vault-pass
```

Exclude additional repositories (merged with default excludes):

```yaml
- name: Register LINBIT nodes
  hosts: all
  any_errors_fatal: true
  become: true
  tasks:
    - name: Register and configure LINBIT repos
      ansible.builtin.import_role:
        name: linbit.common.customer_repo
      vars:
        customer_repo_user_excludes:
          - 'pacemaker-*'
```

## License

MIT

## Author information

[LINBIT](https://linbit.com)
