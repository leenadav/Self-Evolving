// Emit comparison spans and operator/RHS byte offsets for E19's edits.
package main

import (
	"fmt"
	"go/ast"
	"go/parser"
	"go/token"
	"os"
)

func main() {
	for _, name := range os.Args[1:] {
		fs := token.NewFileSet()
		file, err := parser.ParseFile(fs, name, nil, 0)
		if err != nil {
			panic(err)
		}
		off := func(p token.Pos) int { return fs.PositionFor(p, false).Offset }
		ast.Inspect(file, func(n ast.Node) bool {
			b, ok := n.(*ast.BinaryExpr)
			if ok && b.Op.Precedence() == 3 {
				fmt.Println(name, off(b.Pos()), off(b.End()), off(b.OpPos), off(b.Y.Pos()))
			}
			return true
		})
	}
}
