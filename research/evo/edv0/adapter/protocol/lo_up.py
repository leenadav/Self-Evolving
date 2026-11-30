"""Inside a fresh network namespace (`unshare -rn`), bring the loopback interface up, then exec the command. The namespace still has
no route out: only 127.0.0.1 works, which the detector's own server tests need. Usage: lo_up.py CMD [ARGS...]"""
import fcntl
import os
import socket
import struct
import sys

SIOCGIFFLAGS, SIOCSIFFLAGS, IFF_UP = 0x8913, 0x8914, 0x1


def lo_up():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        req = struct.pack("16sh", b"lo", 0)
        flags = struct.unpack("16sh", fcntl.ioctl(s.fileno(), SIOCGIFFLAGS, req))[1]
        fcntl.ioctl(s.fileno(), SIOCSIFFLAGS, struct.pack("16sh", b"lo", flags | IFF_UP))
    finally:
        s.close()


if __name__ == "__main__":
    lo_up()
    os.execvp(sys.argv[1], sys.argv[1:])
