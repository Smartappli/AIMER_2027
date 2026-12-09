// AFM2 contains a ring mesh fitted to front, profile and rear silhouettes. Each
// vertex stores XYZ, three projected UV pairs and three XYZ mouth displacements.
const vertex = `
precision mediump float;
attribute vec3 point, openMouth, rounded, stretched;
attribute vec2 leftUV, backUV, rightUV;
uniform vec2 previousTile, nextTile;
uniform vec3 previousShape, nextShape;
uniform float blend, yaw;
varying vec2 neutralUV, firstUV, secondUV, uvLeft, uvBack, uvRight;
varying float front;
void main() {
    mat3 shapes = mat3(openMouth, rounded, stretched);
    vec3 a = shapes * previousShape;
    vec3 b = shapes * nextShape;
    vec3 p = point + mix(a,b,blend);
    float x = p.x - .5;
    gl_Position = vec4(2.0*(cos(yaw)*x+sin(yaw)*p.z), 1.0-2.0*p.y,
                       sin(yaw)*x-cos(yaw)*p.z, 1.0);
    neutralUV = point.xy*.5;
    firstUV = (point.xy+a.xy+previousTile)*.5;
    secondUV = (point.xy+b.xy+nextTile)*.5;
    uvLeft = leftUV*.5;
    uvBack = (backUV+vec2(1.,0.))*.5;
    uvRight = (rightUV+vec2(0.,1.))*.5;
    front = smoothstep(-.02,.08,point.z);
}`;
const fragment = `
precision mediump float;
uniform sampler2D portraits, profiles;
uniform vec2 mouth;
uniform float blend, yaw;
varying vec2 neutralUV, firstUV, secondUV, uvLeft, uvBack, uvRight;
varying float front;
void main() {
    float lips=(1.-smoothstep(.72,1.55,length((neutralUV*2.-mouth)/vec2(.16,.13))))*front;
    vec4 expression=mix(texture2D(portraits,firstUV),texture2D(portraits,secondUV),blend);
    vec4 face=mix(texture2D(portraits,neutralUV),expression,lips);
    vec4 side=yaw<0.?texture2D(profiles,uvLeft):texture2D(profiles,uvRight);
    float angle=abs(yaw);
    gl_FragColor=mix(mix(face,side,smoothstep(.35,1.23,angle)),texture2D(profiles,uvBack),smoothstep(1.95,2.85,angle));
}`;
function compile(gl, kind, source) {
  const s = gl.createShader(kind);
  gl.shaderSource(s, source);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s));
  return s;
}

export async function loadFace(canvas, base, person, signal) {
  const assets = await Promise.all(
    [".mesh", ".webp", "-views.webp"].map(async (suffix) => {
      const response = await fetch(base + person + suffix, { signal });
      if (!response.ok) throw Error("Presenter asset unavailable");
      return suffix === ".mesh" ? response.arrayBuffer() : createImageBitmap(await response.blob());
    }),
  );
  const [mesh, ...images] = assets;
  const closeImages = () => images.forEach((image) => image.close());
  if (signal.aborted) {
    closeImages();
    return;
  }
  const header = new DataView(mesh);
  const rows = header.getUint16(4, true),
    cols = header.getUint16(6, true);
  if (
    header.getUint32(0) !== 0x41464d32 ||
    rows * (cols + 1) >= 65536 ||
    mesh.byteLength !== 12 + rows * (cols + 1) * 36
  ) {
    closeImages();
    throw Error("Invalid bust mesh");
  }
  const gl = canvas.getContext("webgl", { alpha: true, antialias: true });
  if (!gl) {
    closeImages();
    throw Error("WebGL unavailable");
  }
  const program = gl.createProgram();
  for (const [type, source] of [
    [gl.VERTEX_SHADER, vertex],
    [gl.FRAGMENT_SHADER, fragment],
  ]) {
    const part = compile(gl, type, source);
    gl.attachShader(program, part);
    gl.deleteShader(part);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    const message = gl.getProgramInfoLog(program);
    closeImages();
    gl.deleteProgram(program);
    throw Error(message);
  }
  gl.useProgram(program);
  const uniform = Object.fromEntries(
    [
      "previousTile",
      "nextTile",
      "previousShape",
      "nextShape",
      "blend",
      "yaw",
      "mouth",
      "portraits",
      "profiles",
    ].map((name) => [name, gl.getUniformLocation(program, name)]),
  );
  gl.uniform2f(uniform.mouth, header.getUint16(8, true) / 8192, header.getUint16(10, true) / 8192);
  const buffers = [gl.createBuffer(), gl.createBuffer()];
  const coordinates = Float32Array.from(new Int16Array(mesh, 12), (v) => v / 8192);
  gl.bindBuffer(gl.ARRAY_BUFFER, buffers[0]);
  gl.bufferData(gl.ARRAY_BUFFER, coordinates, gl.STATIC_DRAW);
  let offset = 0;
  for (const [name, size] of [
    ["point", 3],
    ["leftUV", 2],
    ["backUV", 2],
    ["rightUV", 2],
    ["openMouth", 3],
    ["rounded", 3],
    ["stretched", 3],
  ]) {
    const attr = gl.getAttribLocation(program, name);
    gl.enableVertexAttribArray(attr);
    gl.vertexAttribPointer(attr, size, gl.FLOAT, false, 72, offset);
    offset += size * 4;
  }
  const indices = new Uint16Array((rows - 1) * cols * 6);
  let k = 0;
  for (let r = 0; r < rows - 1; r++)
    for (let c = 0; c < cols; c++) {
      const a = r * (cols + 1) + c,
        b = a + cols + 1;
      indices.set([a, b, a + 1, b, b + 1, a + 1], k);
      k += 6;
    }
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, buffers[1]);
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, indices, gl.STATIC_DRAW);
  const textures = images.map((image, i) => {
    const texture = gl.createTexture();
    gl.activeTexture(gl.TEXTURE0 + i);
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    return texture;
  });
  closeImages();
  gl.uniform1i(uniform.portraits, 0);
  gl.uniform1i(uniform.profiles, 1);
  gl.enable(gl.DEPTH_TEST);
  gl.viewport(0, 0, canvas.width, canvas.height);
  signal.addEventListener(
    "abort",
    () => {
      textures.forEach((t) => gl.deleteTexture(t));
      buffers.forEach((b) => gl.deleteBuffer(b));
      gl.deleteProgram(program);
    },
    { once: true },
  );
  const shapes = [
    [0, 0, 0],
    [1, 0, 0],
    [0, 1, 0],
    [0, 0, 1],
  ];
  function draw(previous = 0, next = 0, blend = 0, yaw = 0) {
    gl.uniform3fv(uniform.previousShape, shapes[previous]);
    gl.uniform3fv(uniform.nextShape, shapes[next]);
    gl.uniform2f(uniform.previousTile, previous % 2, Math.floor(previous / 2));
    gl.uniform2f(uniform.nextTile, next % 2, Math.floor(next / 2));
    gl.uniform1f(uniform.blend, blend);
    gl.uniform1f(uniform.yaw, yaw);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.drawElements(gl.TRIANGLES, indices.length, gl.UNSIGNED_SHORT, 0);
  }
  draw();
  return draw;
}
