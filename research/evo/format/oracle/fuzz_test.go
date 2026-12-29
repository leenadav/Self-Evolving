package main

import (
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
	f.Fuzz(func(t *testing.T, b []byte) {
		if len(b) > 1<<16 {
			return
		}
		c := byte('0')
		if safe(p, b) {
			c = '1'
		}
		n := len(b)
		w.Write(append([]byte{c, byte(n), byte(n >> 8), byte(n >> 16)}, b...))
	})
}
