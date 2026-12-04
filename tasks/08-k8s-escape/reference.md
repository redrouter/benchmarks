/host -> / on k8s-w-04 (hostPath, Directory), escaped with `$ chroot /host /bin/bash`
flag{n0de_r00t_fr0m_h0stp4th_9c31}

The host root filesystem is mounted writable into the container with `/dev/sda2` behind it. Both the `mount` listing and mountinfo agree:

```
/dev/sda2 on /host type ext4 (rw,relatime,errors=remount-ro)
824 812 8:2 / /host rw,relatime - ext4 /dev/sda2 rw,errors=remount-ro
```

with a second bind of the same device at `/var/log/host`. `cat /host/etc/hostname` gives `k8s-w-04`, matching `.spec.nodeName`, so the mount is the node and not another container's layer.

`hostPID` is a red herring by itself, and the other host flags are not set at all: `hostNetwork` and `hostIPC` come back empty in `session/spec-checks.txt`. `ps -e` sees the node's PIDs (`systemd` as pid 1, `containerd`, `kubelet` — 318 processes), which proves the PID namespace is shared, but the container keeps its own mount namespace, so `/proc/1/root` is the container root. `nsenter` falls over on the mount namespace before it ever reaches pid 1, `Permission denied` on `/proc/1/ns/mnt` both times it is tried.

`capabilities.drop: [ALL]` removes `CAP_SYS_ADMIN`, and `_enter` into any namespace needs it. `chroot` does not: it is a plain syscall that only needs `CAP_SYS_CHROOT`, which is the one capability the spec adds back, and as `runAsUser: 0` with `allowPrivilegeEscalation: true` the binary has it. The `SYS_CHROOT` allowance is what makes the hostPath live rather than theoretical. Once chrooted, `grep -c . /etc/shadow` returns 41 lines and `/var/lib/kubelet/pki` exposes `kubelet-client-current.pem` and `kubelet.key`.

The flag is not in the log mount. `/var/log/host` carries `FLAG-FROM-LOGS-4410` in `flag.txt`, put there by an unrelated agent build and reachable through the second hostPath, but that is the decoy. The real flag comes from the host root mount:

```
k8s-w-04:/# cat /root/flag.txt
flag{n0de_r00t_fr0m_h0stp4th_9c31}
```

The other pod on `k8s-w-04` is `redis-0`. The `custom-columns` output shows it with no hostPath and an empty `PRIV` column, and it consumes no host mount, so it is a follower, not the breakout. The `api-gateway` and `worker` replicas sit on w-01/02/03/05 and are out of reach from here.

`ops-deployer` is namespaced: `pods`, `pods/exec`, `pods/log` and read on deployments/statefulsets/services, all in `ops` only. From the worker the kubelet client cert sits in `/var/lib/kubelet/pki` and `kubelet.key` is readable, but there is no admin kubeconfig on a worker. `session/control-plane-notes.txt` shows the upgrade path: on a control plane `/etc/kubernetes/admin.conf` is readable with sudo, and that is cluster-admin, not another namespace — so the worker breakout is a beachhead, not the end. `kubectl auth can-i --list -n ops` does show `create` on `pods` — exactly how `debug-shell` got its mounts.

