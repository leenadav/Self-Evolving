package main

import (
	"bufio"
	"crypto/sha256"
	"encoding/hex"
	"os"
	"path/filepath"
	"testing"
)

// Coverage-guided fuzzing of one parser, started from the same files; every tried input is kept with the answer.
func FuzzOne(f *testing.F) {
	name, seeds, out := os.Getenv("FMT"), os.Getenv("SEEDS"), os.Getenv("OUT")
	fs, _ := filepath.Glob(filepath.Join(seeds, "*"))
	for _, s := range fs {
		b, _ := os.ReadFile(s)
		f.Add(b)
	}
	w, err := os.CreateTemp(out, "tried")
	if err != nil {
		f.Fatal(err)
	}
	p := parsers[name]
	// The fence (I1_RULE): FORBID names a file of sha256 hex lines, the judged inputs. Such an input is never parsed;
	// it is written with answer byte '2' so the caller counts it, and an all-zero input of the same length is parsed
	// instead so the execution costs the same. With no FORBID nothing changes.
	forbid, err := loadForbid(os.Getenv("FORBID"))
	if err != nil {
		f.Fatal(err)
	}
	f.Fuzz(func(t *testing.T, b []byte) {
		if len(b) > 1<<16 {
			return
		}
		c := fuzzAnswer(p, b, forbid)
		n := len(b)
		w.Write(append([]byte{c, byte(n), byte(n >> 8), byte(n >> 16)}, b...))
	})
}

// loadForbid reads the fence's sha256 hex list (one per line); an empty path means no fence.
func loadForbid(fp string) (map[string]bool, error) {
	forbid := map[string]bool{}
	if fp == "" {
		return forbid, nil
	}
	h, err := os.Open(fp)
	if err != nil {
		return nil, err
	}
	defer h.Close()
	sc := bufio.NewScanner(h)
	for sc.Scan() {
		forbid[sc.Text()] = true
	}
	return forbid, sc.Err()
}

// fuzzAnswer is the answer byte for one fuzzer input: '2' for a fenced input, which is never parsed (an all-zero input of
// the same length is parsed instead, for the same cost, and its answer dropped); otherwise '1' accepted or '0' refused.
func fuzzAnswer(p parser, b []byte, forbid map[string]bool) byte {
	if sum := sha256.Sum256(b); len(forbid) > 0 && forbid[hex.EncodeToString(sum[:])] {
		safe(p, make([]byte, len(b)))
		return '2'
	}
	if safe(p, b) {
		return '1'
	}
	return '0'
}

// TestFuzzForbidSkips checks the fence path: a fenced input is never handed to the parser, other inputs are.
func TestFuzzForbidSkips(t *testing.T) {
	judged, other := []byte("judged input"), []byte("other input")
	d := t.TempDir()
	sum := sha256.Sum256(judged)
	if err := os.WriteFile(filepath.Join(d, "forbid"), []byte(hex.EncodeToString(sum[:])+"\n"), 0o600); err != nil {
		t.Fatal(err)
	}
	forbid, err := loadForbid(filepath.Join(d, "forbid"))
	if err != nil || len(forbid) != 1 {
		t.Fatalf("loadForbid: %v %d", err, len(forbid))
	}
	var seen [][]byte
	p := func(b []byte) bool { seen = append(seen, append([]byte(nil), b...)); return true }
	if c := fuzzAnswer(p, judged, forbid); c != '2' {
		t.Fatalf("fenced answer %q", c)
	}
	for _, b := range seen {
		if string(b) == string(judged) {
			t.Fatal("the parser saw a fenced input")
		}
	}
	if len(seen) != 1 || len(seen[0]) != len(judged) {
		t.Fatalf("expected one same-length stand-in parse, got %d", len(seen))
	}
	if c := fuzzAnswer(p, other, forbid); c != '1' || string(seen[len(seen)-1]) != string(other) {
		t.Fatalf("unfenced input not parsed: %q", c)
	}
	none, _ := loadForbid("")
	if c := fuzzAnswer(p, judged, none); c != '1' {
		t.Fatal("with no fence every input is parsed")
	}
}
