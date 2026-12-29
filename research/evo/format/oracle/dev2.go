package main

import (
	"bytes"
	"image/jpeg"

	"github.com/pierrec/lz4/v4"
	"howett.net/plist"
)

func init() {
	parsers["jpeg"] = func(b []byte) bool {
		if !small(jpeg.DecodeConfig(bytes.NewReader(b))) {
			return false
		}
		_, err := jpeg.Decode(bytes.NewReader(b))
		return err == nil
	}
	parsers["lz4"] = func(b []byte) bool { return drain(lz4.NewReader(bytes.NewReader(b))) }
	parsers["bplist"] = func(b []byte) bool {
		var v interface{}
		f, err := plist.Unmarshal(b, &v)
		return err == nil && f == plist.BinaryFormat
	}
}
