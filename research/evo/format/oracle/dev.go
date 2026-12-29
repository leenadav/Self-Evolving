package main

import (
	"bytes"
	"compress/gzip"
	"image"
	"image/gif"
	"image/png"
	"io"

	"github.com/go-audio/wav"
	"golang.org/x/image/bmp"
)

const maxOut = 1 << 24

// drain accepts a stream that decodes to its end within maxOut bytes.
func drain(r io.Reader) bool {
	n, err := io.Copy(io.Discard, io.LimitReader(r, maxOut+1))
	return err == nil && n <= maxOut
}

func small(c image.Config, err error) bool {
	return err == nil && c.Width >= 0 && c.Height >= 0 && c.Width <= 1<<13 && c.Height <= 1<<13 && c.Width*c.Height <= 1<<22
}

func init() {
	parsers["png"] = func(b []byte) bool {
		if !small(png.DecodeConfig(bytes.NewReader(b))) {
			return false
		}
		_, err := png.Decode(bytes.NewReader(b))
		return err == nil
	}
	parsers["gif"] = func(b []byte) bool {
		if !small(gif.DecodeConfig(bytes.NewReader(b))) {
			return false
		}
		_, err := gif.DecodeAll(bytes.NewReader(b))
		return err == nil
	}
	parsers["bmp"] = func(b []byte) bool {
		if !small(bmp.DecodeConfig(bytes.NewReader(b))) {
			return false
		}
		_, err := bmp.Decode(bytes.NewReader(b))
		return err == nil
	}
	parsers["gzip"] = func(b []byte) bool {
		r, err := gzip.NewReader(bytes.NewReader(b))
		return err == nil && drain(r)
	}
	parsers["wav"] = func(b []byte) bool {
		d := wav.NewDecoder(bytes.NewReader(b))
		if !d.IsValidFile() {
			return false
		}
		_, err := d.FullPCMBuffer()
		return err == nil
	}
}
