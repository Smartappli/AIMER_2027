package main

import (
	"bytes"
	"encoding/binary"
	"os"
	"path/filepath"
	"testing"
)

func TestThreeHospitalWeightedSum(t *testing.T) {
	dir := t.TempDir()
	path := func(name string) string { return filepath.Join(dir, name) }
	seed := path("round")
	write(seed, make([]byte, 32))
	sites := []string{"alpha", "beta", "gamma"}
	for _, site := range sites {
		operate("keyshare", []string{seed, path(site + ".sk"), path(site + ".pkshare")})
	}
	operate("collect-key", []string{seed, path("alpha.pkshare"), path("beta.pkshare"), path("gamma.pkshare"), path("joint")})
	size := params().MaxSlots() + 1
	for i, site := range sites {
		values := make([]int64, size)
		values[0], values[1], values[size-1] = int64(i+1)*quantization, -int64(i+1), 32*quantization
		var input bytes.Buffer
		emit(&input, uint64(size))
		emit(&input, values)
		write(path(site+".plain"), input.Bytes())
		operate("encrypt", []string{path("joint"), path(site + ".plain"), path(site + ".cipher")})
	}
	operate("sum", []string{"1,2,3", path("alpha.cipher"), path("beta.cipher"), path("gamma.cipher"), path("sum")})
	for _, site := range sites {
		operate("partial", []string{path(site + ".sk"), path("sum"), path(site + ".part")})
	}
	operate("open", []string{path("sum"), path("alpha.part"), path("beta.part"), path("gamma.part"), path("opened")})
	raw, err := os.ReadFile(path("opened"))
	if err != nil {
		t.Fatal(err)
	}
	var count uint64
	got := make([]int64, size)
	buf := bytes.NewReader(raw)
	for _, v := range []any{&count, got} {
		if err := binary.Read(buf, binary.LittleEndian, v); err != nil {
			t.Fatal(err)
		}
	}
	if count != uint64(size) || buf.Len() != 0 || got[0] != 14*quantization || got[1] != -14 || got[size-1] != 6*32*quantization {
		t.Fatal("wrong decrypted weighted sum")
	}
	for _, x := range got[2 : size-1] {
		if x != 0 {
			t.Fatal("unexpected nonzero coordinate")
		}
	}
}

func TestStudySignature(t *testing.T) {
	dir := t.TempDir()
	path := func(name string) string { return filepath.Join(dir, name) }
	write(path("approve"), []byte("study approval"))
	operate("identity", []string{path("private"), path("public")})
	operate("sign", []string{path("private"), path("approve"), path("signature")})
	operate("verify", []string{path("public"), path("approve"), path("signature")})
	write(path("altered"), []byte("different approval"))
	defer func() {
		if recover() == nil {
			t.Fatal("accepted altered approval")
		}
	}()
	operate("verify", []string{path("public"), path("altered"), path("signature")})
}

func TestCanonicalWireResidues(t *testing.T) {
	p := params()
	poly := p.RingQ().NewPoly()
	for i, q := range p.Q() {
		poly.Coeffs[i][0] = q
		poly.Coeffs[i][1] = q + 1
	}
	var wire bytes.Buffer
	writePoly(&wire, poly, p)
	decoded := p.RingQ().NewPoly()
	readPoly(&wire, decoded, p)
	for _, row := range decoded.Coeffs {
		if row[0] != 0 || row[1] != 1 {
			t.Fatal("non-canonical wire residue")
		}
	}
}
