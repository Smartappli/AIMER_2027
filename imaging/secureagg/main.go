// Command aimer-fhe supplies the offline cryptographic operations for a three-site round.
// The Python protocol authenticates the roster, commitments, approvals and model layout.
package main

import (
	"bufio"
	"crypto/mldsa"
	"crypto/rand"
	"encoding"
	"encoding/binary"
	"errors"
	"fmt"
	"io"
	"os"
	"strconv"
	"strings"

	"github.com/tuneinsight/lattigo/v6/core/rlwe"
	"github.com/tuneinsight/lattigo/v6/multiparty"
	"github.com/tuneinsight/lattigo/v6/ring"
	"github.com/tuneinsight/lattigo/v6/schemes/bgv"
	"github.com/tuneinsight/lattigo/v6/utils/sampling"
)

const modulus = 1125899904679937
const maxCoordinates = 1 << 29
const quantization = 1 << 20
const siteCount = 3
const maxAbsInput = 32
const maxSiteWeight = 1_000_000
const maxFixedValue = maxAbsInput * quantization

// Exit code 2 lets the release worker distinguish a rejected signature from an I/O failure.
var errInvalidSignature = errors.New("invalid hospital signature")

func check(err error) {
	if err != nil {
		panic(err)
	}
}
func require(ok bool, message string) {
	if !ok {
		panic(errors.New(message))
	}
}
func small(path string, limit int64) []byte {
	f, err := os.Open(path)
	check(err)
	defer f.Close()
	b, err := io.ReadAll(io.LimitReader(f, limit+1))
	check(err)
	require(int64(len(b)) <= limit, "oversized protocol input")
	return b
}
func create(path string) *os.File {
	f, err := os.OpenFile(path, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	check(err)
	return f
}
func write(path string, data []byte) {
	f := create(path)
	defer f.Close()
	_, err := f.Write(data)
	check(err)
	check(f.Sync())
}
func save(path string, v encoding.BinaryMarshaler) {
	b, err := v.MarshalBinary()
	check(err)
	write(path, b)
}
func load(path string, v encoding.BinaryUnmarshaler) { check(v.UnmarshalBinary(small(path, 8<<20))) }
func fixed(r io.Reader, dst any)                     { check(binary.Read(r, binary.LittleEndian, dst)) }
func emit(w io.Writer, src any)                      { check(binary.Write(w, binary.LittleEndian, src)) }
func finish(r io.Reader) {
	var b [1]byte
	n, err := r.Read(b[:])
	require(n == 0 && err == io.EOF, "trailing protocol data")
}
func params() bgv.Parameters {
	p, err := bgv.NewParametersFromLiteral(bgv.ParametersLiteral{LogN: 14, LogQ: []int{55, 55, 55, 55}, LogP: []int{55}, PlaintextModulus: modulus})
	check(err)
	return p
}
func crs(path string) sampling.PRNG {
	b := small(path, 32)
	require(len(b) == 32, "expected a 256-bit round seed")
	r, err := sampling.NewKeyedPRNG(b)
	check(err)
	return r
}
func identity(op string, a []string) {
	p := mldsa.MLDSA65()
	switch op {
	case "identity":
		require(len(a) == 2, "identity PRIVATE PUBLIC")
		sk, err := mldsa.GenerateKey(p)
		check(err)
		write(a[0], sk.Bytes())
		write(a[1], sk.PublicKey().Bytes())
	case "sign":
		require(len(a) == 3, "sign PRIVATE MESSAGE SIGNATURE")
		sk, err := mldsa.NewPrivateKey(p, small(a[0], 32))
		check(err)
		sig, err := sk.Sign(rand.Reader, small(a[1], 1<<20), &mldsa.Options{Context: "AIMER-secure-FedAvg-v1"})
		check(err)
		write(a[2], sig)
	case "verify":
		require(len(a) == 3, "verify PUBLIC MESSAGE SIGNATURE")
		pk, err := mldsa.NewPublicKey(p, small(a[0], int64(p.PublicKeySize())))
		check(err)
		message, signature := small(a[1], 1<<20), small(a[2], 1<<20)
		if mldsa.Verify(pk, message, signature, &mldsa.Options{Context: "AIMER-secure-FedAvg-v1"}) != nil {
			panic(errInvalidSignature)
		}
	}
}
func keys(p bgv.Parameters, op string, a []string) {
	gen := multiparty.NewPublicKeyGenProtocol(p)
	common := gen.SampleCRP(crs(a[0]))
	if op == "keyshare" {
		require(len(a) == 3, "keyshare SEED PRIVATE SHARE")
		sk := rlwe.NewKeyGenerator(p).GenSecretKeyNew()
		share := gen.AllocateShare()
		gen.GenShare(sk, common, &share)
		save(a[1], sk)
		save(a[2], &share)
		return
	}
	require(len(a) == 5, "collect-key SEED SHARE1 SHARE2 SHARE3 PUBLIC")
	all := gen.AllocateShare()
	for _, path := range a[1:4] {
		v := gen.AllocateShare()
		load(path, &v)
		gen.AggregateShares(all, v, &all)
	}
	pk := rlwe.NewPublicKey(p)
	gen.GenPublicKey(all, common, pk)
	save(a[4], pk)
}

// Coefficient-only wire format: the receiver supplies dimensions, level, scale and
// ciphertext degree. Protocol input cannot allocate variable-sized polynomial rings.
func readPoly(in io.Reader, poly ring.Poly, p bgv.Parameters) {
	for i, row := range poly.Coeffs {
		fixed(in, row)
		q := p.Q()[i]
		for _, coefficient := range row {
			require(coefficient < q, "invalid ciphertext coefficient")
		}
	}
}
func writePoly(out io.Writer, poly ring.Poly, p bgv.Parameters) {
	// Lattigo can leave lazy representatives, including q for zero. Canonicalize
	// our outputs so every honest peer hashes and accepts the same residue.
	p.RingQ().AtLevel(poly.Level()).Reduce(poly, poly)
	for _, row := range poly.Coeffs {
		emit(out, row)
	}
}
func ciphertext(p bgv.Parameters, r io.Reader) *rlwe.Ciphertext {
	ct := bgv.NewCiphertext(p, 1, p.MaxLevel())
	for _, poly := range ct.Value {
		readPoly(r, poly, p)
	}
	return ct
}
func putCipher(w io.Writer, ct *rlwe.Ciphertext, p bgv.Parameters) {
	for _, poly := range ct.Value {
		writePoly(w, poly, p)
	}
}

type stream struct {
	file   *os.File
	reader *bufio.Reader
	count  uint64
}

func openStream(path string) *stream {
	f, err := os.Open(path)
	check(err)
	s := &stream{file: f, reader: bufio.NewReaderSize(f, 1<<18)}
	fixed(s.reader, &s.count)
	checkCount(s.count)
	return s
}
func transform(paths []string, destination string, slots uint64, op func([]*stream, io.Writer, int)) {
	var inputs []*stream
	for _, path := range paths {
		s := openStream(path)
		defer s.file.Close()
		inputs = append(inputs, s)
		require(s.count == inputs[0].count, "inconsistent tensor layout")
	}
	out := create(destination)
	defer out.Close()
	buf := bufio.NewWriterSize(out, 1<<18)
	count := inputs[0].count
	emit(buf, count)
	for offset := uint64(0); offset < count; offset += slots {
		op(inputs, buf, int(min(slots, count-offset)))
	}
	for _, s := range inputs {
		finish(s.reader)
	}
	check(buf.Flush())
	check(out.Sync())
}
func operate(op string, a []string) {
	if op == "identity" || op == "sign" || op == "verify" {
		identity(op, a)
		return
	}
	p := params()
	if op == "profile" {
		require(len(a) == 1, "profile COUNT")
		writeProfile(os.Stdout, p, a[0])
		return
	}
	if op == "keyshare" || op == "collect-key" {
		keys(p, op, a)
		return
	}
	slots := uint64(p.MaxSlots())
	switch op {
	case "encrypt":
		require(len(a) == 3, "encrypt PUBLIC FIXEDPOINT CIPHERTEXT")
		pk := rlwe.NewPublicKey(p)
		load(a[0], pk)
		encoder := bgv.NewEncoder(p)
		enc := rlwe.NewEncryptor(p, pk)
		transform(a[1:2], a[2], slots, func(s []*stream, w io.Writer, n int) {
			v := make([]int64, n)
			fixed(s[0].reader, v)
			for _, x := range v {
				require(x >= -maxFixedValue && x <= maxFixedValue, "fixed-point value out of bounds")
			}
			pt := bgv.NewPlaintext(p, p.MaxLevel())
			check(encoder.Encode(v, pt))
			ct, err := enc.EncryptNew(pt)
			check(err)
			putCipher(w, ct, p)
		})
	case "sum":
		require(len(a) == 5, "sum WEIGHTS CIPHER1 CIPHER2 CIPHER3 OUTPUT")
		parts := strings.Split(a[0], ",")
		require(len(parts) == siteCount, "three weights required")
		weights := make([]int64, siteCount)
		var total int64
		for i, v := range parts {
			n, err := strconv.ParseInt(v, 10, 64)
			check(err)
			require(n >= 1 && n <= maxSiteWeight, "invalid sample weight")
			weights[i] = n
			total += n
		}
		for _, n := range weights {
			require(n <= total-n, "uncapped hospital weight")
		}
		weightedNumeratorBound(p, uint64(total))
		eval := bgv.NewEvaluator(p, nil)
		transform(a[1:4], a[4], slots, func(s []*stream, w io.Writer, n int) {
			var sum *rlwe.Ciphertext
			for i, stream := range s {
				ct := ciphertext(p, stream.reader)
				check(eval.Mul(ct, weights[i], ct))
				if i == 0 {
					sum = ct
				} else {
					check(eval.Add(sum, ct, sum))
				}
			}
			putCipher(w, sum, p)
		})
	case "partial", "open":
		// A fresh collective key is used for each round. Each site emits its key
		// switch share exactly once for the verified aggregate and caches it.
		sw, err := multiparty.NewKeySwitchProtocol(p, ring.DiscreteGaussian{Sigma: 1 << 40, Bound: 6 * (1 << 40)})
		check(err)
		zero := rlwe.NewSecretKey(p)
		if op == "partial" {
			require(len(a) == 3, "partial PRIVATE APPROVED_SUM SHARE")
			sk := rlwe.NewSecretKey(p)
			load(a[0], sk)
			transform(a[1:2], a[2], slots, func(s []*stream, w io.Writer, n int) {
				ct := ciphertext(p, s[0].reader)
				share := sw.AllocateShare(p.MaxLevel())
				sw.GenShare(sk, zero, ct, &share)
				writePoly(w, share.Value, p)
			})
			return
		}
		require(len(a) == 5, "open SUM SHARE1 SHARE2 SHARE3 FIXEDPOINT")
		dec := rlwe.NewDecryptor(p, zero)
		encoder := bgv.NewEncoder(p)
		transform(a[:4], a[4], slots, func(s []*stream, w io.Writer, n int) {
			ct := ciphertext(p, s[0].reader)
			all := sw.AllocateShare(p.MaxLevel())
			for _, stream := range s[1:] {
				share := sw.AllocateShare(p.MaxLevel())
				readPoly(stream.reader, share.Value, p)
				check(sw.AggregateShares(all, share, &all))
			}
			sw.KeySwitch(ct, all, ct)
			v := make([]int64, slots)
			check(encoder.Decode(dec.DecryptNew(ct), v))
			for _, x := range v[n:] {
				require(x == 0, "invalid trailing aggregate slots")
			}
			emit(w, v[:n])
		})
	default:
		panic(errors.New("unknown secure aggregation operation"))
	}
}
func main() {
	defer func() {
		if err := recover(); err != nil {
			fmt.Fprintln(os.Stderr, "secure aggregation:", err)
			if err == errInvalidSignature {
				os.Exit(2)
			}
			os.Exit(1)
		}
	}()
	require(len(os.Args) > 2, "supply an operation and local file arguments")
	operate(os.Args[1], os.Args[2:])
}
