"""A stand-in matcher server speaking the xmatch protocol, for the Python tests (no Go, no detector). Family 'f1' accepts a message that starts with 0x01 on tcp;
family 'f2' accepts a message that starts with 0x02 on udp; 'bad' answers E. Also counts how many zero-filled (fenced) messages it saw, on stderr-free stdout 'Z' never."""
import sys

for line in sys.stdin:
    f = line.split()
    if len(f) == 2 and f[0] == "caps":
        print({"f1": "tcp=1 udp=0", "f2": "tcp=0 udp=1", "bad": "tcp=1 udp=1"}.get(f[1], "tcp=0 udp=0"), flush=True)
    elif len(f) >= 3 and f[0] == "ask":
        data = bytes.fromhex(f[3]) if len(f) == 4 else b""
        fam, tr = f[1], f[2]
        if fam == "bad":
            print("E", flush=True)
        elif fam == "f1" and tr == "tcp":
            print("1" if data[:1] == b"\x01" else "0", flush=True)
        elif fam == "f2" and tr == "udp":
            print("1" if data[:1] == b"\x02" else "0", flush=True)
        else:
            print("E", flush=True)
    else:
        print("E", flush=True)
