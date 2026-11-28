import sys; sys.path.insert(0, "/home/user/Self-Evolving/research/experiments/e1_loopback")
import harness, scen_c
harness.main(scen_c.S, out="manifest_c.jsonl", only=sys.argv[1:] or None)
