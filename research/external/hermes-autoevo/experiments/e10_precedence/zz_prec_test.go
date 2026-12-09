package engine

// E10: black-box search for precedence collisions (inputs accepted by two validators) and shadowed validators.
// Scratch harness copied into a throwaway worktree; never committed to the product. See PREREG.md.
import (
	"bufio"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"math/rand"
	"os"
	"sort"
	"strings"
	"testing"
	"time"

	"github.com/leenadav/protocol-detector/go/internal/contracts"
)

type e10Case struct {
	ID, Kind, Label, Payload string
	Expected                 struct {
		Observation struct {
			Status string `json:"status"`
		} `json:"observation"`
	} `json:"expected"`
}

func e10p(s *string) string {
	if s == nil {
		return "-"
	}
	return *s
}

type e10Res struct {
	Arm       string         `json:"arm"`
	A         string         `json:"a"`
	B         string         `json:"b"`
	Calls     int            `json:"calls"`
	HA        int            `json:"ha"`
	Kept      int            `json:"kept"`
	Witnesses int            `json:"witnesses"`
	First     string         `json:"first,omitempty"`
	FirstCall int            `json:"first_call"`
	Dispatch  map[string]int `json:"dispatch"`
}

func TestE10Prec(t *testing.T) {
	out := os.Getenv("E10_OUT")
	if out == "" {
		t.Skip("E10_OUT not set")
	}
	Q := 20000
	raw, _ := os.ReadFile("../../../migration/fixtures/cases.json")
	var doc struct{ Cases []e10Case }
	if err := json.Unmarshal(raw, &doc); err != nil {
		t.Fatal(err)
	}
	d, _ := NewDatagram(contracts.DefaultConfig())
	fx := map[string][][]byte{}
	P := map[string]map[string]bool{}
	protoFam := map[string]string{}
	// Amendment A1: identity = owner of the reported name (application protocol, else encryption); the name's
	// prefix before "/" must be a hint family. v0 used application_protocol only, which is nil for 4 families.
	owner := func(o contracts.Observation) string {
		if o.Status != "identified" {
			return "unknown"
		}
		name := "-"
		if o.ApplicationProtocol != nil {
			name = *o.ApplicationProtocol
		} else if o.Encryption != nil {
			name = *o.Encryption
		}
		base := strings.SplitN(name, "/", 2)[0]
		if DatagramHints[base] {
			return base
		}
		return "other:" + name
	}
	for _, c := range doc.Cases {
		if c.Kind != "datagram" || c.Expected.Observation.Status != "identified" || !DatagramHints[c.Label] {
			continue
		}
		p, err := hex.DecodeString(c.Payload)
		if err != nil || len(p) == 0 {
			continue
		}
		o, _ := d.Inspect(p, c.Label)
		if P[c.Label] == nil {
			P[c.Label] = map[string]bool{}
		}
		pr := e10p(o.ApplicationProtocol) + "|" + e10p(o.Encryption) + "|" + owner(o)
		if owner(o) != c.Label {
			P[c.Label]["DROPPED:"+pr] = true
			continue
		}
		fx[c.Label] = append(fx[c.Label], p)
		P[c.Label][pr] = true
		if _, ok := protoFam[pr]; !ok {
			protoFam[pr] = c.Label
		}
	}
	fams := []string{}
	for f := range DatagramHints {
		if len(fx[f]) > 0 {
			fams = append(fams, f)
		}
	}
	sort.Strings(fams)
	_ = protoFam
	H := func(x []byte, F string) (bool, string) {
		o, _ := d.Inspect(x, F)
		return owner(o) == F, o.Reason
	}
	D := func(x []byte) string {
		o, _ := d.Inspect(x, "")
		return owner(o)
	}
	rng := rand.New(rand.NewSource(20261205))
	gen := func(seed []byte, B string) []byte {
		x := append([]byte(nil), seed...)
		n := len(x)
		if n > 64 {
			n = 64
		}
		off := rng.Intn(n)
		if rng.Intn(2) == 0 || len(fx[B]) == 0 {
			x[off] = byte(rng.Intn(256))
			return x
		}
		fb := fx[B][rng.Intn(len(fx[B]))]
		if off >= len(fb) {
			x[off] = byte(rng.Intn(256))
			return x
		}
		L := 1 + rng.Intn(8)
		for i := 0; i < L && off+i < len(x) && off+i < len(fb); i++ {
			x[off+i] = fb[off+i]
		}
		return x
	}
	f, _ := os.Create(out)
	defer f.Close()
	w := bufio.NewWriter(f)
	defer w.Flush()
	emit := func(v any) {
		b, _ := json.Marshal(v)
		w.Write(b)
		w.WriteByte('\n')
	}
	emit(map[string]any{"meta": true, "fams": fams, "P": P, "nfix": func() map[string]int {
		m := map[string]int{}
		for k, v := range fx {
			m[k] = len(v)
		}
		return m
	}()})
	total, start := 0, time.Now()
	record := func(r *e10Res, seen map[string]bool, x []byte) {
		k := hex.EncodeToString(x)
		if seen[k] {
			return
		}
		seen[k] = true
		r.Witnesses++
		if r.First == "" {
			r.First = k
			r.FirstCall = r.Calls
		}
		if r.Witnesses <= 20 {
			r.Dispatch[D(x)]++
		}
	}
	beam := func(arm, A, B, C string, p float64) *e10Res {
		r := &e10Res{Arm: arm, A: A, B: B, Dispatch: map[string]int{}}
		seenW := map[string]bool{}
		seenR := map[string]bool{}
		var bm [][]byte
		for r.Calls < Q {
			if len(bm) == 0 {
				bm = append(bm, fx[A][rng.Intn(len(fx[A]))])
			}
			x := gen(bm[rng.Intn(len(bm))], B)
			ha, _ := H(x, A)
			r.Calls++
			if !ha {
				continue
			}
			r.HA++
			hb, rb := H(x, B)
			r.Calls++
			if hb {
				record(r, seenW, x)
			}
			keep := false
			switch arm {
			case "K1":
				keep = hb || !seenR[rb]
				seenR[rb] = true
			case "Kw":
				oc, _ := d.Inspect(x, C)
				keep = hb || !seenR[oc.Reason]
				seenR[oc.Reason] = true
			case "K0":
				keep = rng.Float64() < p
			}
			if keep {
				r.Kept++
				bm = append(bm, x)
				if len(bm) > 16 {
					bm = bm[1:]
				}
			}
		}
		return r
	}
	for _, A := range fams {
		for _, B := range fams {
			if A == B {
				continue
			}
			// R0
			r0 := &e10Res{Arm: "R0", A: A, B: B, Dispatch: map[string]int{}}
			s0 := map[string]bool{}
			for _, x := range fx[A] {
				hb, _ := H(x, B)
				r0.Calls++
				if hb {
					record(r0, s0, x)
				}
			}
			emit(r0)
			// R1
			r1 := &e10Res{Arm: "R1", A: A, B: B, Dispatch: map[string]int{}}
			s1 := map[string]bool{}
			for r1.Calls < Q {
				x := fx[A][rng.Intn(len(fx[A]))]
				for s := 1 + rng.Intn(4); s > 0; s-- {
					x = gen(x, B)
				}
				ha, _ := H(x, A)
				r1.Calls++
				if !ha {
					continue
				}
				r1.HA++
				hb, _ := H(x, B)
				r1.Calls++
				if hb {
					record(r1, s1, x)
				}
			}
			emit(r1)
			// R2 crossover
			r2 := &e10Res{Arm: "R2", A: A, B: B, Dispatch: map[string]int{}}
			s2 := map[string]bool{}
			for r2.Calls < Q {
				fa := fx[A][rng.Intn(len(fx[A]))]
				fb := fx[B][rng.Intn(len(fx[B]))]
				m := len(fa)
				if len(fb) < m {
					m = len(fb)
				}
				c := 1 + rng.Intn(m)
				var x []byte
				if rng.Intn(2) == 0 {
					x = append(append([]byte(nil), fb[:c]...), fa[c:]...)
				} else {
					x = append(append([]byte(nil), fa[:c]...), fb[c:]...)
				}
				ha, _ := H(x, A)
				r2.Calls++
				if !ha {
					continue
				}
				r2.HA++
				hb, _ := H(x, B)
				r2.Calls++
				if hb {
					record(r2, s2, x)
				}
			}
			emit(r2)
			k1 := beam("K1", A, B, "", 0)
			emit(k1)
			p := 0.0
			if k1.HA > 0 {
				p = float64(k1.Kept) / float64(k1.HA)
			}
			emit(beam("K0", A, B, "", p))
			others := []string{}
			for _, c := range fams {
				if c != A && c != B {
					others = append(others, c)
				}
			}
			emit(beam("Kw", A, B, others[rng.Intn(len(others))], 0))
			total += 5*Q + len(fx[A])
		}
		fmt.Printf("A=%s done, elapsed=%s\n", A, time.Since(start))
	}
	// shadow sampling
	for _, F := range fams {
		disp := map[string]int{}
		fdisp := map[string]int{}
		for _, x := range fx[F] {
			fdisp[D(x)]++
		}
		kept := 0
		for i := 0; i < 400; i++ {
			x := fx[F][rng.Intn(len(fx[F]))]
			for s := 1 + rng.Intn(3); s > 0; s-- {
				x = gen(x, F)
			}
			if ok, _ := H(x, F); ok {
				kept++
				disp[D(x)]++
			}
		}
		emit(map[string]any{"shadow": F, "kept": kept, "dispatch": disp, "fixture_dispatch": fdisp})
	}
	fmt.Printf("E10 counted calls~%d elapsed=%s\n", total, time.Since(start))
}
