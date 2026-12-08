package engine

// E3: pairwise dependency probing. For byte i, switch to another value the host still accepts, then re-measure the
// acceptance set of byte j. A change means j's constraint is conditioned on i (i is a discriminator / length /
// selector for j). Black-box, verdict interface only. Scratch harness; never committed to the product.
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

func TestE3Pairs(t *testing.T) {
	out := os.Getenv("E3_OUT")
	if out == "" {
		t.Skip("E3_OUT not set")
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
	accSet := func(q []byte, j int, hint, proto string) [4]uint64 {
		var bm [4]uint64
		o := q[j]
		for v := 0; v < 256; v++ {
			q[j] = byte(v)
			r, _ := d.Inspect(q, hint)
			calls++
			if r.Status == "identified" && e1s(r.ApplicationProtocol) == proto {
				bm[v/64] |= 1 << (uint(v) % 64)
			}
		}
		q[j] = o
		return bm
	}
	for _, c := range doc.Cases {
		if c.Kind != "datagram" || c.Expected.Observation.Status != "identified" || !DatagramHints[c.Label] {
			continue
		}
		p, err := hex.DecodeString(c.Payload)
		if err != nil || len(p) == 0 {
			continue
		}
		base, _ := d.Inspect(p, c.Label)
		proto := e1s(base.ApplicationProtocol)
		if base.Status != "identified" {
			continue
		}
		ni, nj := min(len(p), 12), min(len(p), 24)
		q := append([]byte(nil), p...)
		baseAcc := make([][4]uint64, nj)
		for j := 0; j < nj; j++ {
			baseAcc[j] = accSet(q, j, c.Label, proto)
		}
		for i := 0; i < ni; i++ {
			// up to 3 accepted alternative values at i, spread across the range
			var alts []int
			for _, v := range []int{(int(p[i]) + 1) % 256, (int(p[i]) + 128) % 256, (int(p[i]) + 255) % 256, 0, 255, 1} {
				if v != int(p[i]) && (baseAcc[min(i, nj-1)][v/64]>>(uint(v)%64))&1 == 1 && len(alts) < 3 {
					dup := false
					for _, a := range alts {
						dup = dup || a == v
					}
					if !dup {
						alts = append(alts, v)
					}
				}
			}
			for _, a := range alts {
				q[i] = byte(a)
				for j := 0; j < nj; j++ {
					if j == i {
						continue
					}
					bm := accSet(q, j, c.Label, proto)
					if bm != baseAcc[j] {
						rec := map[string]any{"id": c.ID, "family": c.Label, "i": i, "alt": a, "j": j}
						b, _ := json.Marshal(rec)
						w.Write(b)
						w.WriteByte('\n')
					}
				}
				q[i] = p[i]
			}
		}
	}
	fmt.Printf("E3 calls=%d elapsed=%s\n", calls, time.Since(start))
}
