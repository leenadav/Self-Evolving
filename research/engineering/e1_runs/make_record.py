import json,os,sys,hashlib,shutil,glob,datetime
import argparse
ap=argparse.ArgumentParser(description="E1 record builder: per-run manifests, cell table, reference_check.json sha256 stored per run and verified on read")
ap.add_argument("out"); ap.add_argument("--work",default="/tmp/e1run/w"); ap.add_argument("--base-record",default="/tmp/e1run/RECORD_R_NONE.json"); ap.add_argument("--seeds-file",default="/mnt/project-files/e1_seeds_engineer/seeds_private.json")
ap.add_argument("--reference-arm",default="R-none",help="the reference arm this record covers; runs of other arms are ignored"); ap.add_argument("--config",help="the E1 run config (v3 or later) whose reference pins reference_check.json must equal")
ARGS=ap.parse_args()
if ARGS.reference_arm!="R-none" and not ARGS.config: ap.error("--config is required for any reference arm other than R-none: the pins are compared against the config, not against themselves")
W=ARGS.work; OUT=ARGS.out
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
rec=json.load(open(ARGS.base_record))
if ARGS.reference_arm=="R-none":  # R-none record text only
    rec["record_state"]="FINAL, "+datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")+": with_report 61, with_summary 75, invalid 14, interrupted 3"
    rec["interrupted_infrastructure"]="machine restart about 01:48-06:49 UTC killed the launcher with tree_06 A2 seed idx 2 in flight (harness4_s2, start in ledger, no summary); recorded as infrastructure-interrupted, not a tracer failure, pending CF classification; rerun in harness6_s2"
    rec["in_flight_at_restart"]={"restarts_utc":["about 01:48","about 06:58","about 07:04"],"runs":[{"restart":"about 01:48","cell":"tree_06 A2 seed idx 2","root":"harness4_s2","dir":"runs/tree_06/harness4_s2/e1-tree_06-A2-R-none.A2.R-none.s0-qrea6iu4","summary":False,"report":False,"note":"started 01:48:36, last file write 01:48:38; rerun valid in harness6_s2 (06:55:49)"},{"restart":"about 06:58","cell":"tree_05 A0 seed idx 0","root":"harness5","dir":"runs/tree_05/harness5/e1-tree_05-A0-R-none.A0.R-none.s0-kujl841c","summary":False,"report":False,"note":"started about 06:55; the rerun in harness7 (valid, 07:03:26) is attempt 3 of the cell"},{"restart":"about 07:04","cell":"tree_01 A2 seed idx 1","root":"harness7_s1","dir":"runs/tree_01/harness7_s1/e1-tree_01-A2-R-none.A2.R-none.s0-_nbpfy4r","summary":False,"report":False,"evidence":"nobody stopped it. Ledger start at 07:03:26.7, last file write (trace.txt) 07:03:47.1, no end record, no summary, no report. The resource logger wrote every 30 s and its last line is 07:03:37; its next line is 07:44:51 (uptime 0 min, the same restart signature as 01:48 and 06:58); 07:03:37 to 07:44:51 is a gap of 41 min with nothing running. The run was started by pass5.sh at the end of the same turn I ended with no watcher armed.","counted":"if it were counted as an attempt the cell would stand at attempt 3 of 3 (harness8_s1 valid); classified by what it produced (no summary, no report) it is not an attempt and the cell stands at 2 of 3. Either way the cell stays valid and nothing changes in the 60-cell table."}],"classification":"infrastructure-interrupted, not an attempt (CF confirmed 06:52 and 07:00 UTC)","work_dir_and_ledger_survived":True,"partial_output_rule":"partial arm output in the old work dirs is never read or used","classify_rule":"a run is classified by what it produced (summary or report present or not), never by what it would have scored","restart_evidence":"/tmp/e1run/resource_log.txt from 07:00 UTC"}
    rec["no_valid_cell_rerun"]="No valid cell was re-run. Every valid cell comes from its original summary and report, not regenerated; the only duplicate is tree_01 A0 s1 (first run counts, see findings)."
    rec["cell_rule_roots_note"]="first completed attempt of a cell counts; roots per seed index as in harness_roots_by_seed_index plus harness6_s2 (tree_06 A2 s2 rerun)"
runs=[]
for r in sorted(glob.glob(W+"/tree_*/harness*/runs/*")):
    parts=r[len(W)+1:].split("/"); tree,root=parts[0],parts[1]
    name=parts[3]; sysid=name.split(".")[1]
    d={"tree":tree,"arm":sysid,"system":sysid,"root":root,"dir":"runs/%s/%s/%s"%(tree,root,name),"run":name}
    try: cb=json.load(open(r+"/run.json"))["config"].split("/")[-1]
    except Exception: cb=""
    import re as _re
    m=_re.match(r"tree_\d+\.A\d\."+_re.escape(ARGS.reference_arm)+r"\.s(\d+)\.",cb)
    if root in ("harness","harness2"): d["seed_idx"]=None; d["kind"]="refused at preflight (attempts 1, 2)"
    elif m: d["seed_idx"]=0 if len(m.group(1))>3 else int(m.group(1)); d["kind"]="arm run"
    else: d["seed_idx"]=None; d["kind"]="unmapped"
    d["config_file"]=cb
    sm=r+"/summary.json"; d["t"]=os.path.getmtime(sm) if os.path.exists(sm) else os.path.getmtime(r)
    d["summary"]=os.path.exists(r+"/summary.json")
    reps=glob.glob(r+"/out/report.json")+glob.glob(r+"/out/*/report.json")
    d["report"]=bool(reps)
    if reps:
        rp=json.load(open(reps[0])); d["report_sha256"]=sha(reps[0])
        d["pipeline_sha256"]=rp["run"].get("pipeline_sha256"); d["report_seed"]=rp["run"].get("seed"); d["report_system_id"]=rp["run"].get("system_id")
    bs=glob.glob(r+"/out/m1/artifacts/behaviour_summary.json")
    if bs:
        try:
            b=json.load(open(bs[0])); pc=b.get("projection_counts",{})
            d["executor_timeouts"]=sum(v for k,v in pc.items() if k.startswith("!timeout")) if isinstance(pc,dict) else None
            d["executor_timeout_mentions"]=json.dumps(b).count("!timeout")
        except Exception as e: d["executor_timeouts"]="ERR "+str(e)
    dst=f"{OUT}/runs/{tree}/{root}/{name}"; os.makedirs(dst,exist_ok=True)
    for fn in ("summary.json","run.json","jail_status.json","reference_check.json"):
        if os.path.exists(r+"/"+fn): shutil.copy(r+"/"+fn,dst+"/"+fn)
    if reps: shutil.copy(reps[0],dst+"/report.json")
    man={}
    for dp,_,fs in os.walk(r):
        for f in fs:
            p=os.path.join(dp,f)
            if os.path.islink(p): continue
            try: man[os.path.relpath(p,r)]=sha(p)
            except Exception as e: man[os.path.relpath(p,r)]="ERR "+str(e)
    json.dump(man,open(dst+"/MANIFEST_SHA256.json","w"),indent=1,sort_keys=True)
    if os.path.exists(r+"/reference_check.json"):
        d["reference_check_sha256"]=sha(r+"/reference_check.json")  # stored per run, and verified now on read (CF)
        rc=json.load(open(r+"/reference_check.json"))
        probs=[]
        if rc.get("reference_arm")!=ARGS.reference_arm: probs.append("reference_arm %r is not %r"%(rc.get("reference_arm"),ARGS.reference_arm))
        if not rc.get("match"): probs.append("match is false")
        if rc.get("received_sha256_before")!=rc.get("received_sha256_after"): probs.append("received shas differ before vs after")
        if rc.get("received_sha256_after")!=rc.get("pins"): probs.append("received shas differ from the recorded pins")
        if ARGS.config:
            import importlib.util as _u
            _s=_u.spec_from_file_location("e1_runner",os.path.join(os.path.dirname(os.path.abspath(__file__)),"e1_runner.py")); _m=_u.module_from_spec(_s); _s.loader.exec_module(_m)
            if _m.pins_for(json.load(open(ARGS.config)),rc.get("reference_arm"))!=rc.get("pins"): probs.append("pins differ from the config's pins")
        d["reference_check_ok"]=not probs; d["reference_check_problems"]=probs
        if probs: d["counts_as_cell"]=False
    elif ARGS.reference_arm!="R-none" and d["kind"]=="arm run":
        d["reference_check_ok"]=False; d["reference_check_problems"]=["reference_check.json missing"]; d["counts_as_cell"]=False
    d["manifest_sha256"]=sha(dst+"/MANIFEST_SHA256.json")
    runs.append(d)
cells={}
for x in sorted(runs,key=lambda x:x["t"]):
    if x["kind"]!="arm run": continue
    k="%s|%s|%d"%(x["tree"],x["arm"],x["seed_idx"]); cells.setdefault(k,[]).append(x)
table={}
for t in ("01","02","03","04","05","06","09","10","11","12"):
    for a in ("A0","A2"):
        for i in (0,1,2):
            k="tree_%s|%s|%d"%(t,a,i); L=cells.get(k,[])
            for x in L:
                if not x["summary"] and not x["report"]: x["interrupted"]=True
            L2=[x for x in L if not x.get("interrupted")]
            for n,x in enumerate(L2,1): x["attempt"]=n
            for x in L:
                if x.get("interrupted"): x["attempt"]=None
            ok=[x for x in L if x["report"] and x.get("counts_as_cell",True)]  # first valid by time; a reference-pin mismatch never counts
            table[k]={"counted_dir":ok[0]["dir"] if ok else "missing","counted_attempt":ok[0]["attempt"] if ok else None,"attempts":[(x["attempt"],x["root"],"valid" if x["report"] else ("infrastructure-interrupted, not an attempt" if x.get("interrupted") else "no report")) for x in L]}
for x in runs: x.pop("t",None)
rec["cell_table"]=table
rec["cell_table_note"]="tree x arm x seed_idx; the counted run is the first attempt with a report (first-completed-attempt rule). tree_07 and tree_08 were withdrawn and were never run (the CF found no cell for them because there is none): 10 trees x 2 arms = 20 cells per seed index, so '19/20' counts exclude them."
rec["valid_cells_by_seed_idx"]={str(i):sum(1 for k,v in table.items() if k.endswith("|%d"%i) and v["counted_dir"]!="missing") for i in (0,1,2)}
if ARGS.reference_arm=="R-none":
    rec["tree_01_A2_idx1_note"]="the first run (harness4, summary invalid_reasons: trace incomplete, no report) is kept on record as an invalid attempt; the cell is valid in harness8_s1 (attempt 2, counted). harness7_s1 is the interrupted run, see in_flight_at_restart."
SEEDS=json.load(open(ARGS.seeds_file))["seeds"]
rec["seed_idx_check"]={"mismatches":[x["dir"] for x in runs if x.get("report_seed") is not None and x["seed_idx"] is not None and SEEDS[x["seed_idx"]]!=x["report_seed"]],"reports_checked":sum(1 for x in runs if x.get("report_seed") is not None)}
inv={}
for k,v in table.items():
    arm=k.split("|")[1]
    for a in v["attempts"]:
        if a[2]=="no report": inv[arm]=inv.get(arm,0)+1
rec["invalid_attempts_per_arm"]=inv
invl=[]
for x in runs:
    if x["kind"]=="arm run" and x["summary"] and not x["report"]:
        rr=os.path.join(W,x["tree"],x["root"],"runs",x["run"])
        try: reasons=json.load(open(rr+"/summary.json")).get("invalid_reasons")
        except Exception: reasons=None
        st=[]
        try:
            for ln in open(rr+"/arm_output.txt",errors="replace"):
                if "strace:" in ln: st.append(ln.strip())
        except Exception: pass
        invl.append({"tree":x["tree"],"arm":x["arm"],"seed_idx":x["seed_idx"],"root":x["root"],"dir":x["dir"],"attempt":x.get("attempt"),"invalid_reasons":reasons,"strace_lines":st[-3:]})
rec["invalid_attempts"]=invl
rec["invalid_attempts_count"]=len(invl)
rec["interrupted_count"]=sum(1 for x in runs if x.get("interrupted"))
rec["pipeline_sha_by_arm"]={}
for x in runs:
    if x.get("report"): rec["pipeline_sha_by_arm"].setdefault(x["arm"],{}).setdefault(x["pipeline_sha256"],0); rec["pipeline_sha_by_arm"][x["arm"]][x["pipeline_sha256"]]+=1
rec["executor_timeouts_total_over_reports"]=sum(x.get("executor_timeout_mentions") or 0 for x in runs)
rec["runs"]=runs
rec["counts"]={"run_dirs":len(runs),"with_summary":sum(x["summary"] for x in runs),"with_report":sum(x["report"] for x in runs)}
json.dump(rec,open(OUT+"/RECORD.json","w"),indent=1,sort_keys=True)
print(rec["counts"],sha(OUT+"/RECORD.json"))
