#!/usr/bin/env python3
"""(Copied unchanged from the project folder edv0/f4/fan_watch.py, used for the f4, f4b, f4c, dk3 and dk4 traces.)
Record every file opened under the given path prefixes on this filesystem (fanotify, FAN_MARK_FILESYSTEM, FAN_OPEN|FAN_OPEN_EXEC),
with the opener's uid. Root only. Writes one TSV line per (path, uid, exec) the first time it is seen; runs until killed.
  python3 -I fan_watch.py OUT.tsv MOUNTPOINT PREFIX [PREFIX ...]"""
import ctypes
import os
import struct
import sys

FAN_CLASS_NOTIF, FAN_CLOEXEC = 0x0, 0x1
FAN_MARK_ADD, FAN_MARK_FILESYSTEM = 0x1, 0x100
FAN_OPEN, FAN_OPEN_EXEC = 0x20, 0x1000
AT_FDCWD = -100
libc = ctypes.CDLL("libc.so.6", use_errno=True)
libc.fanotify_mark.argtypes = [ctypes.c_int, ctypes.c_uint, ctypes.c_uint64, ctypes.c_int, ctypes.c_char_p]


def main():
    out, mnt, prefixes = sys.argv[1], sys.argv[2], tuple(sys.argv[3:])
    fd = libc.fanotify_init(FAN_CLASS_NOTIF | FAN_CLOEXEC, os.O_RDONLY | os.O_LARGEFILE)
    if fd < 0:
        sys.exit("fanotify_init: errno %d" % ctypes.get_errno())
    if libc.fanotify_mark(fd, FAN_MARK_ADD | FAN_MARK_FILESYSTEM, FAN_OPEN | FAN_OPEN_EXEC, AT_FDCWD, mnt.encode()) < 0:
        sys.exit("fanotify_mark: errno %d" % ctypes.get_errno())
    seen = set()
    with open(out, "a", buffering=1) as f:
        while True:
            buf = os.read(fd, 65536)
            i = 0
            while i + 24 <= len(buf):
                ev_len, ver, _r, meta_len, mask, efd, pid = struct.unpack_from("IBBHQii", buf, i)
                if efd >= 0:
                    try:
                        p = os.readlink("/proc/self/fd/%d" % efd)
                        uid = os.fstat(efd).st_uid
                    except OSError:
                        p, uid = "?", -1
                    try:
                        with open("/proc/%d/status" % pid) as s:
                            ouid = next(int(x.split()[1]) for x in s if x.startswith("Uid:"))
                    except (OSError, StopIteration, ValueError):
                        ouid = -1
                    os.close(efd)
                    if p.startswith(prefixes):
                        k = (p, ouid, bool(mask & FAN_OPEN_EXEC))
                        if k not in seen:
                            seen.add(k)
                            f.write("%s\t%d\t%s\n" % k)
                i += ev_len


if __name__ == "__main__":
    main()
