#!/usr/bin/env node
// Long-lived JSON-lines bridge to the vendored offline submorph WASM engine.
// Python collector writes one request per line:
//   {"input": "...", "target": "mihomo|sing-box|v2ray|uri", "options": {...}}
// and reads one JSON response per line. No network access is performed here.
import readline from "node:readline";
import { convert, version } from "../site/vendor/submorph/node.js";

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });

rl.on("line", (line) => {
  if (!line.trim()) return;
  let request = {};
  try {
    request = JSON.parse(line);
    if (request.op === "version") {
      process.stdout.write(JSON.stringify({ ok: true, version: version() }) + "\n");
      return;
    }
    const result = convert(String(request.input ?? ""), String(request.target ?? ""), request.options || {});
    process.stdout.write(JSON.stringify({
      ok: true,
      output: result.output,
      source_format: result.sourceFormat,
      file_ext: result.fileExt,
      nodes: result.nodes || [],
      diagnostics: result.diagnostics || [],
    }) + "\n");
  } catch (error) {
    process.stdout.write(JSON.stringify({
      ok: false,
      code: error && error.code ? String(error.code) : "error",
      error: String(error && error.message ? error.message : error),
    }) + "\n");
  }
});