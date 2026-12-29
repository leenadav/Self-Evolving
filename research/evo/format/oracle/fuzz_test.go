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
	forbid := map[string]bool{}
	if fp := os.Getenv("FORBID"); fp != "" {
		h, err := os.Open(fp)
		if err != nil {
			f.Fatal(err)
		}
		sc := bufio.NewScanner(h)
		for sc.Scan() {
			forbid[sc.Text()] = true
		}
		h.Close()
	}
	f.Fuzz(func(t *testing.T, b []byte) {
		if len(b) > 1<<16 {
			return
		}
		c := byte('0')
		if sum := sha256.Sum256(b); len(forbid) > 0 && forbid[hex.EncodeToString(sum[:])] {
			c = '2'
			safe(p, make([]byte, len(b))) // same-length zeros: the latency of a real run, answer thrown away
		} else if safe(p, b) {
			c = '1'
		}
		n := len(b)
		w.Write(append([]byte{c, byte(n), byte(n >> 8), byte(n >> 16)}, b...))
	})
}
