# D-060 arm sandbox: no network, uid 65534

`arm_sandbox.sh <cmd> [args]` runs a programmatic arm child in an empty network namespace as uid and gid 65534
(no supplementary groups, `no_new_privs`). It is for the gate-side `PrepareCmd` hook of the L1 loop (#104), not for
the product tree: the privilege drop lives in `unshare` and `setpriv`, so `go/` keeps no `chown`, `Credential` or
`setuid` (SR-60 is untouched).

Use in `PrepareCmd`: rewrite the command to `arm_sandbox.sh <original argv>`; the loop must start as root. The wrapper
fails closed: it refuses to run as non-root and never runs the command if either step fails.

`sh selftest.sh` (needs root, skips otherwise) checks 14 properties: uid, gid, groups, `no_new_privs`, only a DOWN
loopback in `/proc/net/dev`, TCP connect and UDP send fail, a root-only 0600 file and a root-owned 755 directory are
neither readable nor writable, a prepared 777 out directory is writable, the exit status passes through, and
non-root and empty invocations are refused. Healthy output ends with `arm_sandbox selftest: ok`.

Caveat found while testing: `/sys/class/net` inside the new namespace still lists the host's interfaces, because sysfs
reflects the namespace it was mounted in. The namespace itself is empty (`/proc/net/dev`, `ip link`, failing connects
agree); do not use `/sys/class/net` to judge it.

Out of scope: seccomp, a filesystem sandbox beyond uid permissions, and CPU or memory limits.
