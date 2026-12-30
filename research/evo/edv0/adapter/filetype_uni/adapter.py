"""FILETYPE adapter (UNI-FT): the only field-specific code for the file-kind field (FILETYPE-8/10/11). It
  - reads a sample (SUPPLIED, U3): rows.json and, per row, the first HEAD bytes of files/<id>.bin, exactly as the old load() did
    (PR #545 c8b5a0b5, adapter/filetype/run.py load(): json.load of rows.json, f.read(4096) per file);
  - asks the checker: in this field the checker is the person who names a file's kind, which the old runs played back from the sample's
    own label (the old line "heard[k].update({S[c][j]: R[S[c][j]]["y"] ...})", "the only place where labels are heard"). Here every
    such answer goes through the core's budgeted, counted, ledgered Checker; an item is the file's id;
  - makes no changed copies (the field's files are fixed by the sample) and supplies no rule kinds (the field's rules are the old
    engine's own string rules, learned by the plug-in, learners/filetype/plugin.py).
It holds no learning code: no search, no fitting, no scoring, no thresholds. Import allowlist: tests/test_unified_adapter.py (field "filetype_uni")."""
import hashlib
import json

from core.questions import Checker

HEAD = 4096        # bytes of each file that are read, as the old load() (adapter/filetype/run.py, HEAD = 4096)


def read_item(path):
    """An item file of this field is read as raw bytes (U3)."""
    with open(path, 'rb') as f:
        return f.read()


def read_sample(d):
    """SUPPLIED reading (U3): (rows, the first HEAD bytes of each row's file), the same values as the old load(d)."""
    rows = json.loads(read_item(d + "/rows.json"))
    return rows, [read_item(d + "/files/%s.bin" % r["id"])[:HEAD] for r in rows]


class LabelAnswers:
    """Raw transport to the field's checker (answer type str: the kind's name). `label` maps a file id to the answer the person gave,
    which the runner builds from the sample (FILETYPE-10: the row's "y"; FILETYPE-8/11: kind(y)); the adapter does not choose it."""
    def __init__(self, label):
        self.label, self.calls = label, 0

    def answer(self, part):
        self.calls += 1
        return [self.label[i] for i in part]

    def close(self):
        pass


class FiletypeAdapter:
    """The file-kind field."""
    field = 'filetype_uni'

    def __init__(self, label):
        self.label = dict(label)
        self.read = read_sample
        self.mutate = None          # no changed-copy maker: the files are fixed by the sample
        self.menu = None            # no rule kinds: the rules are the old engine's string rules, inside the plug-in

    def checker(self, budget=None):
        """The budgeted, counted, ledgered way to hear a file's kind. Key: 16 hex of sha256 of the file id."""
        return Checker(LabelAnswers(self.label), budget, lambda i: hashlib.sha256(i.encode()).hexdigest()[:16], answer_type=str)

    def ablated(self):
        """U6: no rule kinds and no field-aimed copy makers, so the ablated adapter is the same adapter."""
        return FiletypeAdapter(self.label)
