package engine

// E8 amendment A1: reason-guided repair search (the reason label as a multi-class oracle) and its blind control.
// Scratch harness; never committed to the product.
import (
	"bufio"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"math/rand"
	"os"
	"sort"
	"testing"
	"time"

	"github.com/leenadav/protocol-detector/go/internal/contracts"
)

type e8Edit struct {
	Op    string `json:"op"`
	J     int    `json:"j"`
	Min   []int  `json:"min"`
	Found bool   `json:"found"`
	Calls int    `json:"calls"`
	Kept  []int  `json:"kept"`
}

func TestE8Guided(t *testing.T) {
	out := os.Getenv("E8G_OUT")
	if out == "" {
		t.Skip("E8G_OUT not set")
	}
	raw, _ := os.ReadFile("../../../migration/fixtures/cases.json")
	var doc struct{ Cases []e1Case }
	if err := json.Unmarshal(raw, &doc); err != nil {
		t.Fatal(err)
	}
	d, _ := NewDatagram(contracts.DefaultConfig())
	f, _ := os.Create(out)
	defer f.Close()
	w := bufio.NewWriter(f)
	defer w.Flush()
	rng := rand.New(rand.NewSource(20261203))
	calls, start := 0, time.Now()
	for _, c := range doc.Cases {
		if c.Kind != "datagram" || c.Expected.Observation.Status != "identified" || c.Label == "" {
			continue
		}
		p, err := hex.DecodeString(c.Payload)
		if err != nil || len(p) == 0 || !DatagramHints[c.Label] {
			continue
		}
		hint := c.Label
		base, _ := d.Inspect(p, hint)
		if base.Status != "identified" {
			continue
		}
		proto := e1s(base.ApplicationProtocol)
		cnt := 0
		look := func(q []byte) (bool, string) {
			cnt++
			r, _ := d.Inspect(q, hint)
			return r.Status == "identified" && e1s(r.ApplicationProtocol) == proto, string(r.Status) + "|" + r.Reason
		}
		n := len(p)
		if n > 64 {
			n = 64
		}
		var single []int
		for o := 0; o < n; o++ {
			q := append([]byte(nil), p...)
			k := 0
			for v := 0; v < 256 && k < 2; v++ {
				q[o] = byte(v)
				if a, _ := look(q); a {
					k++
				}
			}
			if k == 1 {
				single = append(single, o)
			}
		}
		apply := func(q []byte, s []int, delta byte) []byte {
			r := append([]byte(nil), q...)
			for _, o := range s {
				r[o] += delta
			}
			return r
		}
		prune := func(q []byte, s []int, delta byte) []int {
			cur := append([]int(nil), s...)
			for i := 0; i < len(cur); {
				t := append(append([]int(nil), cur[:i]...), cur[i+1:]...)
				if a, _ := look(apply(q, t, delta)); a {
					cur = t
				} else {
					i++
				}
			}
			return cur
		}
		search := func(q []byte, elig []int, delta byte, blind bool, keep []int) e8Edit {
			c0 := cnt
			e := e8Edit{}
			if a, _ := look(q); a {
				e.Found = true
				e.Min = []int{}
				e.Calls = cnt - c0
				return e
			}
			_, r0 := look(q)
			seen := map[string]int{r0: 0}
			beam := [][]int{{}}
			for depth := 0; depth < 10 && len(beam) > 0; depth++ {
				var next, pool [][]int
				for _, s := range beam {
					lo := -1
					if len(s) > 0 {
						lo = s[len(s)-1]
					}
					for _, o := range elig {
						if o <= lo {
							continue
						}
						t := append(append([]int(nil), s...), o)
						a, r := look(apply(q, t, delta))
						if a {
							e.Found = true
							e.Min = prune(q, t, delta)
							e.Calls = cnt - c0
							e.Kept = append(e.Kept, len(next))
							return e
						}
						if blind {
							pool = append(pool, t)
						} else if n, ok := seen[r]; !ok || (n < 2 && n > 0) {
							if !ok {
								seen[r] = 1
							} else {
								seen[r] = n + 1
							}
							if len(next) < 16 {
								next = append(next, t)
							}
						}
					}
				}
				if blind {
					kk := 0
					if depth < len(keep) {
						kk = keep[depth]
					}
					rng.Shuffle(len(pool), func(i, j int) { pool[i], pool[j] = pool[j], pool[i] })
					if kk > len(pool) {
						kk = len(pool)
					}
					next = pool[:kk]
				}
				e.Kept = append(e.Kept, len(next))
				beam = next
			}
			e.Calls = cnt - c0
			return e
		}
		maxJ := len(p)
		if maxJ > 66 {
			maxJ = 66
		}
		js := []int{}
		for j := 1; j <= maxJ; j++ {
			js = append(js, j)
		}
		if len(p) > maxJ {
			js = append(js, len(p))
		}
		var guided, blind []e8Edit
		for _, op := range []string{"ins", "del"} {
			for _, j0 := range js {
				j := j0
				if op == "del" {
					if j > len(p)-1 {
						if j0 != len(p) {
							continue
						}
						j = len(p) - 1
					}
				}
				var elig []int
				for _, o := range single {
					if o < j {
						elig = append(elig, o)
					}
				}
				sort.Ints(elig)
				var q []byte
				delta := byte(1)
				if op == "ins" {
					q = append(append(append([]byte(nil), p[:j]...), 0), p[j:]...)
				} else {
					q = append(append([]byte(nil), p[:j]...), p[j+1:]...)
					delta = 0xff
				}
				g := search(q, elig, delta, false, nil)
				g.Op, g.J = op, j
				b := search(q, elig, delta, true, g.Kept)
				b.Op, b.J = op, j
				guided = append(guided, g)
				blind = append(blind, b)
			}
		}
		calls += cnt
		rec := map[string]any{"id": c.ID, "family": c.Label, "len": len(p), "single": single,
			"guided": guided, "blind": blind}
		bb, _ := json.Marshal(rec)
		w.Write(bb)
		w.WriteByte('\n')
	}
	fmt.Printf("E8G calls=%d elapsed=%s\n", calls, time.Since(start))
}
