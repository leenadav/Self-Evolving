package engine

// E1: reason-labelled membership probing. Black-box structure extraction from the host using only its public
// verdict interface (status, protocol, reason). Scratch harness, copied into a throwaway worktree; never committed
// to the product. Output: one JSON line per (fixture, offset) with, for each distinct outcome, a 256-bit bitmap of
// the byte values that produced it.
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

type e1Case struct {
	ID, Kind, Label, Payload string
	Hint                     *string
	Expected                 struct {
		Observation struct {
			Status              string  `json:"status"`
			ApplicationProtocol *string `json:"application_protocol"`
		} `json:"observation"`
	} `json:"expected"`
}

func e1s(s *string) string {
	if s == nil {
		return "-"
	}
	return *s
}

func TestE1Probe(t *testing.T) {
	out := os.Getenv("E1_OUT")
	if out == "" {
		t.Skip("E1_OUT not set")
	}
	raw, err := os.ReadFile("../../../migration/fixtures/cases.json")
	if err != nil {
		t.Fatal(err)
	}
	var doc struct{ Cases []e1Case }
	if err := json.Unmarshal(raw, &doc); err != nil {
		t.Fatal(err)
	}
	d, err := NewDatagram(contracts.DefaultConfig())
	if err != nil {
		t.Fatal(err)
	}
	f, _ := os.Create(out)
	defer f.Close()
	w := bufio.NewWriter(f)
	defer w.Flush()
	maxOff := 64
	calls, start := 0, time.Now()
	for _, c := range doc.Cases {
		if c.Kind != "datagram" || c.Expected.Observation.Status != "identified" || c.Label == "" {
			continue
		}
		p, err := hex.DecodeString(c.Payload)
		if err != nil || len(p) == 0 {
			continue
		}
		hint := c.Label
		if !DatagramHints[hint] {
			continue
		}
		base, _ := d.Inspect(p, hint)
		baseKey := fmt.Sprintf("%s|%s|%s", base.Status, e1s(base.ApplicationProtocol), base.Reason)
		calls++
		n := len(p)
		if n > maxOff {
			n = maxOff
		}
		for off := 0; off < n; off++ {
			outcomes := map[string][]uint64{}
			q := append([]byte(nil), p...)
			for v := 0; v < 256; v++ {
				q[off] = byte(v)
				o, _ := d.Inspect(q, hint)
				calls++
				k := fmt.Sprintf("%s|%s|%s", o.Status, e1s(o.ApplicationProtocol), o.Reason)
				bm := outcomes[k]
				if bm == nil {
					bm = make([]uint64, 4)
					outcomes[k] = bm
				}
				bm[v/64] |= 1 << (uint(v) % 64)
			}
			rec := map[string]any{"id": c.ID, "family": c.Label, "len": len(p), "off": off, "orig": p[off],
				"base": baseKey, "outcomes": outcomes}
			b, _ := json.Marshal(rec)
			w.Write(b)
			w.WriteByte('\n')
		}
	}
	fmt.Printf("E1 calls=%d elapsed=%s\n", calls, time.Since(start))
}
