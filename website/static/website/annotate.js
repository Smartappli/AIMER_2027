"use strict";
{
  const root = document.querySelector("#annotation");
  const element = (id) => document.getElementById("annotation-" + id);
  const editor = element("editor");
  const region = (id) => document.getElementById("region-" + id);
  const frame = root.querySelector("canvas");
  const overlay = document.createElement("canvas");
  const original = document.createElement("canvas");
  const layer = overlay.getContext("2d", { willReadFrequently: true });
  const display = frame.getContext("2d");
  const opacity = element("opacity");
  const percentage = new Intl.NumberFormat(document.documentElement.lang, { style: "percent" });
  const error = root.querySelector("[role=alert]");
  const undo = element("undo"),
    tool = element("tool");
  const boxNumber = element("box-number"),
    removeBox = element("remove-box");
  const cornerTools = element("corner-tools"),
    cornerStatus = element("corner-status"),
    cancelBox = element("cancel-box");
  const workerUrl = new URL("connected-region.js", document.currentScript.src);
  let filename = "",
    marks = [],
    boxes = [],
    initialMask,
    stroke,
    pen,
    cursor;
  let pending,
    regionImage,
    seed,
    segmenter,
    brightness,
    unsavedMask = false,
    unsavedBoxes = false;
  let generation = 0,
    labelsGeneration = 0,
    comparisonGeneration = 0,
    comparisonMask;
  const bounded = (value, min, max) => Math.min(max, Math.max(min, value));
  const exportedForeground = (alpha) => alpha >= 128;

  function drawStroke(entry, fromIndex = 0) {
    layer.save();
    layer.globalCompositeOperation = entry.kind === "erase" ? "destination-out" : "source-over";
    layer.fillStyle = layer.strokeStyle = "#00a69c";
    layer.lineWidth = entry.diameter;
    layer.lineJoin = layer.lineCap = "round";
    // Replay the same dab and individual segments used during the gesture.
    // A single joined path composites partially covered edge pixels differently.
    for (let i = fromIndex; i < entry.points.length; i++) {
      const p = entry.points[i];
      layer.beginPath();
      if (i === 0) {
        layer.arc(p.x + 0.5, p.y + 0.5, entry.diameter / 2, 0, 2 * Math.PI);
        layer.fill();
      } else {
        const previous = entry.points[i - 1];
        layer.moveTo(previous.x + 0.5, previous.y + 0.5);
        layer.lineTo(p.x + 0.5, p.y + 0.5);
        layer.stroke();
      }
    }
    layer.restore();
  }
  function drawnBox({ a, b }) {
    return [
      (a.x + b.x + 1) / (2 * frame.width),
      (a.y + b.y + 1) / (2 * frame.height),
      (Math.abs(b.x - a.x) + 1) / frame.width,
      (Math.abs(b.y - a.y) + 1) / frame.height,
    ].map((value) => value.toFixed(8));
  }
  function rectangle(row) {
    const [x, y, width, height] = row;
    display.strokeRect(
      (x - width / 2) * frame.width,
      (y - height / 2) * frame.height,
      width * frame.width,
      height * frame.height,
    );
  }
  function redraw() {
    display.clearRect(0, 0, frame.width, frame.height);
    display.drawImage(original, 0, 0);
    display.globalAlpha = opacity.valueAsNumber / 100;
    display.drawImage(overlay, 0, 0);
    if (regionImage) {
      display.globalAlpha = 0.52;
      display.drawImage(regionImage, 0, 0);
    }
    display.globalAlpha = 1;
    display.strokeStyle = "#ffca2c";
    display.lineWidth = Math.max(1, frame.width / 550);
    boxes.forEach(rectangle);
    if (stroke?.kind === "box") rectangle(drawnBox(stroke));
    if (!cornerTools.hidden) {
      const message = stroke ? cornerStatus.dataset.second : cornerStatus.dataset.first;
      if (cornerStatus.textContent !== message) cornerStatus.textContent = message;
      cancelBox.disabled = !stroke;
    }
    element("boxes").disabled = !cornerTools.hidden && !!stroke;
    boxNumber.max = String(boxes.length);
    boxNumber.disabled = !boxes.length;
    const selected = boxes[boxNumber.valueAsNumber - 1];
    removeBox.disabled = !selected;
    if (selected) {
      display.save();
      display.lineWidth *= 2;
      display.strokeStyle = "#151515";
      rectangle(selected);
      display.setLineDash([3 * display.lineWidth, 2 * display.lineWidth]);
      display.strokeStyle = "#fff";
      rectangle(selected);
      display.restore();
    }
    if (cursor && document.activeElement === frame) {
      display.strokeStyle = "#fff";
      display.lineWidth = 1;
      display.strokeRect(cursor.x - 3, cursor.y - 3, 7, 7);
    }
    element("count").value = String(boxes.length);
    undo.disabled = !marks.length;
    element("compare").disabled = !comparisonMask || (stroke && stroke.kind !== "box");
  }
  function isBoxEdit(mark) {
    return mark.kind === "box" || mark.kind === "boxes" || mark.kind === "remove-box";
  }
  function rebuild() {
    layer.clearRect(0, 0, frame.width, frame.height);
    if (initialMask) layer.drawImage(initialMask, 0, 0);
    for (const mark of marks) {
      if (isBoxEdit(mark)) continue;
      if (mark.kind === "region")
        layer.drawImage(coloredMask(mark.bits, [0, 166, 156, 255], true), 0, 0);
      else drawStroke(mark);
    }
    redraw();
  }
  function clearProposal() {
    segmenter?.terminate();
    segmenter = null;
    seed = regionImage = pending = null;
    element("export").disabled = false;
    region("accept").disabled = region("cancel").disabled = true;
    region("area").value = "";
  }
  function coloredMask(bits, color, packed = false) {
    const canvas = document.createElement("canvas");
    canvas.width = frame.width;
    canvas.height = frame.height;
    const context = canvas.getContext("2d"),
      image = context.createImageData(canvas.width, canvas.height);
    for (let i = 0; i < canvas.width * canvas.height; i++) {
      if (packed ? bits[i >> 3] & (1 << (i & 7)) : bits[i]) image.data.set(color, 4 * i);
    }
    context.putImageData(image, 0, 0);
    return canvas;
  }
  function propose(point) {
    clearProposal();
    seed = point;
    element("export").disabled = true;
    const worker = (segmenter = new Worker(workerUrl));
    worker.onmessage = ({ data }) => {
      if (worker !== segmenter) return;
      pending = data.selection;
      regionImage = coloredMask(pending, [255, 210, 0, 255]);
      region("area").value = data.count.toLocaleString(document.documentElement.lang) + " px";
      region("accept").disabled = false;
      worker.terminate();
      segmenter = null;
      redraw();
    };
    worker.onerror = () => {
      if (worker === segmenter) {
        clearProposal();
        redraw();
        error.textContent = root.dataset.regionError;
      }
    };
    region("cancel").disabled = false;
    worker.postMessage({
      pixels: brightness,
      width: frame.width,
      ...point,
      tolerance: bounded(Number(region("tolerance").value), 0, 255),
    });
    redraw();
  }
  function setImageLoading(loading) {
    editor.inert = loading;
    editor.disabled = loading || frame.hidden;
  }
  function releasePen() {
    if (pen !== undefined && frame.hasPointerCapture(pen)) frame.releasePointerCapture(pen);
    pen = undefined;
  }
  function reset(source, name, demo) {
    generation++;
    labelsGeneration++;
    clearComparison();
    releasePen();
    stroke = null;
    clearProposal();
    for (const canvas of [frame, original, overlay]) {
      canvas.width = source.width;
      canvas.height = source.height;
    }
    const ctx = original.getContext("2d", { willReadFrequently: true });
    ctx.drawImage(source, 0, 0);
    const rgba = ctx.getImageData(0, 0, frame.width, frame.height).data;
    brightness = new Uint8Array(frame.width * frame.height);
    for (let i = 0; i < brightness.length; i++)
      brightness[i] = Math.round(
        0.2126 * rgba[4 * i] + 0.7152 * rgba[4 * i + 1] + 0.0722 * rgba[4 * i + 2],
      );
    filename = name;
    initialMask = null;
    marks = [];
    boxes = [];
    boxNumber.value = "";
    unsavedMask = unsavedBoxes = false;
    opacity.value = opacity.defaultValue;
    updateOpacityLabel();
    cursor = { x: Math.floor(frame.width / 2), y: Math.floor(frame.height / 2) };
    frame.hidden = false;
    setImageLoading(false);
    element("image").hidden = !demo;
    element("size").textContent = frame.width + " × " + frame.height + " px";
    error.textContent = "";
    rebuild();
  }
  function replaceable() {
    return !(unsavedMask || unsavedBoxes || pending || stroke) || window.confirm(root.dataset.discard);
  }
  async function readPNG(file, mask = false) {
    if (file.size < 33 || file.size > 80 * 1024 * 1024) throw Error(root.dataset.bad);
    const view = new DataView(await file.arrayBuffer());
    if (
      view.getUint32(0) !== 0x89504e47 ||
      view.getUint32(4) !== 0x0d0a1a0a ||
      view.getUint32(12) !== 0x49484452
    )
      throw Error(root.dataset.bad);
    const w = view.getUint32(16),
      h = view.getUint32(20);
    if (!w || !h || w > 4096 || h > 4096) throw Error(root.dataset.bad);
    if (mask && view.getUint8(24) === 16) throw Error(root.dataset.maskDepth);
    for (let i = 8; i + 12 <= view.byteLength; ) {
      const length = view.getUint32(i);
      if (i + 12 + length > view.byteLength || view.getUint32(i + 4) === 0x6163544c)
        throw Error(root.dataset.bad);
      i += 12 + length;
    }
    return createImageBitmap(file, { imageOrientation: "none" });
  }
  function readMaskPixels(bmp) {
    if (bmp.width !== frame.width || bmp.height !== frame.height) throw Error(root.dataset.grid);
    const canvas = document.createElement("canvas");
    canvas.width = bmp.width;
    canvas.height = bmp.height;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(bmp, 0, 0);
    const rgba = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
    const bits = new Uint8Array(canvas.width * canvas.height);
    for (let i = 0; i < bits.length; i++) {
      const j = 4 * i;
      if (rgba[j] !== rgba[j + 1] || rgba[j] !== rgba[j + 2] || rgba[j + 3] !== 255)
        throw Error(root.dataset.maskPixels);
      bits[i] = Number(rgba[j] > 0);
    }
    return bits;
  }
  function fileError(e) {
    return [root.dataset.grid, root.dataset.maskPixels, root.dataset.maskDepth].includes(e.message)
      ? e.message
      : root.dataset.bad;
  }
  function clearComparison() {
    comparisonGeneration++;
    comparisonMask = null;
    element("comparison-name").textContent = "";
    element("comparison-results").hidden = element("comparison-stale").hidden = true;
    element("compare").disabled = true;
  }
  function maskChanged() {
    if (comparisonMask) {
      element("comparison-results").hidden = true;
      element("comparison-stale").hidden = false;
    }
  }
  function agreementMessage(active, other, both) {
    const labels = element("agreement").dataset;
    if (!active && !other) return labels.empty;
    if (!active) return labels.otherOnly;
    if (!other) return labels.activeOnly;
    if (!both) return labels.disjoint;
    return active === both && other === both ? labels.identical : labels.partial;
  }
  function compareMasks() {
    if (!comparisonMask || (stroke && stroke.kind !== "box")) return;
    const rgba = layer.getImageData(0, 0, frame.width, frame.height).data;
    let active = 0, other = 0, both = 0;
    for (let i = 0; i < comparisonMask.length; i++) {
      const marked = exportedForeground(rgba[4 * i + 3]);
      if (marked) active++;
      if (comparisonMask[i]) {
        other++;
        if (marked) both++;
      }
    }
    const locale = document.documentElement.lang;
    const counts = { active, other, both, activeOnly: active - both, otherOnly: other - both };
    for (const [field, value] of Object.entries(counts)) {
      element("comparison-" + field).textContent = value.toLocaleString(locale);
    }
    let score = root.dataset.emptyDice;
    if (active + other) {
      const dice = 2 * both / (active + other);
      const format = new Intl.NumberFormat(locale, { maximumFractionDigits: 3 });
      score = format.format(dice);
      if (dice < 1 && score === format.format(1)) score = ">" + format.format(0.999);
      if (dice > 0 && score === format.format(0)) score = "<" + format.format(0.001);
    }
    element("agreement").textContent = agreementMessage(active, other, both);
    element("dice").textContent = score;
    element("comparison-results").hidden = false;
    element("comparison-stale").hidden = true;
  }
  element("compare").onclick = compareMasks;
  element("comparison").onchange = async ({ target }) => {
    const file = target.files[0];
    target.value = "";
    if (!file || editor.disabled) return;
    const ticket = ++comparisonGeneration;
    let bmp;
    try {
      bmp = await readPNG(file, true);
      if (ticket !== comparisonGeneration) return;
      comparisonMask = readMaskPixels(bmp);
      element("comparison-name").textContent = file.name;
      error.textContent = "";
      maskChanged();
      redraw();
      compareMasks();
    } catch (e) {
      if (ticket === comparisonGeneration) error.textContent = fileError(e);
    } finally {
      bmp?.close();
    }
  };
  async function openFile(input, mask) {
    const file = input.files[0];
    input.value = "";
    if (!file || (mask ? editor.disabled : !replaceable())) return;
    const ticket = ++generation;
    if (!mask) {
      labelsGeneration++;
      comparisonGeneration++;
      if (pen !== undefined) {
        finish();
        releasePen();
      }
      setImageLoading(true);
    }
    let bmp;
    try {
      bmp = await readPNG(file, mask);
      if (ticket !== generation) return;
      if (!mask) {
        reset(bmp, file.name.replace(/\.png$/i, ""), false);
        return;
      }
      const bits = readMaskPixels(bmp);
      if (unsavedMask && !window.confirm(root.dataset.discard)) return;
      clearProposal();
      initialMask = coloredMask(bits, [0, 166, 156, 255]);
      maskChanged();
      marks = marks.filter(isBoxEdit);
      unsavedMask = false;
      error.textContent = "";
      rebuild();
    } catch (e) {
      if (ticket === generation) error.textContent = fileError(e);
    } finally {
      if (!mask && ticket === generation) setImageLoading(false);
      bmp?.close();
    }
  }
  function parseBoxes(text) {
    const rows = [];
    // The local exporter rounds to eight decimal places, including at the image edges.
    const edgeTolerance = 1e-8;
    const decimal = /^\+?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i;
    for (const [i, line] of text.split(/\r\n|[\r\n]/).entries()) {
      if (!line.trim()) continue;
      const [classId, ...row] = line.trim().split(/\s+/);
      const [x, y, w, h] = row.map(Number);
      if (
        classId !== "0" ||
        row.length !== 4 ||
        row.some((value) => !decimal.test(value) || Number(value) > 1) ||
        w <= 0 ||
        h <= 0 ||
        x - w / 2 < -edgeTolerance ||
        x + w / 2 > 1 + edgeTolerance ||
        y - h / 2 < -edgeTolerance ||
        y + h / 2 > 1 + edgeTolerance
      ) {
        throw Error(root.dataset.badBox + " " + (i + 1));
      }
      rows.push(row);
    }
    return rows;
  }
  element("labels").onchange = async ({ target }) => {
    const file = target.files[0];
    target.value = "";
    if (!file || editor.disabled) return;
    const ticket = ++labelsGeneration;
    try {
      if (file.size > 8 * 1024 * 1024) throw Error(root.dataset.largeLabels);
      const text = await file.text();
      if (ticket !== labelsGeneration) return;
      const rows = parseBoxes(text);
      if (unsavedBoxes && !window.confirm(root.dataset.replaceBoxes)) return;
      if (stroke?.kind === "box") stroke = null;
      marks.push({ kind: "boxes", previous: boxes });
      boxes = rows;
      boxNumber.value = "";
      unsavedBoxes = false;
      error.textContent = "";
      redraw();
    } catch (e) {
      if (ticket === labelsGeneration)
        error.textContent = e instanceof Error ? e.message : root.dataset.badBox;
    }
  };
  element("source").onchange = (e) => openFile(e.target, false);
  element("mask").onchange = (e) => openFile(e.target, true);
  element("sample").onclick = () => {
    if (!replaceable()) return;
    const canvas = document.createElement("canvas");
    canvas.width = 192;
    canvas.height = 128;
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#32383c";
    ctx.fillRect(0, 0, 192, 128);
    for (const [x, y, r] of [
      [48, 42, 18],
      [119, 46, 22],
      [85, 89, 16],
    ]) {
      ctx.fillStyle = "#b6a7ce";
      ctx.beginPath();
      ctx.arc(x, y, r, 0, 2 * Math.PI);
      ctx.fill();
      ctx.fillStyle = "#70667f";
      ctx.beginPath();
      ctx.arc(x, y, r / 3, 0, 2 * Math.PI);
      ctx.fill();
    }
    reset(canvas, "sample", true);
  };
  function point(e) {
    const b = frame.getBoundingClientRect();
    return {
      x: bounded(Math.floor(((e.clientX - b.left) * frame.width) / b.width), 0, frame.width - 1),
      y: bounded(Math.floor(((e.clientY - b.top) * frame.height) / b.height), 0, frame.height - 1),
    };
  }
  function begin(p) {
    cursor = p;
    if (tool.value === "region") {
      propose(p);
      return;
    }
    stroke =
      tool.value === "box" || tool.value === "box-corners"
        ? { kind: "box", a: p, b: p }
        : {
            kind: tool.value,
            diameter: bounded(Number(element("width").value) || 1, 1, 200),
            points: [p],
          };
    if (stroke.kind !== "box") {
      maskChanged();
      drawStroke(stroke);
    }
    redraw();
  }
  function extend(p) {
    if (!stroke) return;
    cursor = p;
    if (stroke.kind === "box") stroke.b = p;
    else {
      stroke.points.push(p);
      drawStroke(stroke, stroke.points.length - 1);
    }
    redraw();
  }
  function finish() {
    if (!stroke) return;
    if (stroke.kind === "box") {
      const row = drawnBox(stroke);
      marks.push({ kind: "box" });
      boxes.push(row);
      unsavedBoxes = true;
    } else {
      marks.push(stroke);
      unsavedMask = true;
    }
    stroke = null;
    redraw();
  }
  frame.onpointerdown = (e) => {
    if (pen !== undefined || e.button !== 0 || tool.value === "box-corners") return;
    frame.focus();
    pen = e.pointerId;
    frame.setPointerCapture(pen);
    begin(point(e));
  };
  frame.onpointermove = (e) => {
    if (e.pointerId === pen) extend(point(e));
  };
  frame.onpointerup = (e) => {
    if (e.pointerId === pen) {
      extend(point(e));
      finish();
      pen = undefined;
    }
  };
  frame.onpointercancel = (e) => {
    if (tool.value === "box-corners" && e.isPrimary) {
      stroke = null;
      redraw();
      return;
    }
    if (e.pointerId !== pen) return;
    stroke = null;
    pen = undefined;
    rebuild();
  };
  frame.onclick = (e) => {
    if (tool.value !== "box-corners" || e.button !== 0) return;
    frame.focus();
    const corner = point(e);
    if (stroke) {
      extend(corner);
      finish();
    } else begin(corner);
  };
  cancelBox.onclick = () => {
    stroke = null;
    redraw();
    frame.focus();
  };
  frame.onkeydown = (e) => {
    if (e.key === "Escape" && stroke?.kind === "box") {
      e.preventDefault();
      releasePen();
      stroke = null;
      redraw();
      return;
    }
    if (e.key === " ") {
      e.preventDefault();
      if (pen !== undefined || (e.repeat && (tool.value === "box" || tool.value === "box-corners"))) return;
      if (stroke) {
        finish();
        return;
      }
      begin(cursor);
      if (stroke && stroke.kind !== "box") finish();
    }
    const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[
      e.key
    ];
    if (d) {
      e.preventDefault();
      cursor = {
        x: bounded(cursor.x + d[0], 0, frame.width - 1),
        y: bounded(cursor.y + d[1], 0, frame.height - 1),
      };
      extend(cursor);
      redraw();
    }
  };
  tool.onchange = () => {
    releasePen();
    clearProposal();
    stroke = null;
    cornerTools.hidden = tool.value !== "box-corners";
    frame.setAttribute(
      "aria-describedby",
      cornerTools.hidden ? "annotation-gesture-help" : "annotation-gesture-help annotation-corner-status",
    );
    region("tools").hidden = tool.value !== "region";
    element("width").disabled = !["brush", "erase"].includes(tool.value);
    rebuild();
  };
  function updateOpacityLabel() {
    const text = percentage.format(opacity.valueAsNumber / 100);
    element("opacity-value").textContent = text;
    opacity.setAttribute("aria-valuetext", text);
  }
  opacity.oninput = () => {
    updateOpacityLabel();
    redraw();
  };
  updateOpacityLabel();
  boxNumber.oninput = redraw;
  removeBox.onclick = () => {
    const index = boxNumber.valueAsNumber - 1;
    if (!boxes[index]) return;
    const [row] = boxes.splice(index, 1);
    marks.push({ kind: "remove-box", index, row });
    boxNumber.value = "";
    unsavedBoxes = true;
    redraw();
    (boxes.length ? boxNumber : undo).focus();
  };
  undo.onclick = () => {
    const last = marks.pop();
    if (!last) return;
    if (isBoxEdit(last)) {
      boxNumber.value = "";
      if (last.kind === "box") boxes.pop();
      else if (last.kind === "boxes") boxes = last.previous;
      else {
        boxes.splice(last.index, 0, last.row);
        boxNumber.value = String(last.index + 1);
      }
      unsavedBoxes = true;
      redraw();
    } else {
      unsavedMask = true;
      maskChanged();
      rebuild();
    }
  };
  region("cancel").onclick = () => {
    clearProposal();
    redraw();
  };
  region("tolerance").oninput = () => {
    if (seed) propose(seed);
  };
  region("accept").onclick = () => {
    if (!pending) return;
    const bits = new Uint8Array(Math.ceil(pending.length / 8));
    for (let i = 0; i < pending.length; i++) if (pending[i]) bits[i >> 3] |= 1 << (i & 7);
    marks.push({ kind: "region", bits });
    maskChanged();
    layer.drawImage(coloredMask(pending, [0, 166, 156, 255]), 0, 0);
    unsavedMask = true;
    clearProposal();
    redraw();
  };
  function download(blob, name) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 30000);
  }
  element("export").onclick = () => {
    const mask = document.createElement("canvas");
    mask.width = frame.width;
    mask.height = frame.height;
    const data = layer.getImageData(0, 0, frame.width, frame.height);
    for (let i = 0; i < data.data.length; i += 4) {
      const v = exportedForeground(data.data[i + 3]) ? 255 : 0;
      data.data.set([v, v, v, 255], i);
    }
    mask.getContext("2d").putImageData(data, 0, 0);
    const name = filename + ".png";
    mask.toBlob((b) => {
      if (b) download(b, name);
    });
    unsavedMask = false;
  };
  element("image").onclick = () =>
    original.toBlob((b) => {
      if (b) download(b, "sample.png");
    });
  element("boxes").onclick = () => {
    const rows = boxes.map((row) => "0 " + row.join(" ") + "\n");
    download(new Blob(rows, { type: "text/plain" }), filename + ".txt");
    unsavedBoxes = false;
  };
  window.addEventListener("beforeunload", (e) => {
    if (unsavedMask || unsavedBoxes || seed) {
      e.preventDefault();
      e.returnValue = "";
    }
  });
}
