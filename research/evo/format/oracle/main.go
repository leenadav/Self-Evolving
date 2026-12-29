// Accept/reject server. stdin: u8 name length, name, u32le data length, data. stdout: 1 byte per input ('1' accept, '0' reject).
package main

import (
	"bufio"
	"encoding/binary"
	"io"
	"os"
	"time"
)

type parser func([]byte) bool

var parsers = map[string]parser{}

func safe(p parser, b []byte) bool {
	ch := make(chan bool, 1)
	go func() {
		defer func() {
			if recover() != nil {
				ch <- false
			}
		}()
		ch <- p(b)
	}()
	select {
	case r := <-ch:
		return r
	case <-time.After(5 * time.Second):
		return false
	}
}

func main() {
	in := bufio.NewReaderSize(os.Stdin, 1<<20)
	out := bufio.NewWriterSize(os.Stdout, 1<<16)
	for {
		if in.Buffered() == 0 {
			out.Flush()
		}
		n, err := in.ReadByte()
		if err != nil {
			out.Flush()
			return
		}
		name := make([]byte, n)
		io.ReadFull(in, name)
		var l uint32
		binary.Read(in, binary.LittleEndian, &l)
		b := make([]byte, l)
		if _, err := io.ReadFull(in, b); err != nil {
			return
		}
		p, ok := parsers[string(name)]
		if !ok {
			panic("no parser " + string(name))
		}
		if safe(p, b) {
			out.WriteByte('1')
		} else {
			out.WriteByte('0')
		}
	}
}
