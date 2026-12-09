// Four-connected pixels whose brightness is within tolerance of the original seed.
self.onmessage = ({ data: { pixels, width, x, y, tolerance } }) => {
  const seed = y * width + x;
  const reference = pixels[seed];
  const selection = new Uint8Array(pixels.length);
  const queue = new Uint32Array(pixels.length);
  let tail = 0;
  function visit(i) {
    if (selection[i] || Math.abs(pixels[i] - reference) > tolerance) return;
    selection[i] = 1;
    queue[tail++] = i;
  }
  visit(seed);
  for (let head = 0; head < tail; head++) {
    const i = queue[head],
      col = i % width;
    if (col > 0) visit(i - 1);
    if (col + 1 < width) visit(i + 1);
    if (i >= width) visit(i - width);
    if (i + width < pixels.length) visit(i + width);
  }
  self.postMessage({ selection, count: tail }, [selection.buffer]);
};
