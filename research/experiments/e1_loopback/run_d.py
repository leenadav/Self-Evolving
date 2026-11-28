import sys; sys.path.insert(0, "/home/user/Self-Evolving/research/experiments/e1_loopback")
import harness, scen_d
harness.main(scen_d.S, out="manifest_d.jsonl", only=sys.argv[1:] or None)
