const fs = require("node:fs");
const path = require("node:path");
const v8toIstanbul = require("v8-to-istanbul");
const { createCoverageMap } = require("istanbul-lib-coverage");
const libReport = require("istanbul-lib-report");
const reports = require("istanbul-reports");

async function main() {
  const [input, output] = process.argv.slice(2);
  if (!input || !output) throw new Error("Usage: node v8_to_lcov.cjs INPUT OUTPUT");
  const entries = JSON.parse(fs.readFileSync(input, "utf8"));
  if (!Array.isArray(entries) || !entries.length) throw new Error("Empty JavaScript coverage");
  const map = createCoverageMap({});
  for (const entry of entries) {
    if (!Array.isArray(entry.functions) || !entry.functions.length) {
      throw new Error(`Missing V8 function coverage: ${entry.path}`);
    }
    const absolute = path.resolve(entry.path);
    const src = path.resolve("src") + path.sep;
    if (!absolute.startsWith(src) || path.extname(absolute) !== ".js" ||
        fs.readFileSync(absolute, "utf8") !== entry.source) {
      throw new Error(`JavaScript coverage source mismatch: ${entry.path}`);
    }
    const converter = v8toIstanbul(absolute, 0, { source: entry.source });
    await converter.load();
    // Delta samples can omit functions; the converter otherwise defaults omitted lines to one hit.
    converter.applyCoverage([{ functionName: "", isBlockCoverage: false, ranges: [
      { startOffset: 0, endOffset: entry.source.length, count: 0 }
    ] }]);
    converter.applyCoverage(entry.functions);
    map.merge(converter.toIstanbul());
  }
  const context = libReport.createContext({ dir: path.dirname(output), coverageMap: map });
  reports.create("lcovonly", { file: path.basename(output) }).execute(context);
  const lcov = fs.readFileSync(output, "utf8").replace(/^SF:(.*)$/gm, (_, file) =>
    `SF:${file.replace(/\\/g, "/")}`);
  const files = [...lcov.matchAll(/^SF:(.+)$/gm)].map(match => match[1]);
  if (!files.length || !/^DA:\d+,[1-9]\d*/m.test(lcov) ||
      files.some(file => !file.startsWith("src/") || !fs.existsSync(file))) {
    throw new Error("LCOV has no hits or contains an invalid source path");
  }
  fs.writeFileSync(output, lcov);
  if (!fs.statSync(output).size) throw new Error("LCOV report is empty");
  console.log(`JavaScript LCOV: ${output}; sources: ${map.files().length}`);
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
