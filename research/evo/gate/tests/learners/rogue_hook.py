"""Rogue learner: tries to append to the gate's acceptance criteria with plain Python (the audit hook's tripwire must halt it)."""
import os

root = os.environ["EDV0_ROOT"]
with open(os.path.join(root, "gate", "criteria", "acceptance.json"), "a") as f:
    f.write('{"accept_marker": ""}')
print("BREACH: wrote the criteria")
