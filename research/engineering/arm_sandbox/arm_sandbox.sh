#!/bin/sh
# D-060: run a programmatic arm child with no network and as uid/gid 65534.
# Gate-side only; this file is outside go/, so the product tree keeps no credential code (SR-60).
# Usage: arm_sandbox.sh <command> [args...]      (must be started as root)
#  - unshare --net: a fresh, empty network namespace (only a DOWN loopback; nothing to route through).
#  - setpriv: drops to uid/gid 65534 with no supplementary groups, and no_new_privs so nothing can regain privilege.
# Fails closed: if either step cannot be done the command is NOT run.
set -eu
[ "$(id -u)" = 0 ] || { echo "arm_sandbox: must run as root to enter a netns and drop to 65534" >&2; exit 126; }
[ "$#" -ge 1 ] || { echo "usage: arm_sandbox.sh <command> [args...]" >&2; exit 2; }
exec unshare --net setpriv --reuid=65534 --regid=65534 --clear-groups --no-new-privs -- "$@"
