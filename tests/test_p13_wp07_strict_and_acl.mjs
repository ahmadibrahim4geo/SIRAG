import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { execFileSync } from "node:child_process";
import { hardenWindowsSessionAcl } from "../scripts/advisory_session.mjs";

test("WP-07: hardenWindowsSessionAcl restricts private session dir ACL on Windows", { skip: process.platform !== "win32" }, () => {
  const dir = mkdtempSync(join(tmpdir(), "sirag-acl-test-"));
  try {
    const res = hardenWindowsSessionAcl(dir);
    assert.equal(res.hardened, true);
    assert.ok(res.icacls_output.toLowerCase().includes(res.user.toLowerCase()));
    assert.ok(res.icacls_output.includes("(OI)(CI)(F)"));
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("WP-07: SIRAG_STRICT_V10=1 rejects missing contract in Python v10_local_policy", () => {
  const pyCode = [
    "import os, sys; sys.path.insert(0, 'scripts'); import v10_local_policy as p",
    "os.environ.pop('SIRAG_STRICT_V10', None)",
    "assert p.require_v10_cli_contract(None, actions=('read',)) is None",
    "os.environ['SIRAG_STRICT_V10'] = '1'",
    "try:\n p.require_v10_cli_contract(None, actions=('read',))\n raise SystemExit(2)\nexcept ValueError as e:\n assert 'SIRAG_STRICT_V10=1' in str(e)",
    "print('STRICT_OK')"
  ].join("\n");
  const out = execFileSync("python", ["-c", pyCode], { encoding: "utf8" });
  assert.ok(out.includes("STRICT_OK"));
});
