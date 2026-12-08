package engine

// E8 dev: what does the reason label say during a partial length repair? Scratch only.
import (
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"testing"

	"github.com/leenadav/protocol-detector/go/internal/contracts"
)

func TestE8Dev(t *testing.T) {
	fam := os.Getenv("E8_DEV")
	if fam == "" {
		t.Skip()
	}
	raw, _ := os.ReadFile("../../../migration/fixtures/cases.json")
	var doc struct{ Cases []e1Case }
	json.Unmarshal(raw, &doc)
	d, _ := NewDatagram(contracts.DefaultConfig())
	for _, c := range doc.Cases {
		if c.Label != fam || c.Kind != "datagram" || c.Expected.Observation.Status != "identified" {
			continue
		}
		p, _ := hex.DecodeString(c.Payload)
		j := len(p)
		q := append(append([]byte(nil), p...), 0)
		r, _ := d.Inspect(q, fam)
		fmt.Printf("%s len=%d first=% x\n append0 -> %s | %s\n", c.ID, len(p), p[:24], r.Status, r.Reason)
		for o := 0; o < 40 && o < j; o++ {
			s := append([]byte(nil), q...)
			s[o]++
			r2, _ := d.Inspect(s, fam)
			if r2.Reason != r.Reason {
				fmt.Printf("  +1@%d (%02x) -> %s | %s\n", o, p[o], r2.Status, r2.Reason)
			}
		}
		break
	}
}
