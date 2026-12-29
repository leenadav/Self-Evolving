//go:build !i1trace

package main

import "bufio"

// answer writes the accept/reject byte. The traced build (tag i1trace) also writes the comparison records.
func answer(p parser, b []byte, out *bufio.Writer) {
	if safe(p, b) {
		out.WriteByte('1')
	} else {
		out.WriteByte('0')
	}
}
