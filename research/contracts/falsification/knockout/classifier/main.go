// kclass: the falsifier's knockout-site classifier (D-074 section A, D-075). Standard library only.
// Usage: kclass -root TREE_ROOT  -> one JSON line per site on stdout; a summary on stderr.
// The rules below are the frozen classifier: any change after the inventory is a new study (D-075 (2)).
package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"go/ast"
	"go/parser"
	"go/token"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strconv"
	"strings"
)

// family scopes: files of the pinned tree (relative to -root) and, optionally, a name filter on top-level declarations.
type scope struct {
	family string
	files  []string
	decl   *regexp.Regexp // nil = every function of the files
}

var scopes = []scope{
	{"dns", []string{"go/internal/protocols/dnsx/dns.go"}, nil},
	{"http", []string{"go/internal/protocols/textroute/http.go", "go/internal/protocols/textroute/http2.go", "go/internal/protocols/textroute/continuation.go"}, nil},
	{"tls", []string{"go/internal/protocols/tlsx/tls.go", "go/internal/protocols/tlsx/certificate.go", "go/internal/protocols/tlsx/ciphers.go", "go/internal/protocols/tlsx/continuation.go"}, nil},
	{"stun-turn", []string{"go/internal/protocols/framed/datagram_services.go"}, regexp.MustCompile(`(?i)^stun`)},
}

// field classes, tried in this order; a site matching none of flag, length, pointer is "enum" for the set kinds and not inventoried for range-relax.
var (
	reFlag    = regexp.MustCompile(`(?i)(flag|mask|bits?\b|[^&]&[^&])`)
	reLength  = regexp.MustCompile(`(?i)(len\(|length|size|count|\blen\b|[a-z]len\b|num[a-z]*\b|total)`)
	rePointer = regexp.MustCompile(`(?i)(ptr|pointer|offset|\boff\b|index|idx|compress)`)
)

func fieldOf(text string, setKind bool) string {
	switch {
	case reFlag.MatchString(text):
		return "flag"
	case reLength.MatchString(text):
		return "length"
	case rePointer.MatchString(text):
		return "pointer"
	case setKind:
		return "enum"
	}
	return ""
}

type site struct {
	Family string `json:"family"`
	File   string `json:"file"`
	Line   int    `json:"line"`
	Kind   string `json:"kind"`
	Field  string `json:"field"`
	Func   string `json:"func"`
	Expr   string `json:"expr"`
	Start  int    `json:"start"`
	End    int    `json:"end"`
	Repl   string `json:"repl"`
	Orig   string `json:"orig"`
}

type walker struct {
	fset *token.FileSet
	src  []byte
	rel  string
	fam  string
	fn   string
	out  *[]site
}

func (w *walker) text(n ast.Node) string {
	return string(w.src[w.fset.Position(n.Pos()).Offset:w.fset.Position(n.End()).Offset])
}
func (w *walker) off(p token.Pos) int { return w.fset.Position(p).Offset }

func (w *walker) add(kind, field string, at ast.Node, expr string, start, end int, repl string) {
	if field == "" {
		return
	}
	*w.out = append(*w.out, site{w.fam, w.rel, w.fset.Position(at.Pos()).Line, kind, field, w.fn, expr, start, end, repl, string(w.src[start:end])})
}

func isReject(n ast.Node) bool {
	found := false
	ast.Inspect(n, func(x ast.Node) bool {
		if c, ok := x.(*ast.CallExpr); ok {
			if s, ok := c.Fun.(*ast.SelectorExpr); ok && (s.Sel.Name == "Malformed" || s.Sel.Name == "Unsupported") {
				found = true
			}
		}
		return !found
	})
	return found
}

func rejectGuard(s *ast.IfStmt) bool {
	for _, st := range s.Body.List {
		if r, ok := st.(*ast.ReturnStmt); ok && isReject(r) {
			return true
		}
	}
	return false
}

func intLit(e ast.Expr) (int64, bool, *ast.BasicLit) {
	b, ok := e.(*ast.BasicLit)
	if !ok || b.Kind != token.INT {
		return 0, false, nil
	}
	v, err := strconv.ParseInt(strings.ReplaceAll(b.Value, "_", ""), 0, 64)
	return v, err == nil, b
}

func flatten(e ast.Expr, op token.Token) []ast.Expr {
	if p, ok := e.(*ast.ParenExpr); ok && op != 0 {
		_ = p
	}
	if b, ok := e.(*ast.BinaryExpr); ok && b.Op == op {
		return append(flatten(b.X, op), flatten(b.Y, op)...)
	}
	return []ast.Expr{e}
}

func (w *walker) guard(s *ast.IfStmt) {
	ors := flatten(s.Cond, token.LOR)
	for _, term := range ors {
		ands := flatten(term, token.LAND)
		// enum-add: x != lit && x != lit ... (the accepted set), same x, at least two terms
		var subj string
		ok := len(ands) >= 2
		for _, a := range ands {
			b, isb := a.(*ast.BinaryExpr)
			if !isb || b.Op != token.NEQ || !isLit(b.Y) {
				ok = false
				break
			}
			if subj == "" {
				subj = w.text(b.X)
			} else if subj != w.text(b.X) {
				ok = false
				break
			}
		}
		if ok {
			f := fieldOf(subj, true)
			for i, a := range ands {
				start, end := w.off(a.Pos()), w.off(a.End())
				if i > 0 { // remove "&& term"
					start = w.off(ands[i-1].End())
				} else { // remove "term &&"
					end = w.off(ands[1].Pos())
				}
				w.add("enum-add", f, a, subj, start, end, "")
			}
			continue
		}
		// range-relax: x OP intlit, tighten the bound by one
		for _, a := range ands {
			b, isb := a.(*ast.BinaryExpr)
			if !isb {
				continue
			}
			var d int64
			switch b.Op {
			case token.LSS, token.LEQ:
				d = 1
			case token.GTR, token.GEQ:
				d = -1
			default:
				continue
			}
			v, ok, lit := intLit(b.Y)
			if !ok {
				continue
			}
			subjR := w.text(b.X)
			w.add("range-relax", fieldOf(subjR, false), a, subjR, w.off(lit.Pos()), w.off(lit.End()), strconv.FormatInt(v+d, 10))
		}
	}
}

// acceptArms: an `if` arm (no else) whose body returns without rejecting, in a statement list that rejects later (v1, D-077 (1)):
// A1 defines accept-arm as an if or case arm that returns an accept. The knockout deletes the whole if statement.
func (w *walker) acceptArms(list []ast.Stmt) {
	for i, st := range list {
		s, ok := st.(*ast.IfStmt)
		if !ok || s.Else != nil || s.Init != nil || isReject(s) {
			continue
		}
		hasRet := false
		for _, b := range s.Body.List {
			if _, ok := b.(*ast.ReturnStmt); ok {
				hasRet = true
			}
		}
		later := false
		for _, l := range list[i+1:] {
			if isReject(l) {
				later = true
			}
		}
		if !hasRet || !later {
			continue
		}
		cond := w.text(s.Cond)
		f := fieldOf(cond, strings.Contains(cond, "==") && hasIntOrIdentEq(s.Cond))
		w.add("accept-arm", f, s, cond, w.off(s.Pos()), w.off(s.End()), "")
	}
}

func hasIntOrIdentEq(e ast.Expr) bool {
	for _, t := range flatten(e, token.LOR) {
		b, ok := t.(*ast.BinaryExpr)
		if !ok || b.Op != token.EQL || !isLit(b.Y) {
			return false
		}
	}
	return true
}

func isLit(e ast.Expr) bool {
	switch x := e.(type) {
	case *ast.BasicLit:
		return true
	case *ast.Ident:
		return x.Name != "nil" && x.Name != "true" && x.Name != "false"
	case *ast.SelectorExpr:
		return true
	}
	return false
}

func (w *walker) sw(s *ast.SwitchStmt) {
	if s.Tag == nil {
		return
	}
	var def *ast.CaseClause
	for _, c := range s.Body.List {
		if cc := c.(*ast.CaseClause); cc.List == nil {
			def = cc
		}
	}
	if def == nil || !isReject(def) {
		return
	}
	subj := w.text(s.Tag)
	f := fieldOf(subj, true)
	for _, c := range s.Body.List {
		cc := c.(*ast.CaseClause)
		if cc.List == nil || isReject(cc) {
			continue
		}
		if len(cc.List) == 1 {
			w.add("accept-arm", f, cc, subj, w.off(cc.Pos()), w.off(cc.End()), "")
			continue
		}
		for i, v := range cc.List {
			start, end := w.off(v.Pos()), w.off(v.End())
			if i > 0 {
				start = w.off(cc.List[i-1].End())
			} else {
				end = w.off(cc.List[1].Pos())
			}
			w.add("enum-add", f, v, subj, start, end, "")
		}
	}
}

func (w *walker) table(name string, cl *ast.CompositeLit) {
	if _, ok := cl.Type.(*ast.MapType); !ok || len(cl.Elts) < 2 {
		return
	}
	f := fieldOf(name, true)
	for i, e := range cl.Elts {
		start, end := w.off(e.Pos()), w.off(e.End())
		if i > 0 {
			start = w.off(cl.Elts[i-1].End())
		} else {
			end = w.off(cl.Elts[1].Pos())
		}
		w.add("enum-add", f, e, name, start, end, "")
	}
}

func main() {
	root := flag.String("root", "", "tree root")
	flag.Parse()
	var all []site
	for _, sc := range scopes {
		for _, rel := range sc.files {
			src, err := os.ReadFile(filepath.Join(*root, rel))
			if err != nil {
				fmt.Fprintln(os.Stderr, err)
				os.Exit(2)
			}
			fset := token.NewFileSet()
			file, err := parser.ParseFile(fset, rel, src, 0)
			if err != nil {
				fmt.Fprintln(os.Stderr, err)
				os.Exit(2)
			}
			for _, d := range file.Decls {
				switch d := d.(type) {
				case *ast.FuncDecl:
					if d.Body == nil || (sc.decl != nil && !sc.decl.MatchString(d.Name.Name)) {
						continue
					}
					w := &walker{fset: fset, src: src, rel: rel, fam: sc.family, fn: d.Name.Name, out: &all}
					ast.Inspect(d.Body, func(n ast.Node) bool {
						switch s := n.(type) {
						case *ast.IfStmt:
							if rejectGuard(s) {
								w.guard(s)
							}
						case *ast.SwitchStmt:
							w.sw(s)
						case *ast.BlockStmt:
							w.acceptArms(s.List)
						case *ast.CaseClause:
							w.acceptArms(s.Body)
						}
						return true
					})
				case *ast.GenDecl:
					for _, sp := range d.Specs {
						vs, ok := sp.(*ast.ValueSpec)
						if !ok || d.Tok != token.VAR || len(vs.Names) != 1 || len(vs.Values) != 1 {
							continue
						}
						if sc.decl != nil && !sc.decl.MatchString(vs.Names[0].Name) {
							continue
						}
						if cl, ok := vs.Values[0].(*ast.CompositeLit); ok {
							(&walker{fset: fset, src: src, rel: rel, fam: sc.family, fn: "var " + vs.Names[0].Name, out: &all}).table(vs.Names[0].Name, cl)
						}
					}
				}
			}
		}
	}
	sort.SliceStable(all, func(i, j int) bool {
		a, b := all[i], all[j]
		if a.File != b.File {
			return a.File < b.File
		}
		return a.Start < b.Start || (a.Start == b.Start && a.Kind < b.Kind)
	})
	enc := json.NewEncoder(os.Stdout)
	cells := map[string]int{}
	for _, s := range all {
		enc.Encode(s)
		cells[s.Family+"|"+s.Kind+"|"+s.Field]++
	}
	keys := make([]string, 0, len(cells))
	for k := range cells {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	for _, k := range keys {
		fmt.Fprintf(os.Stderr, "%s %d\n", k, cells[k])
	}
	fmt.Fprintf(os.Stderr, "sites %d\n", len(all))
}
