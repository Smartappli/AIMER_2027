package main

import (
	"bytes"
	"encoding/json"
	"reflect"
	"testing"

	"github.com/tuneinsight/lattigo/v6/schemes/bgv"
)

func TestProfileMatchesWire(t *testing.T) {
	p := params()
	var poly, ct, header, fixedValue bytes.Buffer
	writePoly(&poly, p.RingQ().NewPoly(), p)
	putCipher(&ct, bgv.NewCiphertext(p, 1, p.MaxLevel()), p)
	emit(&header, uint64(1))
	emit(&fixedValue, int64(-1))
	slots := uint64(p.MaxSlots())
	for _, sample := range []struct{ count, chunks uint64 }{
		{1, 1}, {slots - 1, 1}, {slots, 1}, {slots + 1, 2},
		{maxCoordinates, (maxCoordinates + slots - 1) / slots},
	} {
		profile := profileFor(p, sample.count)
		if profile.Packing != (packing{Coordinates: sample.count, MaxCoordinates: maxCoordinates, Chunks: sample.chunks}) {
			t.Fatalf("unexpected packing for %d coordinates: %+v", sample.count, profile.Packing)
		}
		want := wireBytes{
			FixedPoint:      uint64(header.Len()) + sample.count*uint64(fixedValue.Len()),
			Ciphertext:      uint64(header.Len()) + sample.chunks*uint64(ct.Len()),
			DecryptionShare: uint64(header.Len()) + sample.chunks*uint64(poly.Len()),
		}
		if profile.WireBytes != want {
			t.Fatalf("wire sizes for %d coordinates: got %+v, want %+v", sample.count, profile.WireBytes, want)
		}
	}
}

func TestProfileJSONAndArithmetic(t *testing.T) {
	p := params()
	var out bytes.Buffer
	writeProfile(&out, p, "1")
	var got circuitProfile
	if err := json.Unmarshal(out.Bytes(), &got); err != nil {
		t.Fatal(err)
	}
	if got.Scheme != "BGV" || got.Version != 1 || got.Parameters.RingDegree != 16384 ||
		got.Parameters.Slots != 16384 || got.Parameters.MaxLevel != 3 ||
		got.Parameters.PlaintextModulus != modulus || !reflect.DeepEqual(got.Parameters.QBitLengths, modulusBitLengths(p.Q())) ||
		!reflect.DeepEqual(got.Parameters.PBitLengths, modulusBitLengths(p.P())) {
		t.Fatalf("unexpected cryptographic profile: %+v", got)
	}
	const maxWeight = 3_000_000
	bounds := got.Arithmetic
	if bounds.MaxTotalWeight != maxWeight || bounds.MaxAbsNumerator != 100_663_296_000_000 ||
		bounds.CenteredPlaintextLimit != (modulus-1)/2 || bounds.MaxAbsNumerator > bounds.CenteredPlaintextLimit ||
		bounds.MaxRoundingError != 1.0/(2*quantization) {
		t.Fatalf("unexpected numerical limits: %+v", bounds)
	}
}

func TestProfileRejectsInvalidCountsAndBounds(t *testing.T) {
	p := params()
	for _, arg := range []string{"0", "-1", "1.5", "536870913"} {
		t.Run(arg, func(t *testing.T) {
			defer func() {
				if recover() == nil {
					t.Fatalf("accepted coordinate count %s", arg)
				}
			}()
			writeProfile(&bytes.Buffer{}, p, arg)
		})
	}
	limit := centeredLimit(p) / maxFixedValue
	if got := weightedNumeratorBound(p, limit); got > centeredLimit(p) {
		t.Fatal("bound exceeds the signed interval")
	}
	defer func() {
		if recover() == nil {
			t.Fatal("accepted a weight outside the centered plaintext range")
		}
	}()
	weightedNumeratorBound(p, limit+1)
}
