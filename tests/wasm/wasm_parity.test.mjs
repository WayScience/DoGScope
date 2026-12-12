// Replays the Python results through the compiled WebAssembly module.
//
//   wasm-pack build crates/dogscope_wasm --release --target nodejs \
//       --out-dir ../../target/wasm-node --out-name dogscope
//   node --test tests/wasm/
//
// Fixtures come from tools/make_wasm_fixture.py. The Rust code is shared, so
// the numbers should agree to float rounding; anything looser is a binding bug.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { test } from "node:test";

const require = createRequire(import.meta.url);
const root = new URL("../../", import.meta.url);
const wasm = require(new URL("target/wasm-node/dogscope.js", root).pathname);

const bytes = readFileSync(new URL("tests/fixtures/wasm_field.f32", root));
const pixels = new Float32Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4);
const expected = JSON.parse(
  readFileSync(new URL("tests/fixtures/wasm_expected.json", root), "utf8"),
);
const { width, height } = expected;

function closeTo(actual, wanted, label) {
  if (wanted === null) {
    assert.equal(actual, null, `${label}: expected a missing value`);
    return;
  }
  const tolerance = 1e-9 * Math.max(1, Math.abs(wanted));
  assert.ok(
    Math.abs(actual - wanted) <= tolerance,
    `${label}: ${actual} differs from ${wanted}`,
  );
}

function checkColumns(actual, wanted, label) {
  assert.equal(actual.length, wanted.length, `${label}: column count`);
  actual.forEach(([name, value], i) => {
    assert.equal(name, wanted[i][0], `${label}: column name`);
    closeTo(value, wanted[i][1], `${label} ${name}`);
  });
}

for (const [label, spec] of Object.entries(expected.cases)) {
  test(`measure matches Python: ${label}`, () => {
    const options = JSON.stringify({ ...spec.options, name: "DNA", scale_columns: true });
    const result = JSON.parse(wasm.measure(pixels, width, height, options));
    checkColumns(result.columns, spec.columns, label);
  });

  test(`detect_blobs matches Python: ${label}`, () => {
    const flat = wasm.detect_blobs(pixels, width, height, JSON.stringify(spec.options));
    assert.ok(spec.blobs.length >= 5 * 10, "the fixture should contain real blobs");
    assert.equal(flat.length, spec.blobs.length, "blob count");
    spec.blobs.forEach((value, i) => closeTo(flat[i], value, `blob value ${i}`));
  });
}

test("reference adds the JS columns like Python", () => {
  const { bright, dark, columns } = expected.reference;
  const options = JSON.stringify({ name: "DNA", reference: { bright, dark } });
  const result = JSON.parse(wasm.measure(pixels, width, height, options));
  checkColumns(result.columns, columns, "reference");
});

test("default parameters match Python", () => {
  const defaults = JSON.parse(wasm.default_params());
  for (const [name, value] of Object.entries(expected.default_params)) {
    assert.equal(defaults[name], value, name);
  }
});

test("bad input is rejected with a message, not a crash", () => {
  assert.throws(() => wasm.measure(pixels, width + 1, height, ""), /pixel buffer has/);
  assert.throws(() => wasm.measure(pixels, 1.5, height, ""), /positive integer/);
  assert.throws(() => wasm.measure(pixels, 0, height, ""), /positive integer/);
  assert.throws(() => wasm.measure(pixels, NaN, height, ""), /positive integer/);
  assert.throws(() => wasm.measure(pixels, width, height, "[1]"), /JSON object/);
  assert.throws(() => wasm.measure(pixels, width, height, '{"bogus":1}'), /unknown field/);
  assert.throws(() => wasm.measure(pixels, width, height, '{"octaves":0}'), /octaves/);
  assert.throws(() => wasm.measure(pixels, width, height, '{"octaves":6}'), /too small/);
  const withNaN = new Float32Array(pixels);
  withNaN[10] = NaN;
  assert.throws(() => wasm.measure(withNaN, width, height, ""), /NaN/);
});

test("a flat image reports missing values as null", () => {
  const flat = new Float32Array(200 * 200).fill(3);
  const result = JSON.parse(wasm.measure(flat, 200, 200, '{"name":"F"}'));
  const ratio = result.columns.find(([name]) => name === "DoG_DarkBrightRatio_F");
  assert.equal(ratio[1], null);
});

test("version is reported", () => {
  assert.match(wasm.version(), /^\d+\.\d+\.\d+/);
});
