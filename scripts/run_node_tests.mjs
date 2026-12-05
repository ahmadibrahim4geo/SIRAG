import { spawnSync } from "node:child_process";
import { readdirSync } from "node:fs";
import { join } from "node:path";

function listTests(directory) {
  const paths = [];
  for (const entry of readdirSync(directory, {withFileTypes: true})) {
    const path = join(directory, entry.name);
    if (entry.isDirectory()) paths.push(...listTests(path));
    else if (entry.isFile() && entry.name.endsWith(".test.mjs")) paths.push(path);
  }
  return paths;
}

const paths = listTests("tests").sort();
if (!paths.length) throw new Error("No tests");
const options = process.argv.includes("--tap") ? ["--test-reporter=tap"] : [];
const result = spawnSync(process.execPath, ["--test", ...options, ...paths], {stdio: "inherit"});
if (result.error) throw result.error;
process.exitCode = result.status ?? 1;
