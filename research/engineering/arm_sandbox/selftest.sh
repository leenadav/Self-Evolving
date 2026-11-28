#!/bin/sh
# Self-test for arm_sandbox.sh. Needs root. Prints one line per check and exits non-zero on any failure.
set -u
here=$(cd "$(dirname "$0")" && pwd); S="$here/arm_sandbox.sh"; fail=0
ok(){ echo "ok   $1"; }; bad(){ echo "FAIL $1"; fail=1; }
t=$(mktemp -d); chmod 755 "$t"
[ "$(id -u)" = 0 ] || { echo "SKIP: needs root"; exit 0; }
secret="$t/secret"; echo s > "$secret"; chmod 600 "$secret"
out=$("$S" id -u 2>&1);   [ "$out" = 65534 ] && ok "uid is 65534" || bad "uid: $out"
out=$("$S" id -g 2>&1);   [ "$out" = 65534 ] && ok "gid is 65534" || bad "gid: $out"
out=$("$S" id -G 2>&1);   [ "$out" = 65534 ] && ok "no supplementary groups" || bad "groups: $out"
out=$("$S" cat /proc/self/status 2>&1 | awk '/NoNewPrivs/{print $2}'); [ "$out" = 1 ] && ok "no_new_privs set" || bad "nnp: $out"
n=$("$S" sh -c "tail -n +3 /proc/net/dev | cut -d: -f1 | tr -d ' '" 2>&1); [ "$n" = lo ] && ok "only loopback exists (/proc/net/dev; /sys/class/net shows the mount-time netns)" || bad "interfaces: $n"
st=$("$S" ip -br link show lo 2>&1 | awk '{print $2}'); [ "$st" = DOWN ] && ok "loopback is down" || bad "lo state: $st"
"$S" python3 -c "import socket;s=socket.socket();s.settimeout(1);s.connect(('10.77.0.1',80))" >/dev/null 2>&1 && bad "TCP connect succeeded" || ok "TCP connect fails"
"$S" python3 -c "import socket;s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.sendto(b'x',('8.8.8.8',53))" >/dev/null 2>&1 && bad "UDP send succeeded" || ok "UDP send fails"
"$S" sh -c "cat '$secret'" >/dev/null 2>&1 && bad "read a root-only file" || ok "cannot read a root-only 0600 file"
"$S" sh -c "echo x > '$t/w'" >/dev/null 2>&1 && bad "wrote into a root-owned 755 dir" || ok "cannot write into a root-owned 755 dir"
mkdir "$t/o"; chmod 777 "$t/o"; "$S" sh -c "echo x > '$t/o/w'" && ok "can write into the prepared out dir" || bad "prepared out dir not writable"
"$S" sh -c 'exit 7' ; [ $? = 7 ] && ok "exit status is passed through" || bad "exit status"
su -s /bin/sh nobody -c "$S true" >/dev/null 2>&1 && bad "ran as non-root" || ok "refuses to run as non-root"
"$S" >/dev/null 2>&1; [ $? = 2 ] && ok "no command: usage error" || bad "no-command exit"
rm -rf "$t"; [ $fail = 0 ] && echo "arm_sandbox selftest: ok" || { echo "arm_sandbox selftest: FAILED"; exit 1; }
