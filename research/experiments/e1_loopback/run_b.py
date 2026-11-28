import sys; sys.path.insert(0, "/home/user/Self-Evolving/research/experiments/e1_loopback")
import harness, scen_b
harness.main(scen_b.S, out="manifest_b.jsonl", only=sys.argv[1:] or None)
