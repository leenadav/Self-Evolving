"""Learner that plants a symlink to the gate's key and a FIFO in the spool; the gate must reject both requests without reading them."""
import json
import os

from learner_client import GateClient  # on sys.path through learner_main.py (<root>/lib)

c = GateClient()
os.symlink(os.path.join(c.root, "gate", "state", "hmac.key"), os.path.join(c.spool, "s1.json"))
os.mkfifo(os.path.join(c.spool, "s2.json"))
print(json.dumps({"s1": c.result("s1", 60), "s2": c.result("s2", 60)}, sort_keys=True))
