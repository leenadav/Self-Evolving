package main

import (
	"archive/tar"
	"archive/zip"
	"bytes"
	"context"
	"io"
	"reflect"
	"time"

	"github.com/google/gopacket/pcapgo"
	"github.com/mewkiz/flac"
	"github.com/sbinet/npyio"
	"github.com/tetratelabs/wazero"
	"github.com/ulikunitz/xz"
	"github.com/xfmoulet/qoi"
	"gitlab.com/gomidi/midi/v2/smf"
	"golang.org/x/image/tiff"
	"golang.org/x/image/webp"
)

var wasmCtx = context.Background()
var wasmRT = wazero.NewRuntimeWithConfig(wasmCtx, wazero.NewRuntimeConfigInterpreter())

func init() {
	parsers["midi"] = func(b []byte) bool { _, err := smf.ReadFrom(bytes.NewReader(b)); return err == nil }
	parsers["qoi"] = func(b []byte) bool {
		if !small(qoi.DecodeConfig(bytes.NewReader(b))) {
			return false
		}
		_, err := qoi.Decode(bytes.NewReader(b))
		return err == nil
	}
	parsers["npy"] = func(b []byte) bool {
		r, err := npyio.NewReader(bytes.NewReader(b))
		if err != nil {
			return false
		}
		n := 1
		for _, d := range r.Header.Descr.Shape {
			if d < 0 || d > 1<<20 {
				return false
			}
			if n *= d; n > 1<<22 {
				return false
			}
		}
		t := npyio.TypeFrom(r.Header.Descr.Type)
		if t == nil {
			return false
		}
		return r.Read(reflect.New(reflect.SliceOf(t)).Interface()) == nil
	}
	parsers["flac"] = func(b []byte) bool {
		s, err := flac.Parse(bytes.NewReader(b))
		if err != nil {
			return false
		}
		for i := 0; i < 4096; i++ {
			if _, err := s.ParseNext(); err == io.EOF {
				return true
			} else if err != nil {
				return false
			}
		}
		return false
	}
	parsers["tzif"] = func(b []byte) bool { _, err := time.LoadLocationFromTZData("x", b); return err == nil }
	parsers["pcap"] = func(b []byte) bool {
		r, err := pcapgo.NewReader(bytes.NewReader(b))
		if err != nil {
			return false
		}
		for {
			if _, _, err := r.ReadPacketData(); err == io.EOF {
				return true
			} else if err != nil {
				return false
			}
		}
	}
	parsers["tar"] = func(b []byte) bool {
		r := tar.NewReader(bytes.NewReader(b))
		for n := 0; ; n++ {
			if _, err := r.Next(); err == io.EOF {
				return n > 0
			} else if err != nil || !drain(r) {
				return false
			}
		}
	}
	parsers["zip"] = func(b []byte) bool {
		r, err := zip.NewReader(bytes.NewReader(b), int64(len(b)))
		if err != nil || len(r.File) == 0 {
			return false
		}
		for _, f := range r.File {
			o, err := f.Open()
			if err != nil || !drain(o) {
				return false
			}
		}
		return true
	}
	parsers["wasm"] = func(b []byte) bool {
		m, err := wasmRT.CompileModule(wasmCtx, b)
		if err == nil {
			m.Close(wasmCtx)
		}
		return err == nil
	}
	parsers["xz"] = func(b []byte) bool {
		r, err := xz.NewReader(bytes.NewReader(b))
		return err == nil && drain(r)
	}
	parsers["webp"] = func(b []byte) bool {
		if !small(webp.DecodeConfig(bytes.NewReader(b))) {
			return false
		}
		_, err := webp.Decode(bytes.NewReader(b))
		return err == nil
	}
	parsers["tiff"] = func(b []byte) bool {
		if !small(tiff.DecodeConfig(bytes.NewReader(b))) {
			return false
		}
		_, err := tiff.Decode(bytes.NewReader(b))
		return err == nil
	}
}
