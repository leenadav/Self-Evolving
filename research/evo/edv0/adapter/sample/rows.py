"""Sample-directory adapter (UNI-1 step 3, FILETYPE): reading only. Reads a drawn sample's rows.json as bytes and checks its sha256 against the registered one.
It parses nothing, asks no checker, writes no file, and holds no learning code."""
import hashlib


def read_item(path):
    with open(path, "rb") as f:
        return f.read()


def digest(b):
    return hashlib.sha256(b).hexdigest()


def rows_registered(raw, want_prefix):
    """True iff the sha256 of the rows.json bytes starts with the registered prefix."""
    return digest(raw).startswith(want_prefix)
