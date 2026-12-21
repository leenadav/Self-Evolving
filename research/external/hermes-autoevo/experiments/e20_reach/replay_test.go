// Scratch engine test. E19 arm F only; the driver fills in counters on the second pass.
package engine

import (
	"encoding/hex"
	"encoding/json"
	"os"
	"strings"
	"testing"

	"github.com/leenadav/protocol-detector/go/internal/contracts"
	// COUNTER_IMPORT
)

func TestE20Replay(t *testing.T) {
	raw, err := os.ReadFile(os.Getenv("E20_CASES"))
	if err != nil {
		t.Fatal(err)
	}
	var doc struct {
		Cases []struct{ ID, Kind, Label, Payload string }
	}
	if err := json.Unmarshal(raw, &doc); err != nil {
		t.Fatal(err)
	}
	d, err := NewDatagram(contracts.DefaultConfig())
	if err != nil {
		t.Fatal(err)
	}
	f, err := os.Create(os.Getenv("E20_OUT"))
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	enc := json.NewEncoder(f)
	allow := os.Getenv("E20_HINTS")
	for _, c := range doc.Cases {
		if c.Kind != "datagram" || c.Label == "" || !DatagramHints[c.Label] {
			continue
		}
		if allow != "" && !strings.Contains(allow, ","+c.Label+",") {
			continue
		}
		p, err := hex.DecodeString(c.Payload)
		if err != nil || len(p) == 0 {
			continue
		}
		hits := map[string]int{}
		// COUNTER_RESET
		o, _ := d.Inspect(p, c.Label)
		if err := enc.Encode([]any{c.ID, c.Label, o.Status, o.ApplicationProtocol, o.Reason, hits}); err != nil {
			t.Fatal(err)
		}
	}
}
