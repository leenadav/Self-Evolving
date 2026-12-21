package engine

// E19: revision change detection by black-box decision profiles. Scratch harness copied into a throwaway worktree;
// never committed to the product. Inputs: E19_CASES (a frozen copy of migration/fixtures/cases.json from e5c0f90,
// so every build sees the same inputs). Output E19_OUT: one line per (family, arm): "fam arm n accepted sha256",
// where the digest covers the ordered decision vector. Arms: F (committed fixtures of the family, full outcome key),
// P (exhaustive single-byte near-misses of its identified fixtures, offsets < 64, accept bit), PK (same inputs,
// full outcome key), R (random strings, same count and lengths as P, accept bit).
import (
	"bufio"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"hash"
	"math/rand"
	"os"
	"sort"
	"testing"

	"github.com/leenadav/protocol-detector/go/internal/contracts"
)

type e19Case struct {
	ID, Kind, Label, Payload string
	Expected                 struct {
		Observation struct {
			Status              string  `json:"status"`
			ApplicationProtocol *string `json:"application_protocol"`
		} `json:"observation"`
	} `json:"expected"`
}

func e19s(s *string) string {
	if s == nil {
		return "-"
	}
	return *s
}

func e19seed(parts ...any) int64 {
	h := sha256.Sum256([]byte(fmt.Sprint(parts...)))
	return int64(binary.LittleEndian.Uint64(h[:8]) & 0x7fffffffffffffff)
}

type e19Acc struct {
	n, acc int
	h      hash.Hash
}

func (a *e19Acc) add(s string, ok bool) {
	a.n++
	if ok {
		a.acc++
	}
	a.h.Write([]byte(s))
	a.h.Write([]byte{0})
}

func TestE19RevDiff(t *testing.T) {
	in, out := os.Getenv("E19_CASES"), os.Getenv("E19_OUT")
	if in == "" || out == "" {
		t.Skip("E19_CASES/E19_OUT not set")
	}
	raw, err := os.ReadFile(in)
	if err != nil {
		t.Fatal(err)
	}
	var doc struct{ Cases []e19Case }
	if err := json.Unmarshal(raw, &doc); err != nil {
		t.Fatal(err)
	}
	d, err := NewDatagram(contracts.DefaultConfig())
	if err != nil {
		t.Fatal(err)
	}
	arms := map[string]*e19Acc{}
	get := func(fam, arm string) *e19Acc {
		k := fam + " " + arm
		if arms[k] == nil {
			arms[k] = &e19Acc{h: sha256.New()}
		}
		return arms[k]
	}
	key := func(q []byte, hint string) (string, string) {
		o, _ := d.Inspect(q, hint)
		return fmt.Sprintf("%s|%s|%s", o.Status, e19s(o.ApplicationProtocol), o.Reason), e19s(o.ApplicationProtocol)
	}
	for _, c := range doc.Cases {
		if c.Kind != "datagram" || c.Label == "" || !DatagramHints[c.Label] {
			continue
		}
		p, err := hex.DecodeString(c.Payload)
		if err != nil || len(p) == 0 {
			continue
		}
		fam := c.Label
		k, _ := key(p, fam)
		get(fam, "F").add(k, false)
		if c.Expected.Observation.Status != "identified" || c.Expected.Observation.ApplicationProtocol == nil {
			continue
		}
		want := *c.Expected.Observation.ApplicationProtocol
		r := rand.New(rand.NewSource(e19seed("e19rnd", c.ID)))
		n := len(p)
		if n > 64 {
			n = 64
		}
		q := make([]byte, len(p))
		for off := 0; off < n; off++ {
			for v := 0; v < 256; v++ {
				copy(q, p)
				q[off] = byte(v)
				k, pr := key(q, fam)
				ok := len(k) > 11 && k[:11] == "identified|" && pr == want
				get(fam, "P").add(map[bool]string{true: "1", false: "0"}[ok], ok)
				get(fam, "PK").add(k, ok)
				rq := make([]byte, len(p))
				r.Read(rq)
				k, pr = key(rq, fam)
				ok = len(k) > 11 && k[:11] == "identified|" && pr == want
				get(fam, "R").add(map[bool]string{true: "1", false: "0"}[ok], ok)
			}
		}
	}
	names := make([]string, 0, len(arms))
	for k := range arms {
		names = append(names, k)
	}
	sort.Strings(names)
	f, _ := os.Create(out)
	defer f.Close()
	w := bufio.NewWriter(f)
	defer w.Flush()
	for _, k := range names {
		a := arms[k]
		fmt.Fprintf(w, "%s %d %d %x\n", k, a.n, a.acc, a.h.Sum(nil))
	}
}
