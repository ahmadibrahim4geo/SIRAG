import test from "node:test";
import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import os from "node:os";
import path from "node:path";

test("MCP returns reviewed Arabic reference guidance without changing the text",()=>{
  const query={language:"ar-EG",rhetorical_function:"disambiguate-pronunciation",permitted_source_ids:["B07"]};
  const request={jsonrpc:"2.0",id:1,method:"tools/call",params:{name:"sirag_lookup_knowledge",arguments:{query}}};
  const rpc=spawnSync(process.execPath,["scripts/sirag_mcp.mjs"],{input:JSON.stringify(request)+"\n",encoding:"utf8"});
  assert.equal(rpc.status,0,rpc.stderr);
  const reply=JSON.parse(rpc.stdout);
  assert.equal(reply.result.isError,false);
  const result=JSON.parse(reply.result.content[0].text);
  assert.equal(result.status,"CONTEXTUAL_CANDIDATES");
  assert.equal(result.auto_apply,false);
  assert.deepEqual(result.reference_guidance.map(card=>card.rule_id),[
    "REF-AR-SELECTIVE-DIACRITICS","REF-AR-PLACE-NAME-DIACRITICS"
  ]);
  assert.ok(result.reference_guidance.every(card=>card.source_locator.source_id==="B07"));
});

test("sirag_mcp stdio server advertises the tools and handles dialogue, DOCX and scope checks", async () => {
  const tmpDir = mkdtempSync(path.join(os.tmpdir(), "sirag-mcp-e20-"));
  try {
    const child = spawn(process.execPath, ["scripts/sirag_mcp.mjs"], { stdio: ["pipe", "pipe", "pipe"] });
    const responses = [];
    let buf = "";

    child.stdout.on("data", chunk => {
      buf += chunk.toString("utf8");
      const lines = buf.split("\n");
      buf = lines.pop() ?? "";
      for (const ln of lines) {
        if (ln.trim()) responses.push(JSON.parse(ln));
      }
    });

    const send = obj => child.stdin.write(JSON.stringify(obj) + "\n");
    const fixture = JSON.parse(readFileSync(new URL("../../examples/phase3-institute-paper-fixture.json", import.meta.url), "utf8"));
    const docxOut = path.join(tmpDir, "mcp_generated.docx");
    const redOut = path.join(tmpDir, "mcp_red.docx");

    send({ jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2024-11-05" } });
    send({ jsonrpc: "2.0", method: "notifications/initialized" });
    send({ jsonrpc: "2.0", id: 2, method: "tools/list" });
    send({ jsonrpc: "2.0", id: 3, method: "tools/call", params: { name: "sirag_discover_geodata", arguments: { query: "مناخ", access_tier: "FREE_OPEN", limit: 5 } } });
    send({ jsonrpc: "2.0", id: 4, method: "tools/call", params: { name: "sirag_plan_page_budget", arguments: { genre: "research-paper", max_pages: 6, language: "ar", visual_count: 1 } } });
    send({ jsonrpc: "2.0", id: 5, method: "tools/call", params: { name: "sirag_audit_academic_text", arguments: { doc: fixture } } });
    send({ jsonrpc: "2.0", id: 6, method: "tools/call", params: { name: "sirag_discover_literature", arguments: { query: "Nile delta", approve_network: false } } });
    send({ jsonrpc: "2.0", id: 7, method: "tools/call", params: { name: "sirag_search_methods", arguments: { query: "Kriging", limit: 3 } } });
    send({
      jsonrpc: "2.0",
      id: 8,
      method: "tools/call",
      params: {
        name: "sirag_advisory_session",
        arguments: {
          action: "start",
          payload: {
            id: "mcp-s1",
            entry: "idea",
            mode: "advise",
            dialogue_mode: "guided",
            categories: ["idea", "formatting"],
            contract: { task_id: "t1", allowed_actions: ["read", "analyze", "draft"], forbidden_actions: [], network_policy: "DENY", data_policy: "LOCAL_ONLY" }
          }
        }
      }
    });
    // E20 negative: path traversal rejected & unapproved write rejected
    send({
      jsonrpc: "2.0",
      id: 9,
      method: "tools/call",
      params: {
        name: "sirag_review_manuscript",
        arguments: { source_path: "../outside_secret.docx", mode: "audit" }
      }
    });
    send({
      jsonrpc: "2.0",
      id: 10,
      method: "tools/call",
      params: {
        name: "sirag_build_formatted_docx",
        arguments: { spec: fixture, profile_id: "egyptian-thesis-traditional", target_path: docxOut, write_approved: false, allow_temp: true }
      }
    });
    // Raw text audit works without files
    send({
      jsonrpc: "2.0",
      id: 11,
      method: "tools/call",
      params: {
        name: "sirag_review_manuscript",
        arguments: { text: "في ضوء حقيقة أن الطقس متقلب، تراوح المتوسط بين 10 إلى 20 درجة.", mode: "audit" }
      }
    });
    send({jsonrpc:"2.0",id:14,method:"tools/call",params:{name:"sirag_review_manuscript",
      arguments:{text:"بناءاً على ذلك يلعب دورًا محوريًا.",categories:["spelling"]}}});
    send({jsonrpc:"2.0",id:15,method:"tools/call",params:{name:"sirag_verify_reference",
      arguments:{spec:{expected:{doi:"10.1000/example"},contract:{network_policy:"DENY"}}}}});

    // Authorized DOCX creation + redline audit over MCP when python-docx is available
    const hasDocx = spawnSync(process.platform === "win32" ? "python" : "python3", ["-c", "import importlib.util,sys;sys.exit(0 if importlib.util.find_spec('docx') else 1)"]).status === 0;
    if (hasDocx) {
      send({
        jsonrpc: "2.0",
        id: 12,
        method: "tools/call",
        params: {
          name: "sirag_build_formatted_docx",
          arguments: { spec: fixture, profile_id: "egyptian-thesis-traditional", target_path: docxOut, write_approved: true, allow_temp: true }
        }
      });
      send({
        jsonrpc: "2.0",
        id: 13,
        method: "tools/call",
        params: {
          name: "sirag_review_manuscript",
          arguments: { source_path: docxOut, mode: "mark-red", target_path: redOut, write_approved: true, allow_temp: true }
        }
      });
    }

    child.stdin.end();
    await new Promise((resolve, reject) => {
      child.on("close", code => (code === 0 ? resolve() : reject(new Error("MCP exited with " + code))));
      child.on("error", reject);
    });

    const byId = Object.fromEntries(responses.map(r => [r.id, r]));
    assert.equal(byId[1].result.serverInfo.name, "sirag-mcp");
    const names = byId[2].result.tools.map(tool => tool.name);
    assert.ok(names.length >= 19);
    for (const tool of ["sirag_data_source_product", "sirag_discover_data_sources", "sirag_read_source_folder", "sirag_lookup_knowledge", "sirag_term_consistency", "sirag_session_charter", "sirag_numeric_consistency", "sirag_multi_layer_review", "sirag_examiner_review"]) assert.ok(names.includes(tool));

    const geoOut = JSON.parse(byId[3].result.content[0].text);
    assert.ok(geoOut.records.length >= 1);
    assert.ok(geoOut.records.every(m => m.access_tier === "FREE_OPEN"));

    const budgetOut = JSON.parse(byId[4].result.content[0].text);
    assert.equal(budgetOut.status, "BUDGET_ALLOCATED");

    const auditOut = JSON.parse(byId[5].result.content[0].text);
    assert.equal(auditOut.status, "PASS_STRUCTURAL_RIGOR");

    const litBlocked = JSON.parse(byId[6].result.content[0].text);
    assert.equal(litBlocked.status, "BLOCKED");

    const methodOut = JSON.parse(byId[7].result.content[0].text);
    assert.ok(methodOut.matches.length >= 1);

    const advOut = JSON.parse(byId[8].result.content[0].text);
    assert.equal(advOut.summary.dialogue_mode, "guided");
    assert.ok(advOut.session_state.schema === 1);

    assert.equal(byId[9].result.isError, true);
    assert.equal(byId[10].result.isError, true);

    const textAuditOut = JSON.parse(byId[11].result.content[0].text);
    assert.equal(textAuditOut.status, "TEXT_AUDIT_ONLY");
    assert.ok(textAuditOut.rhetoric_alerts.length >= 1);
    const scoped = JSON.parse(byId[14].result.content[0].text);
    assert.ok(scoped.rhetoric_alerts.every(alert => alert.category === "spelling"));
    assert.equal(scoped.rhetoric_alerts.some(alert => alert.code === "AR_CALQUE_PLAYS_ROLE"), false);
    assert.ok(scoped.findings.every(finding => finding.category === "spelling"));
    assert.equal(JSON.parse(byId[15].result.content[0].text).status, "BLOCKED");

    if (hasDocx) {
      const builtOut = JSON.parse(byId[12].result.content[0].text);
      assert.equal(builtOut.status, "PARTIAL");
      assert.equal(builtOut.font_availability_notice.requested_arabic_font, "Traditional Arabic");
      const revOut = JSON.parse(byId[13].result.content[0].text);
      assert.equal(revOut.mode, "mark-red");
      assert.equal(revOut.original_text_preserved, true);
    }
  } finally {
    rmSync(tmpDir, { recursive: true, force: true });
  }
});
