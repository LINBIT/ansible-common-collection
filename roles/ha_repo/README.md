# ha_repo

Enable the distribution repository that provides the High Availability packages, such as Pacemaker, Corosync, booth and `resource-agents`.

> [!TIP]
> LINBIT customers get the High Availability packages from a LINBIT `pacemaker-*` repository (`pacemaker-2` on Enterprise Linux 8 and 9, `pacemaker-3` on Enterprise Linux 10).
> When one is enabled, the role leaves the distribution repositories untouched.

Several distributions ship these packages in a repository that is disabled by default or that needs a subscription.
Without a LINBIT `pacemaker-*` repository, the role enables the distribution repository:

| Distribution | Repository |
|---|---|
| AlmaLinux 8, Rocky Linux 8 | `ha` |
| AlmaLinux 9 and newer, Rocky Linux 9 and newer | `highavailability` |
| Oracle Linux | `ol<version>_addons` |
| Red Hat Enterprise Linux | `rhel-<version>-for-<architecture>-highavailability-rpms`, through `subscription-manager` |
| SUSE Linux Enterprise Server (SLES) | The High Availability extension, through `SUSEConnect` |
| Debian, Ubuntu, openSUSE Leap | None: the packages are in the default repositories |

On Red Hat Enterprise Linux and SLES, the role fails with an error message when it cannot enable the repository.

> [!NOTE]
> Oracle Linux 8, 9 and 10 have no `booth` or `booth-arbitrator` package in a supported repository.
> `ol<version>_addons` provides Pacemaker, Corosync and `pcs`, but not booth.

## Requirements

- On the Red Hat family, the `dnf-plugins-core` package, which provides `dnf config-manager`.
- On Red Hat Enterprise Linux, a registered system with a subscription that includes the High Availability Add-On.
- On SLES, a registered system with a High Availability subscription, or a registration code in `ha_repo_sle_ha_regcode`.

## Role variables

| Variable | Default | Description |
|---|---|---|
| `ha_repo_sle_ha_regcode` | `""` | SLES High Availability extension registration code. An empty value relies on an existing subscription |

## Dependencies

None.

## Example playbook

```yaml
- name: Enable the High Availability repository
  hosts: all
  any_errors_fatal: true
  become: true
  tasks:
    - name: Enable the High Availability repository
      ansible.builtin.import_role:
        name: linbit.common.ha_repo
```

## License

MIT

## Author information

[LINBIT](https://linbit.com)
