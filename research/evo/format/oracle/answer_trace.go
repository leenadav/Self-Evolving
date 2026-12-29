//go:build i1trace

package main

import (
	"bufio"
	"encoding/binary"

	"oracle/i1trace"
)

// answer, traced build: the parser runs once untraced (one-time set-up such as tables is not recorded), then once
// traced. Output per input: the answer byte, u32 record count, u32 dropped count, then per record: u32 site, u8 width,
// u8 const, and either two u64 operands (width > 0) or two u32-length-prefixed strings (width 0).
func answer(p parser, b []byte, out *bufio.Writer) {
	safe(p, b)
	i1trace.Start()
	ok := safe(p, b)
	recs := i1trace.Stop()
	if ok {
		out.WriteByte('1')
	} else {
		out.WriteByte('0')
	}
	var h [26]byte
	binary.LittleEndian.PutUint32(h[0:], uint32(len(recs)))
	binary.LittleEndian.PutUint32(h[4:], uint32(i1trace.Dropped))
	out.Write(h[:8])
	for _, r := range recs {
		binary.LittleEndian.PutUint32(h[0:], r.Site)
		h[4] = r.W
		h[5] = 0
		if r.Const {
			h[5] = 1
		}
		if r.W > 0 {
			binary.LittleEndian.PutUint64(h[6:], r.A)
			binary.LittleEndian.PutUint64(h[14:], r.B)
			out.Write(h[:22])
			continue
		}
		out.Write(h[:6])
		for _, s := range []string{r.SA, r.SB} {
			binary.LittleEndian.PutUint32(h[0:], uint32(len(s)))
			out.Write(h[:4])
			out.WriteString(s)
		}
	}
}
