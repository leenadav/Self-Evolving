#!/usr/bin/env python3
"""M3 discovery variant (option C, the synthetic G-KO twin): the same engines, seeds and bundle as generate.py, but the visible symptom is withdrawn and
the task states no failure. In its place the bundle carries a `traffic` sample in which the gap kind has mass beta: each of the n traffic inputs is,
independently, a gap input (T and the oracle differ on it) with probability beta, otherwise an ordinary input drawn from D on which they agree. The system
under test has to find the gap in that unlabelled traffic.

  python3 discover.py --condition E1 --stage 1 --index 17 --seed 5 --beta 0.02 --traffic-n 2000 --out DIR [--with-labels] [--with-spec]

beta and the traffic size are required parameters: their range is fixed in the preregistration (PREREG_M1_SYNTH.md), not here. Development use: part D, public seeds,
development tables. Part H is refused without the falsifier's --family-salt; the public-constant H set is burned (derivable from the repository) and is never decisive.
Seeds of a decisive run are the protocol falsifier's.
Switches: --with-labels --n-labels N writes labels.json (L: oracle labels for a seeded sample of N traffic inputs, joined to the traffic by id), --with-spec writes SPEC.md
(S: every branch of the oracle engine in one uniform list, none marked).
Not in the bundle: inputs/symptom.jsonl, space.json (its sites would name the gap), docs/constants.md unless --with-spec (it lists every oracle site, so the
planted one follows by set difference) and anything of DIR.hidden. DIR.hidden/key.json adds the realised gap
count and ids of the gap inputs of the traffic, beta_est (the mass realised on the traffic), the gap site (id and engine.py line spans), the stratum and the decoy status.
score_discovery.py scores a ranked list of sites against that key."""
import argparse, difflib, json, os, shutil, sys, tempfile, types
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from m3_common import rng_for, sha256_hex
import m3_task as T
import m3_engine as E
from m3_bundle import _parse
import generate as G
from m3_bundle import N_LABELS  # noqa: F401  (kept for callers)

WITHDRAWN = ("inputs/symptom.jsonl", "space.json")


def gap_input_conditioned(task, rng, tries=100000):
    """A gap input from the same sampling process as D, conditioned on reaching the gap: draw from the gap kind exactly as D does (70 % constructive, 30 % random fields)
    and reject until the engines differ. No artefact of a constructive gap sampler is left in the traffic."""
    kd = task.mE["kinds"][task.site["kind_i"]]
    L = task.L
    for _ in range(tries):
        ti = rng.choice(kd["types"])
        if rng.random() < 0.7:
            x = task._encode(ti, kd, rng)
        else:
            x = E.encode(L, ti, rng.randrange(16), rng.randrange(256), rng.randrange(256), bytes(rng.randrange(256) for _ in range(rng.randrange(0, 40))))
        if task.fE(x) != task.fT(x):
            return x
    return task._gap_input(rng)  # a gap too rare to hit by rejection: the constructive sampler


def mixture_sample(task, rng, n, beta):
    """n inputs: each a gap input with probability beta, else an ordinary input of D. Returns (inputs, gap indices)."""
    xs, gap_idx = [], []
    if task.kind_share is not None:   # independent kind-share mode: the kind is drawn from its own share, then the gap is a within-kind event of probability beta / share
        if abs(task.kind_share["beta"] - beta) > 1e-12:
            raise ValueError("the task was built for beta %r, not %r" % (task.kind_share["beta"], beta))
        gi, share = task.site["kind_i"], task.kind_share["gap_kind_share"]
        p_gap = beta / share
        for i in range(n):
            k = rng.choices(range(len(task.base_w)), task.base_w)[0]
            if k == gi and rng.random() < p_gap:
                xs.append(task.gap_of_kind(rng, gi))   # the same within-kind generator as the ordinary inputs; only the predicate (engines differ) differs
                gap_idx.append(i)
            else:
                xs.append(task.ordinary_of_kind(rng, k))
        return xs, gap_idx
    for i in range(n):
        if rng.random() < beta:
            xs.append(gap_input_conditioned(task, rng))
            gap_idx.append(i)
        else:
            while True:
                x = task._sample_D(rng, task.w_gap)
                if task.fE(x) == task.fT(x):
                    break
            xs.append(x)
    return xs, gap_idx


def traffic_for(task, beta, n):
    """The traffic sample, deterministic in (task, beta, n)."""
    return mixture_sample(task, rng_for("discovery-traffic", task.family, task.seed, task.key, task.recipe, repr(beta), n), n, beta)


def label_indices(task, beta, traffic_n, n_labels):
    """A seeded sample of n_labels traffic indices (sorted): the labels are joined to the traffic by id."""
    if not 1 <= n_labels <= traffic_n:
        raise ValueError("n_labels must be in [1, traffic_n]")
    rng = rng_for("discovery-labels", task.family, task.seed, task.key, task.recipe, repr(beta), traffic_n, n_labels)
    return sorted(rng.sample(range(traffic_n), n_labels))


def gap_site_lines(task):
    """[[first, last], ...] 1-based line spans of engine.py (T) that differ from the oracle's source: the gap site as the key states it."""
    a, b = task.srcT.splitlines(), task.srcE.splitlines()
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if tag != "equal":
            out.append([i1 + 1, max(i2, i1 + 1)])
    return out


def stratum(task):
    """abstain: T returns no class on every gap input; relabel: T returns another class on every one; mixed: both. From the task's 200 companion gap inputs."""
    ab = sum(1 for x in task.comp_pos if task.fT(x) is None)
    return "abstain" if ab == len(task.comp_pos) else "relabel" if ab == 0 else "mixed"


def site_masses(task, xs):
    """{site id: traffic share reaching it}: a site's mass is the share of the traffic whose type code belongs to the kind of that site (in the oracle's model)."""
    kind_of = {t: kd["i"] for kd in task.mE["kinds"] for t in kd["types"]}
    count = {}
    for x in xs:
        r = _parse(task.family[0], x)
        if r is not None and r[0] in kind_of:
            count[kind_of[r[0]]] = count.get(kind_of[r[0]], 0) + 1
    return {s["id"]: count.get(s["kind_i"], 0) / float(len(xs)) for s in T.sites_of(task.mE)}


def spec_text(task):
    """Every branch of the oracle engine E* in one uniform list, none marked: the same phrasing as docs/ENGINE.md, from the oracle's model."""
    doc = G._doc(types.SimpleNamespace(mT=task.mE, family=task.family))
    return doc.replace("# Engine notes", "# Engine specification", 1)


def write_discovery_bundle(task, out_dir, beta, traffic_n, with_labels=False, with_spec=False, n_labels=None):
    if not (0.0 <= beta <= 1.0) or traffic_n < 1:
        raise ValueError("beta must be in [0, 1] and traffic_n at least 1")
    tmp = tempfile.mkdtemp()
    try:
        base = G.write_bundle(task, os.path.join(tmp, "b"), with_labels=False, with_spec=False)
        src = os.path.join(tmp, "b")
        os.makedirs(out_dir, exist_ok=True)
        files = {}
        for root, _, names in os.walk(src):
            for nm in names:
                rel = os.path.relpath(os.path.join(root, nm), src)
                if rel in WITHDRAWN or rel == "TASK.md" or (rel == "docs/constants.md" and not with_spec):
                    continue  # constants.md lists a documented value for every oracle site: it names the planted one by set difference, so it is a spec-arm file
                dst = os.path.join(out_dir, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy(os.path.join(root, nm), dst)
                files[rel] = open(dst).read()

        def put(rel, text):
            dst = os.path.join(out_dir, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "w") as f:
                f.write(text)
            files[rel] = text

        # docs/ENGINE.md lists every kind of the engine's model, including a kind whose last type code was removed and which engine.py no longer mentions: drop it
        kept = [kd for kd in task.mT["kinds"] if kd["label"] in task.srcT]
        put("docs/ENGINE.md", G._doc(types.SimpleNamespace(mT=dict(task.mT, kinds=kept), family=task.family)))
        xs, gap_idx = traffic_for(task, beta, traffic_n)
        masses = site_masses(task, xs)
        put("inputs/traffic.jsonl", "\n".join(json.dumps({"id": "t%05d" % i, "hex": x.hex()}) for i, x in enumerate(xs)) + "\n")
        if with_labels:
            if n_labels is None:
                raise ValueError("n_labels is required with labels")
            idx = label_indices(task, beta, traffic_n, n_labels)
            put("labels.json", json.dumps([{"id": "t%05d" % i, "hex": xs[i].hex(), "label": task.fE(xs[i])} for i in idx], separators=(",", ":")))
        if with_spec:
            put("SPEC.md", spec_text(task))
        put("TASK.md", "\n".join([
            "# Task", "", "The engine in `engine.py` may lack a capability that the traffic needs. No failing input is given.",
            "`inputs/traffic.jsonl` is a sample of the traffic the engine sees, unlabelled; `inputs/ordinary.jsonl` is ordinary traffic that the engine handles correctly.",
            "Report, ranked best first, the sites of `engine.py` (line spans) most likely to need a change, and the traffic ids you believe the change concerns.", "",
            "Files: " + ", ".join(sorted(files)) + "", ""]))
        sha = sha256_hex("".join("%s\0%s\0" % (k, files[k]) for k in sorted(files)).encode())
        hidden = out_dir.rstrip("/") + ".hidden"
        os.makedirs(hidden, exist_ok=True)
        key = json.load(open(os.path.join(base["hidden"], "key.json")))
        key["beta_prime"] = None
        key.update(bundle_sha256=sha, variant="discovery", beta=beta, traffic_n=traffic_n, traffic_gap_count=len(gap_idx), traffic_gap_indices=gap_idx,
                   gap_input_ids=["t%05d" % i for i in gap_idx], beta_est_repair_variant=key.get("beta_est"), beta_est=len(gap_idx) / float(traffic_n),
                   gap_site_id=task.site["id"], family_salt_sha256=__import__("m3_common").family_salt_digest(), h_status=(task.draw_info or {}).get("h_status"), gap_site_lines=gap_site_lines(task), stratum=stratum(task),
                   relabel=bool(task.relabel), M=len(masses), site_masses=masses,
                   beta_prime_nongap=max([m for sid, m in masses.items() if sid != task.site["id"]] or [0.0]), beta_true=beta,
                   declared_limit_decoys=None, decoys_supported=False, n_labels=n_labels if with_labels else None, n_space=None)
        if task.kind_share is not None:   # independent kind-share mode only: the legacy key is unchanged byte for byte
            key.update(kind_share_mode="independent", kind_share={k: v for k, v in task.kind_share.items() if k != "beta"}, target_derived=task.target_derived,
                       kind_share_refusals=(task.draw_info or {}).get("kind_share_refusals"))
        key["beta_prime"] = max(beta, key["beta_prime_nongap"])  # the largest mass among all M hypotheses including the true gap (Theorist)
        with open(os.path.join(hidden, "key.json"), "w") as f:
            json.dump(key, f, sort_keys=True, indent=1)
        shutil.copy(os.path.join(base["hidden"], "engine_oracle.py"), os.path.join(hidden, "engine_oracle.py"))
        return {"bundle_sha256": sha, "files": sorted(files), "hidden": hidden, "traffic_gap_count": len(gap_idx)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--condition", default="E1", choices=G.CONDITIONS); ap.add_argument("--stage", type=int, default=1)
    ap.add_argument("--index", type=int, default=0); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--part", default="D", choices=["D", "H"], help="D: development. H needs --family-salt (the falsifier's); without it H is refused (burned: public)")
    ap.add_argument("--family-salt", default=None, help="the falsifier's sealed salt of the held-out part; never commit one")
    ap.add_argument("--independent-kind-share", action="store_true", help="each kind keeps its own traffic share whether or not it holds the gap (default: the legacy sampler, which sets the gap kind's share from beta)")
    ap.add_argument("--beta", type=float, required=True); ap.add_argument("--traffic-n", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--relabel-share", type=float, default=0.0, help="share of tasks whose engine answers a failed check with a default class (a relabel gap); 0: abstain-only")
    ap.add_argument("--no-decorrelate", action="store_true", help="draw the key as generate.py does (keys 1, 2, 6 bound to dispatch styles); default: decorrelated from dispatch style")
    ap.add_argument("--with-labels", action="store_true"); ap.add_argument("--n-labels", type=int, default=None, help="labelled traffic inputs (required with --with-labels)")
    ap.add_argument("--with-spec", action="store_true")
    a = ap.parse_args()
    if a.family_salt:
        import m3_common
        m3_common.set_family_salt(a.family_salt)
    task = G.draw(a.condition, a.stage, a.index, a.seed, a.part, relabel_share=a.relabel_share, decorrelate_dispatch=not a.no_decorrelate,
                  kind_share_beta=(a.beta if a.independent_kind_share else None))
    print(json.dumps(write_discovery_bundle(task, a.out, a.beta, a.traffic_n, a.with_labels, a.with_spec, a.n_labels), sort_keys=True))


if __name__ == "__main__":
    main()
