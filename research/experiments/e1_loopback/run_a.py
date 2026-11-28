import sys; sys.path.insert(0, "/home/user/Self-Evolving/research/experiments/e1_loopback")
import harness, scen_a
only = sys.argv[1:] or None
harness.main(scen_a.S, out="manifest_a.jsonl", only=only)
