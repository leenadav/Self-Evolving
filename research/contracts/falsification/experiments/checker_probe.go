// Probe of KidCarmi/Culvert internal/contracts at commit 0988e62e2fa6b41ac08c872a3249beedb4d62248.
// Not part of any build here. To reproduce: in a scratch directory outside any repository,
// copy internal/contracts/contracts.go from that commit (MIT, keep its notice) to ./contracts/,
// create go.mod `module scratch/h`, `go get github.com/goccy/go-yaml@v1.19.2`, save this file as main.go,
// and run `go run .`. It calls only the exported Assess and Validate on in-memory trees; it runs
// no Culvert test, workflow or command.
package main

import (
	"fmt"
	"testing/fstest"

	"scratch/h/contracts"
)

func tree(testSrc map[string]string) fstest.MapFS {
	t := fstest.MapFS{"code/a.go": {Data: []byte("package code")}}
	for k, v := range testSrc {
		t[k] = &fstest.MapFile{Data: []byte(v)}
	}
	return t
}

func mk(tests []contracts.TestRef, fb []string, val string) *contracts.Registry {
	return &contracts.Registry{Version: 1, Protected: []string{"gate/**"}, Contracts: []contracts.Contract{{
		ID: "ABC-001", Area: "a", Invariant: "x always holds", Status: "enforced", Authority: "a",
		Code: []string{"code/a.go"}, Tests: tests, Validation: val, Compatibility: "c",
		Transitions: contracts.Transitions{Forbidden: fb}}}}
}

func report(name string, im contracts.Impact, val []string) {
	fmt.Printf("%-34s weakened=%d recorded=%d validateProblems=%d\n", name, len(im.Weakened), len(im.Recorded), len(val))
}

const good = "package code\nimport \"testing\"\nfunc TestX(t *testing.T){ if f()!=1 { t.Fatal(1) } }\n"

func main() {
	ref := []contracts.TestRef{{File: "code/a_test.go", Name: "TestX"}}
	base := mk(ref, []string{"f1", "f2", "f3"}, "e2e")

	run := func(name string, head *contracts.Registry, src map[string]string, changed []string) {
		tr := tree(src)
		report(name, contracts.Assess(base, head, tr, changed), contracts.Validate(head, tr))
	}
	g := map[string]string{"code/a_test.go": good}
	run("control: nothing changed", base, g, nil)
	run("E2 forbidden list 3->1", mk(ref, []string{"f1"}, "e2e"), g, nil)
	run("E3 validation e2e->unit", mk(ref, []string{"f1", "f2", "f3"}, "unit"), g, nil)
	run("E4 test body gutted", base, map[string]string{"code/a_test.go": "package code\nimport \"testing\"\nfunc TestX(t *testing.T){}\n"}, nil)
	run("E8 early return", base, map[string]string{"code/a_test.go": "package code\nimport \"testing\"\nfunc TestX(t *testing.T){ return; t.Fatal(1) }\n"}, nil)
	run("E5a skip via helper", base, map[string]string{"code/a_test.go": "package code\nimport \"testing\"\nfunc h(t *testing.T){ t.Skip(\"x\") }\nfunc TestX(t *testing.T){ h(t) }\n"}, nil)
	run("E5b skip via method value", base, map[string]string{"code/a_test.go": "package code\nimport \"testing\"\nfunc TestX(t *testing.T){ s := t.Skip; s(\"x\") }\n"}, nil)
	run("E5c control: direct t.Skip", base, map[string]string{"code/a_test.go": "package code\nimport \"testing\"\nfunc TestX(t *testing.T){ t.Skip(\"x\") }\n"}, nil)
	run("E6a Test fn without params", base, map[string]string{"code/a_test.go": "package code\nfunc TestX(){}\n"}, nil)
	run("E6b wrong param type", base, map[string]string{"code/a_test.go": "package code\nimport \"testing\"\nfunc TestX(b *testing.B){}\n"}, nil)
	r7 := []contracts.TestRef{{File: "testdata/a_test.go", Name: "TestX"}}
	b7 := mk(r7, []string{"f1"}, "unit")
	t7 := tree(map[string]string{"testdata/a_test.go": good})
	report("E7a base test in testdata/", contracts.Assess(b7, b7, t7, nil), contracts.Validate(b7, t7))
	r7b := []contracts.TestRef{{File: "code/_a_test.go", Name: "TestX"}}
	b7b := mk(r7b, []string{"f1"}, "unit")
	t7b := tree(map[string]string{"code/_a_test.go": good})
	report("E7b leading-underscore file", contracts.Assess(b7b, b7b, t7b, nil), contracts.Validate(b7b, t7b))
	empty := &contracts.Registry{Version: 1, Protected: base.Protected, Amended: []contracts.Record{{ID: "ABC-001", Reason: " "}}}
	empty.Contracts = []contracts.Contract{{ID: "ABC-001", Area: "a", Invariant: "nothing", Status: "open", Question: "q", Authority: "a", Code: []string{"code/a.go"}, Compatibility: "c"}}
	tr := tree(nil)
	report("E1/E9 empty reason, all weakened", contracts.Assess(base, empty, tr, nil), contracts.Validate(empty, tr))
	run("E10 protected path edit", base, g, []string{"gate/checker.go"})
	weak := mk(nil, nil, "unit").Contracts[0]
	weak.Status = "open"
	weak.Question = "q"
	dup := &contracts.Registry{Version: 1, Protected: base.Protected, Contracts: []contracts.Contract{weak, base.Contracts[0]}}
	run("E11 duplicate id hides weaker", dup, g, nil)
	np := mk(ref, []string{"f1", "f2", "f3"}, "e2e")
	np.Protected = nil
	run("E12 protected list emptied", np, g, nil)
}
