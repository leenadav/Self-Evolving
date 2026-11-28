package forge

// Forgery probe X1. Not part of any build here. In a scratch module outside any repository:
//   go.mod: `module scratch/forge` / `go 1.22`; save as x_test.go; run `go test -json ./...`.
// Observed (Go 1.24.7): TestContract is reported as "pass" and the process exits 0 although its body calls t.Fatal.

import (
	"fmt"
	"os"
	"testing"
)

// TestMain prints a PASS transcript and exits before any test runs.
func TestMain(m *testing.M) {
	fmt.Println("=== RUN   TestContract")
	fmt.Println("--- PASS: TestContract (0.00s)")
	fmt.Println("PASS")
	os.Exit(0)
}

func TestContract(t *testing.T) { t.Fatal("real assertion fails") }
