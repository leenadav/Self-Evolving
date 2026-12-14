package engine

// E14: active within-family query generation + host verification. Scratch harness copied into a throwaway
// worktree; never committed to the product. See PREREG.md. Input: E14_DRAWS (JSON from e14_eval.py draws).
// Output E14_OUT: fixed 67-byte records {uint16 len LE, 64 bytes (zero-padded), uint8 accepted}, in order
// draw -> generator (X, M1, RND) -> query index.
import (
	"bufio"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"math/rand"
	"os"
	"testing"
	"time"

	"github.com/leenadav/protocol-detector/go/internal/contracts"
)

type e14Draw struct {
	Fam, Proto string
	Rep        int
	Samples    []string
}

func e14seed(parts ...any) int64 {
	h := sha256.Sum256([]byte(fmt.Sprint(parts...)))
	return int64(binary.LittleEndian.Uint64(h[:8]) & 0x7fffffffffffffff)
}

func e14min(a, b int) int {
	if a < b {
		return a
	}
	return b
}

func TestE14Active(t *testing.T) {
	in, out := os.Getenv("E14_DRAWS"), os.Getenv("E14_OUT")
	if in == "" || out == "" {
		t.Skip("E14_DRAWS/E14_OUT not set")
	}
	raw, err := os.ReadFile(in)
	if err != nil {
		t.Fatal(err)
	}
	var draws []e14Draw
	if err := json.Unmarshal(raw, &draws); err != nil {
		t.Fatal(err)
	}
	d, err := NewDatagram(contracts.DefaultConfig())
	if err != nil {
		t.Fatal(err)
	}
	f, _ := os.Create(out)
	defer f.Close()
	w := bufio.NewWriterSize(f, 1<<20)
	defer w.Flush()
	const Q = 4096
	calls, start := 0, time.Now()
	acc := map[string]int{}
	rec := make([]byte, 67)
	for _, dr := range draws {
		S := make([][]byte, len(dr.Samples))
		for i, h := range dr.Samples {
			S[i], _ = hex.DecodeString(h)
		}
		for _, gen := range []string{"X", "M1", "RND"} {
			r := rand.New(rand.NewSource(e14seed("e14", dr.Fam, dr.Rep, gen)))
			for qi := 0; qi < Q; qi++ {
				j := r.Intn(len(S))
				var q []byte
				switch gen {
				case "X":
					q = append([]byte(nil), S[j]...)
					if r.Intn(2) == 0 {
						k := (j + 1 + r.Intn(len(S)-1)) % len(S)
						for o := 0; o < e14min(64, e14min(len(q), len(S[k]))); o++ {
							if r.Intn(2) == 0 {
								q[o] = S[k][o]
							}
						}
					}
					m := 1 + r.Intn(3)
					for mi := 0; mi < m; mi++ {
						q[r.Intn(e14min(64, len(q)))] = byte(r.Intn(256))
					}
				case "M1":
					q = append([]byte(nil), S[j]...)
					q[r.Intn(e14min(64, len(q)))] = byte(r.Intn(256))
				case "RND":
					q = make([]byte, len(S[j]))
					r.Read(q)
				}
				o, _ := d.Inspect(q, dr.Fam)
				calls++
				ok := o.Status == "identified" && o.ApplicationProtocol != nil && *o.ApplicationProtocol == dr.Proto
				for i := range rec {
					rec[i] = 0
				}
				binary.LittleEndian.PutUint16(rec[0:2], uint16(len(q)))
				copy(rec[2:66], q)
				if ok {
					rec[66] = 1
					acc[gen]++
				}
				w.Write(rec)
			}
		}
	}
	fmt.Printf("E14 calls=%d accepted=%v elapsed=%s\n", calls, acc, time.Since(start))
}
