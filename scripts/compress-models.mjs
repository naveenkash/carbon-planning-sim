// SPDX-License-Identifier: AGPL-3.0-only
// Compresses the models Blender wrote to art/out into public/models, which the game loads.
//   pnpm models
// Meshes are stored with the meshopt codec, which the game decodes as it loads them. Normals and vertex
// colours are stored as small integers. Positions are too, on a 16-bit grid, but only in models small
// enough that a grid step is under a tenth of a millimetre: the building keeps exact positions, because
// its floor paint lies half a millimetre above the slab, and the land around it is already packed.
// The same input gives the same bytes, so `git status` shows a model only when it changed.
import { copyFileSync, mkdirSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS, EXTMeshoptCompression } from "@gltf-transform/extensions";
import { quantize, reorder } from "@gltf-transform/functions";
import { MeshoptDecoder, MeshoptEncoder } from "meshoptimizer";

const FROM = "art/out";
const TO = "public/models";
/** The widest a model may be, in metres, for its positions to go on the 16-bit grid. */
const GRID_LIMIT = 6.5;
/** Models whose positions are left alone whatever their size. */
const ALREADY_PACKED = new Set(["environment"]);

await MeshoptEncoder.ready;
await MeshoptDecoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ "meshopt.encoder": MeshoptEncoder, "meshopt.decoder": MeshoptDecoder });

/** The longest side of the widest mesh, in metres. */
function widest(doc) {
  let most = 0;
  for (const mesh of doc.getRoot().listMeshes()) {
    const min = [Infinity, Infinity, Infinity];
    const max = [-Infinity, -Infinity, -Infinity];
    for (const primitive of mesh.listPrimitives()) {
      const position = primitive.getAttribute("POSITION");
      if (!position) continue;
      const low = position.getMin([]);
      const high = position.getMax([]);
      for (let axis = 0; axis < 3; axis++) {
        min[axis] = Math.min(min[axis], low[axis]);
        max[axis] = Math.max(max[axis], high[axis]);
      }
    }
    most = Math.max(most, max[0] - min[0], max[1] - min[1], max[2] - min[2]);
  }
  return most;
}

let names;
try {
  names = readdirSync(FROM)
    .filter((file) => file.endsWith(".glb"))
    .sort();
} catch {
  names = [];
}
if (names.length === 0) {
  console.error(`No models in ${FROM}. Build them first: blender -b -P art/factory.py, then art/environment.py.`);
  process.exit(1);
}
mkdirSync(TO, { recursive: true });
let before = 0;
let after = 0;
for (const file of names) {
  const name = file.slice(0, -4);
  const doc = await io.read(join(FROM, file));
  doc.setLogger({ debug() {}, info() {}, warn: console.warn, error: console.error });
  const grid = !ALREADY_PACKED.has(name) && widest(doc) <= GRID_LIMIT;
  await doc.transform(
    reorder({ encoder: MeshoptEncoder }),
    quantize({
      pattern: grid ? /^(POSITION|NORMAL|COLOR)(_\d+)?$/ : /^(NORMAL|COLOR)(_\d+)?$/,
      quantizePosition: 16,
      quantizeNormal: 12,
      quantizeColor: 8
    })
  );
  doc
    .createExtension(EXTMeshoptCompression)
    .setRequired(true)
    .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  await io.write(join(TO, file), doc);
  const was = statSync(join(FROM, file)).size;
  const is = statSync(join(TO, file)).size;
  before += was;
  after += is;
  console.log(
    `${name.padEnd(22)} ${(was / 1e6).toFixed(2).padStart(6)} MB -> ${(is / 1e6).toFixed(2).padStart(6)} MB${grid ? "" : "  (exact positions)"}`
  );
}
copyFileSync(join(FROM, "layout.json"), join(TO, "layout.json"));
console.log(`${names.length} models, ${(before / 1e6).toFixed(1)} MB -> ${(after / 1e6).toFixed(1)} MB`);
