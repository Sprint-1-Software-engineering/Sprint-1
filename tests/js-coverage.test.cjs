const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { test } = require("node:test");

const converter = path.resolve(__dirname, "../scripts/final/v8_to_lcov.cjs");
const source = "function one() {\n  return 1;\n}\nfunction two() {\n  return 2;\n}\none();\n";

function run(entries) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "tb-js-coverage-"));
  try {
    fs.mkdirSync(path.join(dir, "src"));
    fs.writeFileSync(path.join(dir, "src", "example.js"), source);
    fs.writeFileSync(path.join(dir, "input.json"), JSON.stringify(entries));
    const result = spawnSync(process.execPath, [converter, "input.json", "lcov.info"], {
      cwd: dir, encoding: "utf8"
    });
    const output = fs.existsSync(path.join(dir, "lcov.info"))
      ? fs.readFileSync(path.join(dir, "lcov.info"), "utf8") : "";
    return { ...result, output };
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}

test("delta samples do not turn omitted functions into hits", () => {
  const result = run([{
    path: "src/example.js",
    source,
    functions: [{
      functionName: "one", isBlockCoverage: true,
      ranges: [{ startOffset: 0, endOffset: source.indexOf("function two"), count: 1 }]
    }]
  }]);
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.output, /^SF:src\/example\.js$/m);
  assert.match(result.output, /^DA:2,1$/m);
  assert.match(result.output, /^DA:5,0$/m);
});

test("empty or mismatched coverage is rejected", () => {
  assert.notEqual(run([]).status, 0);
  assert.notEqual(run([{ path: "src/example.js", source, functions: [] }]).status, 0);
  assert.notEqual(run([{ path: "src/example.js", source: "wrong", functions: [{}] }]).status, 0);
});
