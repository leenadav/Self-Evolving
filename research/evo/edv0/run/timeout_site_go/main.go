// timeoutsite: static facts about where an edit sits in one Go source file (HANG-2, dev-only, record-only).
// Standard library only. Reads one JSON object on stdin: {"src": "<file text>", "spans": [[start, end], ...]} with byte
// offsets into src (end exclusive; start == end means a pure insertion point). Writes one JSON object on stdout:
// {"sites": [{...}, ...]} in span order, or {"error": "..."} with exit code 0 when the source does not parse.
// Nothing here builds, runs or changes the detector: it parses the pre-edit text it is given and nothing else.
package main

import (
	"encoding/json"
	"fmt"
	"go/ast"
	"go/parser"
	"go/token"
	"io"
	"os"
)

type request struct {
	Src   string   `json:"src"`
	Spans [][2]int `json:"spans"`
}

type site struct {
	EnclosingFunc string `json:"enclosing_func"`
	FuncLit       bool   `json:"func_lit"`
	Region        string `json:"region"`
	LoopKind      string `json:"loop_kind"`
	LoopDepth     int    `json:"loop_depth"`
	Line          int    `json:"line"`
}

// within reports whether [a, b) lies inside node n (positions are token.Pos; an insertion point a == b counts at its start).
func within(n ast.Node, a, b token.Pos) bool {
	if n == nil {
		return false
	}
	return n.Pos() <= a && b <= n.End()
}

func funcName(fd *ast.FuncDecl) string {
	if fd.Recv == nil || len(fd.Recv.List) == 0 {
		return fd.Name.Name
	}
	t := fd.Recv.List[0].Type
	for {
		switch x := t.(type) {
		case *ast.StarExpr:
			t = x.X
			continue
		case *ast.IndexExpr:
			t = x.X
			continue
		case *ast.IndexListExpr:
			t = x.X
			continue
		case *ast.Ident:
			return x.Name + "." + fd.Name.Name
		}
		return fd.Name.Name
	}
}

func forKind(f *ast.ForStmt) string {
	switch {
	case f.Init == nil && f.Cond == nil && f.Post == nil:
		return "bare"
	case f.Init == nil && f.Post == nil:
		return "cond_only"
	}
	return "three_clause"
}

// regionOf names the part of loop n that holds [a, b).
func regionOf(n ast.Node, a, b token.Pos) string {
	switch l := n.(type) {
	case *ast.ForStmt:
		switch {
		case l.Init != nil && within(l.Init, a, b):
			return "loop_init"
		case l.Cond != nil && within(l.Cond, a, b):
			return "loop_cond"
		case l.Post != nil && within(l.Post, a, b):
			return "loop_post"
		case within(l.Body, a, b):
			return "loop_body"
		}
	case *ast.RangeStmt:
		switch {
		case within(l.X, a, b):
			return "range_expr"
		case within(l.Body, a, b):
			return "loop_body"
		}
	}
	return "loop_header_other"
}

func locate(fset *token.FileSet, f *ast.File, a, b token.Pos) site {
	s := site{Region: "none", LoopKind: "none", Line: fset.Position(a).Line}
	var fn ast.Node // innermost function (FuncDecl or FuncLit) holding the span
	ast.Inspect(f, func(n ast.Node) bool {
		if n == nil || !within(n, a, b) {
			return false
		}
		switch x := n.(type) {
		case *ast.FuncDecl:
			s.EnclosingFunc, s.FuncLit, fn = funcName(x), false, x
		case *ast.FuncLit:
			s.FuncLit, fn = true, x
		}
		return true
	})
	if fn == nil {
		return s
	}
	// loops inside fn (not crossing into a nested func literal) whose span holds the edit; the last one seen is innermost.
	var inner ast.Node
	ast.Inspect(fn, func(n ast.Node) bool {
		if n == nil || !within(n, a, b) {
			return false
		}
		if lit, ok := n.(*ast.FuncLit); ok && lit != fn {
			return false
		}
		switch n.(type) {
		case *ast.ForStmt, *ast.RangeStmt:
			s.LoopDepth++
			inner = n
		}
		return true
	})
	if inner == nil {
		return s
	}
	s.Region = regionOf(inner, a, b)
	if _, ok := inner.(*ast.RangeStmt); ok {
		s.LoopKind = "range"
	} else {
		s.LoopKind = forKind(inner.(*ast.ForStmt))
	}
	return s
}

func main() {
	raw, err := io.ReadAll(os.Stdin)
	if err != nil {
		fail("read stdin: " + err.Error())
		return
	}
	var req request
	if err := json.Unmarshal(raw, &req); err != nil {
		fail("bad request: " + err.Error())
		return
	}
	fset := token.NewFileSet()
	f, err := parser.ParseFile(fset, "src.go", req.Src, parser.SkipObjectResolution)
	if err != nil {
		fail("parse: " + err.Error())
		return
	}
	tf := fset.File(f.Pos())
	out := []site{}
	for _, sp := range req.Spans {
		if sp[0] < 0 || sp[1] < sp[0] || sp[1] > tf.Size() {
			fail(fmt.Sprintf("span %v outside the file (size %d)", sp, tf.Size()))
			return
		}
		out = append(out, locate(fset, f, tf.Pos(sp[0]), tf.Pos(sp[1])))
	}
	_ = json.NewEncoder(os.Stdout).Encode(map[string]interface{}{"sites": out})
}

func fail(msg string) {
	_ = json.NewEncoder(os.Stdout).Encode(map[string]string{"error": msg})
}
