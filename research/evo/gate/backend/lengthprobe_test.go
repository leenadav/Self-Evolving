package engine

// EDv0 boundary-length probe (gate-owned text; the backend copies it into the job's go/internal/engine/ as
// zz_edv0_lengthprobe_test.go and runs only this test). For every hint in "" plus every family the engine lists
// (Families(), so no diff-specific choice), both transports (a stream Inspector fed once and ended, the Datagram
// inspector), four input patterns and every length 0..L_max, it records each input on which the engine panics or
// does not return within the per-call timeout. Inputs are fixed by the seed and the length; nothing depends on the
// diff. The backend runs it on the parent and on the candidate and rejects only on a failure the parent does not
// have on the same input (anchor-relative).
//
// Parameters (environment): EDV0_PROBE_LMAX, EDV0_PROBE_SEED, EDV0_PROBE_TIMEOUT_MS, EDV0_PROBE_OUT (a file).
// Output: one JSON object {"lmax", "seed", "calls", "failures": ["<transport>|<hint>|<pattern>|<n>|<panic|timeout>", ...]}.

import (
	"encoding/binary"
	"encoding/json"
	"math/rand"
	"os"
	"strconv"
	"testing"
	"time"

	"github.com/leenadav/protocol-detector/go/internal/contracts"
)

var edv0Patterns = []string{"zeros", "random", "len16le", "len16be"}

func edv0Input(pattern string, n int, seed int64) []byte {
	b := make([]byte, n)
	switch pattern {
	case "random":
		r := rand.New(rand.NewSource(seed*1000003 + int64(n)))
		r.Read(b)
	case "len16le":
		if n >= 2 {
			binary.LittleEndian.PutUint16(b, uint16(n))
		}
	case "len16be":
		if n >= 2 {
			binary.BigEndian.PutUint16(b, uint16(n))
		}
	}
	return b
}

// edv0Exact copies b into a slice whose capacity is its length (nil for length 0), so a read past the end panics as it would
// on a buffer of exactly that size; append-based copies round the capacity up and hide such reads.
func edv0Exact(b []byte) []byte {
	if len(b) == 0 {
		return nil
	}
	c := make([]byte, len(b))
	copy(c, b)
	return c[:len(b):len(b)]
}

func edv0Env(name string, def int64) int64 {
	if v, err := strconv.ParseInt(os.Getenv(name), 10, 64); err == nil {
		return v
	}
	return def
}

// edv0Call runs f with a recover and a timeout; it returns "", "panic" or "timeout".
func edv0Call(timeout time.Duration, f func()) string {
	done := make(chan string, 1)
	go func() {
		defer func() {
			if r := recover(); r != nil {
				done <- "panic"
			}
		}()
		f()
		done <- ""
	}()
	select {
	case r := <-done:
		return r
	case <-time.After(timeout):
		return "timeout"
	}
}

func TestEDV0LengthProbe(t *testing.T) {
	out := os.Getenv("EDV0_PROBE_OUT")
	if out == "" {
		t.Skip("EDV0_PROBE_OUT not set: only the EDv0 gate runs this probe")
	}
	lmax := int(edv0Env("EDV0_PROBE_LMAX", 1500))
	seed := edv0Env("EDV0_PROBE_SEED", 0)
	timeout := time.Duration(edv0Env("EDV0_PROBE_TIMEOUT_MS", 2000)) * time.Millisecond
	cfg := contracts.DefaultConfig()
	hints := append([]string{""}, Families()...)
	failures := []string{}
	calls := 0
	for _, hint := range hints {
		for _, pattern := range edv0Patterns {
			for n := 0; n <= lmax; n++ {
				data := edv0Input(pattern, n, seed)
				calls += 2
				if r := edv0Call(timeout, func() {
					in, err := New(cfg, hint)
					if err != nil {
						return
					}
					in.Feed(edv0Exact(data))
					in.End("eof")
				}); r != "" {
					failures = append(failures, "stream|"+hint+"|"+pattern+"|"+strconv.Itoa(n)+"|"+r)
				}
				if r := edv0Call(timeout, func() {
					d, err := NewDatagram(cfg)
					if err != nil {
						return
					}
					_, _ = d.Inspect(edv0Exact(data), hint)
				}); r != "" {
					failures = append(failures, "datagram|"+hint+"|"+pattern+"|"+strconv.Itoa(n)+"|"+r)
				}
			}
		}
	}
	b, _ := json.Marshal(map[string]interface{}{"lmax": lmax, "seed": seed, "calls": calls, "failures": failures})
	if err := os.WriteFile(out, b, 0o600); err != nil {
		t.Fatal(err)
	}
}
