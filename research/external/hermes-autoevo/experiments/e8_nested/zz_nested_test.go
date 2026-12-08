package engine

// E8: active discovery of nested length relations. For each identified datagram fixture: find singleton offsets
// (exactly one accepted byte value), then for each 1-byte insertion/deletion find the minimal sets of singleton
// bytes whose +1/-1 adjustment restores acceptance. Black-box, verdict interface only. Scratch harness; never
// committed to the product.
import (
	"bufio"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"testing"
	"time"

	"github.com/leenadav/protocol-detector/go/internal/contracts"
)

func TestE8Nested(t *testing.T) {
	out := os.Getenv("E8_OUT")
	if out == "" {
		t.Skip("E8_OUT not set")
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
		calls++
		if base.Status != "identified" {
			continue
		}
		proto := e1s(base.ApplicationProtocol)
		ok := func(q []byte) bool {
			calls++
			r, _ := d.Inspect(q, hint)
			return r.Status == "identified" && e1s(r.ApplicationProtocol) == proto
		}
		n := len(p)
		if n > 64 {
			n = 64
		}
		var single []int
		for o := 0; o < n; o++ {
			q := append([]byte(nil), p...)
			cnt := 0
			for v := 0; v < 256 && cnt < 2; v++ {
				q[o] = byte(v)
				if ok(q) {
					cnt++
				}
			}
			if cnt == 1 {
				single = append(single, o)
			}
		}
		type edit struct {
			Op   string  `json:"op"`
			J    int     `json:"j"`
			Min  [][]int `json:"min"`
			Size int     `json:"size"`
		}
		var edits []edit
		maxJ := len(p)
		if maxJ > 66 {
			maxJ = 66
		}
		// always include the tail edits (append, delete last byte) even for long fixtures
		js := []int{}
		for j := 1; j <= maxJ; j++ {
			js = append(js, j)
		}
		if len(p) > maxJ {
			js = append(js, len(p))
		}
		for _, op := range []string{"ins", "del"} {
			for _, j := range js {
				if op == "del" && j >= len(p) {
					if j == len(p) {
						j = len(p) - 1 // delete last byte
					} else {
						continue
					}
				}
				var elig []int
				for _, o := range single {
					if o < j {
						elig = append(elig, o)
					}
				}
				if len(elig) > 12 {
					elig = elig[len(elig)-12:]
				}
				var q []byte
				if op == "ins" {
					q = append(append(append([]byte(nil), p[:j]...), 0), p[j:]...)
				} else {
					q = append(append([]byte(nil), p[:j]...), p[j+1:]...)
				}
				delta := byte(1)
				if op == "del" {
					delta = 0xff
				}
				e := edit{Op: op, J: j, Size: -1}
				found := false
				for size := 0; size <= 4 && size <= len(elig) && !found; size++ {
					idx := make([]int, size)
					for i := range idx {
						idx[i] = i
					}
					for {
						r := append([]byte(nil), q...)
						var set []int
						for _, i := range idx {
							r[elig[i]] += delta
							set = append(set, elig[i])
						}
						if ok(r) {
							found = true
							e.Size = size
							if len(e.Min) < 8 {
								e.Min = append(e.Min, set)
							}
						}
						// next combination
						i := size - 1
						for i >= 0 && idx[i] == len(elig)-size+i {
							i--
						}
						if i < 0 {
							break
						}
						idx[i]++
						for k := i + 1; k < size; k++ {
							idx[k] = idx[k-1] + 1
						}
					}
				}
				edits = append(edits, e)
			}
		}
		rec := map[string]any{"id": c.ID, "family": c.Label, "len": len(p), "single": single, "edits": edits}
		b, _ := json.Marshal(rec)
		w.Write(b)
		w.WriteByte('\n')
	}
	fmt.Printf("E8 calls=%d elapsed=%s\n", calls, time.Since(start))
}
