package main

import (
	"encoding/json"
	"io"
	"math/bits"
	"strconv"

	"github.com/tuneinsight/lattigo/v6/schemes/bgv"
)

type circuitParameters struct {
	RingDegree       int    `json:"ring_degree"`
	Slots            int    `json:"slots"`
	PlaintextModulus uint64 `json:"plaintext_modulus"`
	MaxLevel         int    `json:"max_level"`
	QBitLengths      []int  `json:"q_bit_lengths"`
	PBitLengths      []int  `json:"p_bit_lengths"`
}

type packing struct {
	Coordinates    uint64 `json:"coordinates"`
	MaxCoordinates uint64 `json:"max_coordinates"`
	Chunks         uint64 `json:"chunks"`
}

type wireBytes struct {
	FixedPoint      uint64 `json:"fixed_point"`
	Ciphertext      uint64 `json:"ciphertext"`
	DecryptionShare uint64 `json:"decryption_share"`
}

type arithmeticBounds struct {
	Sites                  int     `json:"sites"`
	MaxAbsInput            int     `json:"max_abs_input"`
	Scale                  int     `json:"scale"`
	MaxWeightPerSite       int     `json:"max_weight_per_site"`
	MaxTotalWeight         uint64  `json:"max_total_weight"`
	MaxAbsNumerator        uint64  `json:"max_abs_numerator"`
	CenteredPlaintextLimit uint64  `json:"centered_plaintext_limit"`
	MaxRoundingError       float64 `json:"max_rounding_error"`
}

type circuitProfile struct {
	Version    int               `json:"version"`
	Scheme     string            `json:"scheme"`
	Parameters circuitParameters `json:"parameters"`
	Packing    packing           `json:"packing"`
	WireBytes  wireBytes         `json:"wire_bytes"`
	Arithmetic arithmeticBounds  `json:"arithmetic"`
}

func checkCount(count uint64) {
	require(count > 0 && count <= maxCoordinates, "invalid parameter count")
}

func centeredLimit(p bgv.Parameters) uint64 {
	return (p.PlaintextModulus() - 1) / 2
}

func weightedNumeratorBound(p bgv.Parameters, totalWeight uint64) uint64 {
	// Divide before multiplying so an out-of-range weight cannot wrap the check.
	require(totalWeight > 0 && totalWeight <= centeredLimit(p)/maxFixedValue,
		"weighted sum exceeds the centered plaintext range")
	return totalWeight * maxFixedValue
}

func modulusBitLengths(moduli []uint64) []int {
	lengths := make([]int, len(moduli))
	for i, prime := range moduli {
		lengths[i] = bits.Len64(prime)
	}
	return lengths
}

func profileFor(p bgv.Parameters, count uint64) circuitProfile {
	checkCount(count)
	chunks := 1 + (count-1)/uint64(p.MaxSlots())
	// The stream begins with a uint64 count. Each polynomial in writePoly
	// has N uint64 coefficients for each active Q prime. P is not serialized.
	const wordBytes = 8
	polyBytes := uint64(p.N()) * uint64(len(p.Q())) * wordBytes
	const maxTotalWeight = siteCount * maxSiteWeight
	return circuitProfile{
		Version: 1,
		Scheme:  "BGV",
		Parameters: circuitParameters{
			RingDegree:       p.N(),
			Slots:            p.MaxSlots(),
			PlaintextModulus: p.PlaintextModulus(),
			MaxLevel:         p.MaxLevel(),
			QBitLengths:      modulusBitLengths(p.Q()),
			PBitLengths:      modulusBitLengths(p.P()),
		},
		Packing: packing{Coordinates: count, MaxCoordinates: maxCoordinates, Chunks: chunks},
		WireBytes: wireBytes{
			FixedPoint:      wordBytes + count*wordBytes,
			Ciphertext:      wordBytes + chunks*2*polyBytes,
			DecryptionShare: wordBytes + chunks*polyBytes,
		},
		Arithmetic: arithmeticBounds{
			Sites:                  siteCount,
			MaxAbsInput:            maxAbsInput,
			Scale:                  quantization,
			MaxWeightPerSite:       maxSiteWeight,
			MaxTotalWeight:         maxTotalWeight,
			MaxAbsNumerator:        weightedNumeratorBound(p, maxTotalWeight),
			CenteredPlaintextLimit: centeredLimit(p),
			MaxRoundingError:       0.5 / quantization,
		},
	}
}

func writeProfile(w io.Writer, p bgv.Parameters, arg string) {
	count, err := strconv.ParseUint(arg, 10, 64)
	check(err)
	check(json.NewEncoder(w).Encode(profileFor(p, count)))
}
