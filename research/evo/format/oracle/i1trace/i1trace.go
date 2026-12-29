// Package i1trace receives the Go compiler's comparison hooks (build with -gcflags=all=-d=libfuzzer) and records, per
// comparison, an opaque site id (a hash of the call-site address, never resolved to a name), the width, the operands
// and whether one is a compile-time constant. I1 (phase 4): the engine sees these records, never source or symbols.
package i1trace

import (
	"runtime"
	_ "unsafe"
)

// Rec is one comparison. W is 1, 2, 4 or 8; 0 means a string comparison (SA, SB).
type Rec struct {
	Site   uint32
	W      uint8
	Const  bool
	A, B   uint64
	SA, SB string
}

const Max = 1 << 16 // records kept per input; the rest are counted in Dropped

var (
	on      bool
	busy    bool
	recs    []Rec
	Dropped int
)

// Start clears the records and starts recording; Stop stops and returns them.
func Start()      { recs, Dropped, on = recs[:0], 0, true }
func Stop() []Rec { on = false; return recs }

func site(skip int) uint32 {
	var pc [1]uintptr
	runtime.Callers(skip, pc[:])
	x := uint64(pc[0]) * 0x9E3779B97F4A7C15 // opaque: a multiplicative hash of the address
	return uint32(x >> 32)
}

func add(w uint8, c bool, a, b uint64) {
	if !on || busy {
		return
	}
	busy = true
	if len(recs) < Max {
		recs = append(recs, Rec{Site: site(4), W: w, Const: c, A: a, B: b})
	} else {
		Dropped++
	}
	busy = false
}

func addS(a, b string) {
	if !on || busy {
		return
	}
	busy = true
	if len(recs) < Max {
		recs = append(recs, Rec{Site: site(4), SA: a, SB: b})
	} else {
		Dropped++
	}
	busy = false
}

//go:linkname libfuzzerTraceCmp1 runtime.libfuzzerTraceCmp1
func libfuzzerTraceCmp1(a, b uint8, _ uint) { add(1, false, uint64(a), uint64(b)) }

//go:linkname libfuzzerTraceCmp2 runtime.libfuzzerTraceCmp2
func libfuzzerTraceCmp2(a, b uint16, _ uint) { add(2, false, uint64(a), uint64(b)) }

//go:linkname libfuzzerTraceCmp4 runtime.libfuzzerTraceCmp4
func libfuzzerTraceCmp4(a, b uint32, _ uint) { add(4, false, uint64(a), uint64(b)) }

//go:linkname libfuzzerTraceCmp8 runtime.libfuzzerTraceCmp8
func libfuzzerTraceCmp8(a, b uint64, _ uint) { add(8, false, a, b) }

//go:linkname libfuzzerTraceConstCmp1 runtime.libfuzzerTraceConstCmp1
func libfuzzerTraceConstCmp1(a, b uint8, _ uint) { add(1, true, uint64(a), uint64(b)) }

//go:linkname libfuzzerTraceConstCmp2 runtime.libfuzzerTraceConstCmp2
func libfuzzerTraceConstCmp2(a, b uint16, _ uint) { add(2, true, uint64(a), uint64(b)) }

//go:linkname libfuzzerTraceConstCmp4 runtime.libfuzzerTraceConstCmp4
func libfuzzerTraceConstCmp4(a, b uint32, _ uint) { add(4, true, uint64(a), uint64(b)) }

//go:linkname libfuzzerTraceConstCmp8 runtime.libfuzzerTraceConstCmp8
func libfuzzerTraceConstCmp8(a, b uint64, _ uint) { add(8, true, a, b) }

//go:linkname libfuzzerHookStrCmp runtime.libfuzzerHookStrCmp
func libfuzzerHookStrCmp(a, b string, _ uint) { addS(a, b) }

//go:linkname libfuzzerHookEqualFold runtime.libfuzzerHookEqualFold
func libfuzzerHookEqualFold(a, b string, _ uint) { addS(a, b) }
