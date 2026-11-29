// kinds_v3 inventories the generic G-KO v3 edit kinds K6..K11 (KINDS_V3.md). It names no family, port,
// constant or site; it only reads Go source under go/internal and writes one JSON site per line.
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
	"sort"
	"strconv"
	"strings"
)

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

func isRejectCall(c *ast.CallExpr) bool {
	s, ok := c.Fun.(*ast.SelectorExpr)
	return ok && (s.Sel.Name == "Malformed" || s.Sel.Name == "Unsupported" || s.Sel.Name == "Budget")
}
func isReject(n ast.Node) bool {
	found := false
	ast.Inspect(n, func(x ast.Node) bool {
		if c, ok := x.(*ast.CallExpr); ok && isRejectCall(c) {
			found = true
		}
		return !found
	})
	return found
}

func main() {
	root := flag.String("root", "", "tree root")
	flag.Parse()
	var all []site
	// package-level funcs per directory (for K8)
	funcs := map[string]map[string]bool{}
	base := filepath.Join(*root, "go/internal")
	type pf struct {
		path string
		src  []byte
		fset *token.FileSet
		file *ast.File
	}
	var files []pf
	filepath.Walk(base, func(p string, fi os.FileInfo, err error) error {
		if err != nil || fi.IsDir() || !strings.HasSuffix(p, ".go") || strings.HasSuffix(p, "_test.go") || strings.Contains(p, "/testdata/") || strings.Contains(p, "/vendor/") {
			return nil
		}
		src, _ := os.ReadFile(p)
		fset := token.NewFileSet()
		f, err := parser.ParseFile(fset, p, src, 0)
		if err != nil {
			return nil
		}
		files = append(files, pf{p, src, fset, f})
		d := filepath.Dir(p)
		if funcs[d] == nil {
			funcs[d] = map[string]bool{}
		}
		for _, dc := range f.Decls {
			if fd, ok := dc.(*ast.FuncDecl); ok && fd.Recv == nil {
				funcs[d][fd.Name.Name] = true
			}
		}
		return nil
	})
	for _, f := range files {
		rel, _ := filepath.Rel(*root, f.path)
		fam := filepath.Base(filepath.Dir(f.path))
		inProto := strings.Contains(rel, "go/internal/protocols/")
		off := func(p token.Pos) int { return f.fset.Position(p).Offset }
		line := func(p token.Pos) int { return f.fset.Position(p).Line }
		text := func(a, b token.Pos) string { return string(f.src[off(a):off(b)]) }
		imports := map[string]bool{}
		for _, im := range f.file.Imports {
			pth, _ := strconv.Unquote(im.Path.Value)
			n := pth[strings.LastIndex(pth, "/")+1:]
			if im.Name != nil {
				n = im.Name.Name
			}
			imports[n] = true
		}
		add := func(kind, field, fn, expr string, st, en int, repl, orig string, ln int) {
			all = append(all, site{fam, rel, ln, kind, field, fn, expr, st, en, repl, orig})
		}
		// package-level tables: K8, K11
		for _, d := range f.file.Decls {
			gd, ok := d.(*ast.GenDecl)
			if !ok || gd.Tok != token.VAR {
				continue
			}
			for _, sp := range gd.Specs {
				vs := sp.(*ast.ValueSpec)
				for i, v := range vs.Values {
					cl, ok := v.(*ast.CompositeLit)
					if !ok || i >= len(vs.Names) {
						continue
					}
					name := vs.Names[i].Name
					for _, el := range cl.Elts {
						val := el
						if kv, ok := el.(*ast.KeyValueExpr); ok {
							val = kv.Value
						}
						st, en := off(el.Pos()), off(el.End())
						// extend over a trailing comma
						j := en
						for j < len(f.src) && (f.src[j] == ' ' || f.src[j] == '\t') {
							j++
						}
						if j < len(f.src) && f.src[j] == ',' {
							en = j + 1
						}
						orig := string(f.src[st:en])
						if inProto || true {
							// K11: string tables
							isStr := false
							switch x := val.(type) {
							case *ast.BasicLit:
								isStr = x.Kind == token.STRING
							}
							if kv, ok := el.(*ast.KeyValueExpr); ok {
								if b, ok := kv.Key.(*ast.BasicLit); ok && b.Kind == token.STRING {
									_ = b
								}
							}
							if isStr {
								add("k11-table-drop", "table", "var "+name, name, st, en, "", orig, line(el.Pos()))
							}
							// K8: handler registrations
							ok8 := false
							switch x := val.(type) {
							case *ast.Ident:
								ok8 = funcs[filepath.Dir(f.path)][x.Name]
							case *ast.FuncLit:
								ok8 = true
							case *ast.CompositeLit:
								for _, e2 := range x.Elts {
									v2 := e2
									if kv, ok := e2.(*ast.KeyValueExpr); ok {
										v2 = kv.Value
									}
									if id, ok := v2.(*ast.Ident); ok && funcs[filepath.Dir(f.path)][id.Name] {
										ok8 = true
									}
									if _, ok := v2.(*ast.FuncLit); ok {
										ok8 = true
									}
								}
							}
							if ok8 {
								add("k8-dispatch-drop", "entry", "var "+name, name, st, en, "", orig, line(el.Pos()))
							}
						}
					}
				}
			}
		}
		if !inProto {
			continue
		}
		for _, d := range f.file.Decls {
			fd, ok := d.(*ast.FuncDecl)
			if !ok || fd.Body == nil {
				continue
			}
			fn := fd.Name.Name
			ast.Inspect(fd.Body, func(n ast.Node) bool {
				switch x := n.(type) {
				case *ast.IfStmt:
					rej := isReject(x.Body)
					// K6: stricter bound in a reject guard
					if rej {
						ast.Inspect(x.Cond, func(m ast.Node) bool {
							be, ok := m.(*ast.BinaryExpr)
							if !ok {
								return true
							}
							var lit *ast.BasicLit
							var litLeft bool
							if l, ok := be.Y.(*ast.BasicLit); ok && l.Kind == token.INT {
								lit = l
							} else if l, ok := be.X.(*ast.BasicLit); ok && l.Kind == token.INT {
								lit, litLeft = l, true
							}
							if lit == nil {
								return true
							}
							v, err := strconv.ParseInt(lit.Value, 0, 64)
							if err != nil || (strings.HasPrefix(lit.Value, "0") && len(lit.Value) > 1) || strings.HasPrefix(lit.Value, "0x") {
								return true
							}
							op := be.Op
							if litLeft { // N op x  ==  x flipped-op N
								switch op {
								case token.LSS:
									op = token.GTR
								case token.GTR:
									op = token.LSS
								case token.LEQ:
									op = token.GEQ
								case token.GEQ:
									op = token.LEQ
								}
							}
							var nv int64
							switch op {
							case token.GTR, token.GEQ: // x > N rejects; reject more => lower N
								nv = v - 1
							case token.LSS, token.LEQ:
								nv = v + 1
							default:
								return true
							}
							if nv < 0 {
								return true
							}
							add("k6-bound-tighten", "bound", fn, "", off(lit.Pos()), off(lit.End()), strconv.FormatInt(nv, 10), lit.Value, line(lit.Pos()))
							return true
						})
					}
					// K7: || chain in an accepting condition
					if !rej {
						var ops []ast.Expr
						var flat func(e ast.Expr)
						flat = func(e ast.Expr) {
							if b, ok := e.(*ast.BinaryExpr); ok && b.Op == token.LOR {
								flat(b.X)
								flat(b.Y)
								return
							}
							if p, ok := e.(*ast.ParenExpr); ok {
								_ = p
							}
							ops = append(ops, e)
						}
						flat(x.Cond)
						if len(ops) >= 2 && len(ops) <= 6 {
							for i := range ops {
								var keep []string
								for j, o := range ops {
									if j != i {
										keep = append(keep, text(o.Pos(), o.End()))
									}
								}
								add("k7-disjunct-drop", "disjunct", fn, "", off(x.Cond.Pos()), off(x.Cond.End()), strings.Join(keep, " || "), text(x.Cond.Pos(), x.Cond.End()), line(ops[i].Pos()))
							}
						}
					}
				case *ast.SwitchStmt:
					if x.Tag == nil {
						return true
					}
					defRej := false
					for _, c := range x.Body.List {
						if cc := c.(*ast.CaseClause); cc.List == nil && isReject(cc) {
							defRej = true
						}
					}
					for _, c := range x.Body.List {
						cc := c.(*ast.CaseClause)
						if cc.List == nil {
							continue
						}
						// K10: arm of a rejecting-default switch
						if defRej && !isReject(cc) {
							add("k10-reject-arm-drop", "arm", fn, "", off(cc.Pos()), off(cc.End()), "", text(cc.Pos(), cc.End()), line(cc.Pos()))
						}
						// K7: one value of a multi-value accepting case list
						if len(cc.List) >= 2 && len(cc.List) <= 8 && !isReject(cc) {
							for i := range cc.List {
								var keep []string
								for j, o := range cc.List {
									if j != i {
										keep = append(keep, text(o.Pos(), o.End()))
									}
								}
								add("k7-disjunct-drop", "case-value", fn, "", off(cc.List[0].Pos()), off(cc.List[len(cc.List)-1].End()), strings.Join(keep, ", "), text(cc.List[0].Pos(), cc.List[len(cc.List)-1].End()), line(cc.List[i].Pos()))
							}
						}
					}
				case *ast.BlockStmt:
					// K9: statement-level call whose results are not used
					for i, st := range x.List {
						es, ok := st.(*ast.ExprStmt)
						if !ok || i == len(x.List)-1 {
							continue
						}
						c, ok := es.X.(*ast.CallExpr)
						if !ok {
							continue
						}
						switch fx := c.Fun.(type) {
						case *ast.Ident:
							switch fx.Name {
							case "panic", "copy", "delete", "close", "print", "println", "clear":
								continue
							}
						case *ast.SelectorExpr:
							if id, ok := fx.X.(*ast.Ident); ok && imports[id.Name] {
								continue
							}
						default:
							continue
						}
						add("k9-refinement-skip", "call", fn, "", off(es.Pos()), off(es.End()), "", text(es.Pos(), es.End()), line(es.Pos()))
					}
				}
				return true
			})
		}
	}
	sort.SliceStable(all, func(i, j int) bool {
		if all[i].File != all[j].File {
			return all[i].File < all[j].File
		}
		if all[i].Start != all[j].Start {
			return all[i].Start < all[j].Start
		}
		return all[i].Kind < all[j].Kind
	})
	enc := json.NewEncoder(os.Stdout)
	cnt := map[string]int{}
	for _, s := range all {
		enc.Encode(s)
		cnt[s.Kind]++
	}
	fmt.Fprintln(os.Stderr, cnt, len(all))
}
