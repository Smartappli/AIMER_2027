// AFM1 stores triangle indices and four registered XYZ poses in little-endian order.
// The texture atlas has the same pose order: rest, open, rounded, stretched.
const vertexSource = `
attribute vec3 neutral, previous, target;
uniform vec2 previousTile, targetTile, mouth;
uniform float blend, yaw;
varying vec2 neutralUV, previousUV, targetUV;
varying float influence;
void main() {
    influence = 1.0 - smoothstep(.7, 1.7, length((neutral.xy - mouth) / vec2(.15, .12)));
    vec3 pose = mix(neutral, mix(previous, target, blend), influence);
    vec3 p = vec3(pose.x - .5, .5 - pose.y, pose.z);
    float x = cos(yaw) * p.x + sin(yaw) * p.z;
    float z = cos(yaw) * p.z - sin(yaw) * p.x;
    gl_Position = vec4(2.0 * x, 2.0 * p.y, -z, 1.0);
    neutralUV = neutral.xy * .5;
    previousUV = (previous.xy + previousTile) * .5;
    targetUV = (target.xy + targetTile) * .5;
}`;
const fragmentSource = `
precision mediump float;
uniform sampler2D atlas;
uniform float blend;
varying vec2 neutralUV, previousUV, targetUV;
varying float influence;
void main() {
    vec4 lips = mix(texture2D(atlas, previousUV), texture2D(atlas, targetUV), blend);
    gl_FragColor = mix(texture2D(atlas, neutralUV), lips, influence);
}`;

function shader(gl, type, source) {
    const result = gl.createShader(type);
    gl.shaderSource(result, source);
    gl.compileShader(result);
    if (!gl.getShaderParameter(result, gl.COMPILE_STATUS)) throw Error("Presenter shader");
    return result;
}

export async function loadFace(canvas, base, person, signal) {
    const [mesh, portrait] = await Promise.all([".mesh", ".webp"].map(async extension => {
        const reply = await fetch(base + person + extension, {signal});
        if (!reply.ok) throw Error("Presenter asset unavailable");
        return extension === ".mesh" ? reply.arrayBuffer() : reply.blob();
    }));
    const image = await createImageBitmap(portrait);
    if (signal.aborted) { image.close(); return; }
    const view = new DataView(mesh);
    const count = view.getUint16(4, true), triangles = view.getUint16(6, true);
    const firstPose = 8 + triangles * 6;
    if (view.getUint32(0) !== 0x41464d31 || count < 468 ||
        mesh.byteLength !== firstPose + 4 * count * 6) {
        image.close();
        throw Error("Invalid presenter mesh");
    }
    const gl = canvas.getContext("webgl", {alpha: false, antialias: true});
    if (!gl) { image.close(); throw Error("WebGL unavailable"); }
    const program = gl.createProgram();
    const shaders = [shader(gl, gl.VERTEX_SHADER, vertexSource), shader(gl, gl.FRAGMENT_SHADER, fragmentSource)];
    for (const part of shaders) gl.attachShader(program, part);
    gl.linkProgram(program);
    for (const part of shaders) gl.deleteShader(part);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
        image.close(); gl.deleteProgram(program); throw Error("Presenter program");
    }
    gl.useProgram(program);
    const faces = gl.createBuffer(), vertices = gl.createBuffer(), texture = gl.createTexture();
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, faces);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(mesh, 8, triangles * 3), gl.STATIC_DRAW);
    const poses = Float32Array.from(new Int16Array(mesh, firstPose), v => v / 8192);
    gl.bindBuffer(gl.ARRAY_BUFFER, vertices);
    gl.bufferData(gl.ARRAY_BUFFER, poses, gl.STATIC_DRAW);
    const position = ["neutral", "previous", "target"].map(name => gl.getAttribLocation(program, name));
    for (const attr of position) gl.enableVertexAttribArray(attr);
    const uniform = Object.fromEntries(["previousTile", "targetTile", "blend", "yaw", "mouth"].map(
        name => [name, gl.getUniformLocation(program, name)]));
    gl.uniform2f(uniform.mouth, poses[13 * 3], (poses[13 * 3 + 1] + poses[14 * 3 + 1]) / 2);
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
    image.close();
    for (const edge of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, edge, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.enable(gl.DEPTH_TEST);
    gl.viewport(0, 0, canvas.width, canvas.height);
    signal.addEventListener("abort", () => {
        gl.deleteTexture(texture); gl.deleteBuffer(faces); gl.deleteBuffer(vertices); gl.deleteProgram(program);
    }, {once: true});
    function draw(previous = 0, target = 0, blend = 0, yaw = 0) {
        [0, previous, target].forEach((pose, i) => gl.vertexAttribPointer(position[i], 3, gl.FLOAT, false, 0, pose * count * 12));
        gl.uniform2f(uniform.previousTile, previous % 2, Math.floor(previous / 2));
        gl.uniform2f(uniform.targetTile, target % 2, Math.floor(target / 2));
        gl.uniform1f(uniform.blend, blend);
        gl.uniform1f(uniform.yaw, yaw);
        gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
        gl.drawElements(gl.TRIANGLES, triangles * 3, gl.UNSIGNED_SHORT, 0);
    }
    draw();
    return draw;
}
