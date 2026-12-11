# Provenance

Source: edv0/triage_plan/step8/harness/ (project files). Byte-identical except the two files below (a hidden-folder id replaced by zeros in a test string; the fragment `e2e1_hidden_` is what the forbidden-path check matches, so behaviour is unchanged).

| file | source sha256 | repo sha256 | same |
|---|---|---|---|
| audit_wrap.py | 91e0013d15f8ab1f60d924d826e54ef59d6fdfbce0ba766535fd7089665553a3 | 91e0013d15f8ab1f60d924d826e54ef59d6fdfbce0ba766535fd7089665553a3 | yes |
| harness.py | e85dac6bc8a125a2642704b93f16e869a0790d2b486c7c263955263c2bdd16a0 | a2f429acc77e303b7649390bd6a274bfab0a15439fd22581d53eb1efbfc4bfab | no, see diff |
| harness_paths.py | 86aee59d467fbeb8dc6f1f2765c675c7e2905e9fef1dacc69e0ce1208bf40e1a | 86aee59d467fbeb8dc6f1f2765c675c7e2905e9fef1dacc69e0ce1208bf40e1a | yes |
| hc_cls.py | a0b8b5288f4ba3f4ffd050ddcba90139800e668f3de40df6cca15480ff507c78 | a0b8b5288f4ba3f4ffd050ddcba90139800e668f3de40df6cca15480ff507c78 | yes |
| mask_exec.py | 953b474cbba739431b929a73c40cfde1c02be446f3e83a050d2c656b54c910bb | 953b474cbba739431b929a73c40cfde1c02be446f3e83a050d2c656b54c910bb | yes |
| mask_tests.py | a4fb5984b0ddf518eaf021d3a345398d27304a039b61d0f9b3049346c08966c9 | a4fb5984b0ddf518eaf021d3a345398d27304a039b61d0f9b3049346c08966c9 | yes |
| refusal_tests.py | 4b4053213d748da995663a27fe1c16e87fd22b772b2f770bbc78cb3bf75edb54 | 3174fe1d1da8b0c573f558ccdaa8ab5d245245e8b4304305af50153644727433 | no, see diff |
| s1_census.py | 252a13d3bfd3be743f42dcfd43ab99026e621a8d6141d8e2e06201d6ab4477b0 | 252a13d3bfd3be743f42dcfd43ab99026e621a8d6141d8e2e06201d6ab4477b0 | yes |
| strace_filter.py | ad87c7975b8c6d6129f45e688743b24c4e8d1ecf0730aaab164d531a6996bf2e | ad87c7975b8c6d6129f45e688743b24c4e8d1ecf0730aaab164d531a6996bf2e | yes |
| tu_union.py | 3d84339be419f8e8e6747103f497137cab2cffeac4cf3a081e9aebbf4614250f | 3d84339be419f8e8e6747103f497137cab2cffeac4cf3a081e9aebbf4614250f | yes |

## Diff (source -> repo)
```diff
@@ -604,7 +604,7 @@
 
 def self_test():
     import tempfile
-    assert bad_path("/mnt/project-files/e2e1_hidden_f8560662ae93/x") and not bad_path("/x/dk4.jsonl")
+    assert bad_path("/mnt/project-files/e2e1_hidden_0000000000/x") and not bad_path("/x/dk4.jsonl")
     with tempfile.TemporaryDirectory() as d:
         p = os.path.join(d, "run.jsonl")
         base = {"stage": "run_start", "threshold_search": False, "probe_triage": False, "cand_cap": 64, "gate": "gate: stub (not isolated)"}
@@ -30,7 +30,7 @@
             setattr(Hn, k, v)
 
 res["baseline_ok"] = pf(dict(spec))["ok"]
-res["refuse_forbidden_traffic"] = not pf(dict(spec, traffic="/mnt/project-files/e2e1_hidden_f8560662ae93/x.jsonl"))["ok"]
+res["refuse_forbidden_traffic"] = not pf(dict(spec, traffic="/mnt/project-files/e2e1_hidden_0000000000/x.jsonl"))["ok"]
 bad = os.path.join(tmp, "bad.patch")
 open(bad, "w").write("--- a/go/nonexistent.go\n+++ b/go/nonexistent.go\n@@ -1 +1 @@\n-x\n+y\n")
 res["refuse_bad_patch"] = not pf(dict(spec, patches=[bad]))["ok"]
```

Added in the repository, not in the source: README.md, PROVENANCE.md, MASK_LIST.template.txt, tests/test_harness_refusals.py. Not shipped: MASK_LIST.txt (names custody directories), specs/, inputs/, out/, state/, canary_masked/.
