package engine

// E10 exploratory falsification (after the primary run): (1) the known 48-byte QUIC v1 Handshake under hints ntp,
// quic and none; (2) for H-accepted samples of each family, how unhinted dispatch fails (status + reason), to see
// whether precedence false-attribution (another validator claiming the input and failing) is visible.
import (
	"encoding/hex"
	"encoding/json"
	"fmt"
	"math/rand"
	"os"
	"sort"
	"strings"
	"testing"

	"github.com/leenadav/protocol-detector/go/internal/contracts"
)

func TestE10Falsify(t *testing.T) {
	if os.Getenv("E10F") == "" {
		t.Skip()
	}
	d, _ := NewDatagram(contracts.DefaultConfig())
	hs := make([]byte, 48)
	copy(hs, []byte{0xe3, 0, 0, 0, 1, 8, 1, 2, 3, 4, 5, 6, 7, 8, 8, 9, 9, 9, 9, 9, 9, 9, 9, 0x40, 0x17})
	for i := 25; i < 48; i++ {
		hs[i] = byte(i * 7)
	}
	for _, h := range []string{"ntp", "quic", ""} {
		o, _ := d.Inspect(hs, h)
		fmt.Printf("HS hint=%q status=%s proto=%s enc=%s reason=%q\n", h, o.Status, e10p(o.ApplicationProtocol), e10p(o.Encryption), o.Reason)
	}
	te := append([]byte{0, 5, 0, 1}, []byte("File not found\x00")...)
	ts := append([]byte{0, 5, 0, 1}, []byte("nf\x00")...)
	for _, x := range [][]byte{te, ts} {
		for _, h := range []string{"tftp", ""} {
			o, _ := d.Inspect(x, h)
			fmt.Printf("TFTPERR len=%d hint=%q status=%s proto=%s reason=%q\n", len(x), h, o.Status, e10p(o.ApplicationProtocol), o.Reason)
		}
	}
	raw, _ := os.ReadFile("../../../migration/fixtures/cases.json")
	var doc struct{ Cases []e10Case }
	json.Unmarshal(raw, &doc)
	fx := map[string][][]byte{}
	for _, c := range doc.Cases {
		if c.Kind != "datagram" || c.Expected.Observation.Status != "identified" || !DatagramHints[c.Label] {
			continue
		}
		p, _ := hex.DecodeString(c.Payload)
		if len(p) > 0 {
			fx[c.Label] = append(fx[c.Label], p)
		}
	}
	rng := rand.New(rand.NewSource(7))
	fams := []string{}
	for f := range fx {
		fams = append(fams, f)
	}
	sort.Strings(fams)
	for _, F := range fams {
		fcnt := map[string]int{}
		for _, x := range fx[F] {
			u, _ := d.Inspect(x, "")
			if u.Status != "identified" {
				r := u.Reason
				if len(r) > 60 {
					r = r[:60]
				}
				fcnt[string(u.Status)+": "+r]++
			}
		}
		if len(fcnt) > 0 {
			fmt.Printf("FIX %s n=%d unhinted-fail: %v\n", F, len(fx[F]), fcnt)
		}
	}
	for _, F := range fams {
		cnt := map[string]int{}
		n := 0
		for i := 0; i < 400; i++ {
			x := append([]byte(nil), fx[F][rng.Intn(len(fx[F]))]...)
			for s := 1 + rng.Intn(3); s > 0; s-- {
				m := len(x)
				if m > 64 {
					m = 64
				}
				x[rng.Intn(m)] = byte(rng.Intn(256))
			}
			o, _ := d.Inspect(x, F)
			if o.Status != "identified" {
				continue
			}
			n++
			u, _ := d.Inspect(x, "")
			if u.Status == "identified" {
				continue
			}
			r := u.Reason
			if len(r) > 60 {
				r = r[:60]
			}
			cnt[string(u.Status)+": "+r]++
		}
		parts := []string{}
		for k, v := range cnt {
			parts = append(parts, fmt.Sprintf("%d×%s", v, k))
		}
		sort.Strings(parts)
		if len(parts) > 0 {
			fmt.Printf("FAM %s acc=%d unhinted-fail: %s\n", F, n, strings.Join(parts, " | "))
		}
	}
}
