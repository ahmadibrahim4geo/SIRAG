import test from "node:test";
import assert from "node:assert/strict";
import {spawnSync} from "node:child_process";
const expected = [
  "sirag_advisory_session",
  "sirag_apply_advisory_edits",
  "sirag_audit_academic_evidence",
  "sirag_audit_academic_text",
  "sirag_audit_long_pdf",
  "sirag_audit_source_report",
  "sirag_benchmark_status",
  "sirag_build_formatted_docx",
  "sirag_compute_equation",
  "sirag_data_source_product",
  "sirag_diacritize_arabic",
  "sirag_discover_data_sources",
  "sirag_discover_geodata",
  "sirag_discover_literature",
  "sirag_domain_qa",
  "sirag_examiner_review",
  "sirag_export_provenance",
  "sirag_export_references",
  "sirag_extract_task_contract",
  "sirag_geo_capabilities",
  "sirag_geo_execute",
  "sirag_geo_plan",
  "sirag_geo_post_run_validate",
  "sirag_geolex_lookup",
  "sirag_lookup_knowledge",
  "sirag_multi_layer_review",
  "sirag_numeric_consistency",
  "sirag_plan_page_budget",
  "sirag_read_source_folder",
  "sirag_reduce_content",
  "sirag_repair_academic_numbering",
  "sirag_resolve_entity",
  "sirag_review_flow",
  "sirag_review_manuscript",
  "sirag_review_reporting",
  "sirag_search_methods",
  "sirag_session_charter",
  "sirag_similarity_audit",
  "sirag_source_learning_plan",
  "sirag_supervision",
  "sirag_term_consistency",
  "sirag_translate_audit",
  "sirag_translation_memory",
  "sirag_verify_claim_support",
  "sirag_verify_reference"
];
test("V10 MCP stdio preserves all 39 baseline tool IDs and input schemas",()=>{
 const rpc=spawnSync(process.execPath,["scripts/sirag_mcp.mjs"],{
  input:JSON.stringify({jsonrpc:"2.0",id:1,method:"tools/list",params:{}})+"\n",
  encoding:"utf8",timeout:30000
 });
 assert.equal(rpc.status,0,rpc.stderr);
 const result=JSON.parse(rpc.stdout).result;
 assert.ok(Array.isArray(result.tools));
 assert.deepEqual(result.tools.map(x=>x.name).sort(),expected);
 for(const item of result.tools){
  assert.equal(item.inputSchema.type,"object",item.name);
  assert.equal(typeof item.description,"string",item.name);
  assert.ok(item.description.trim(),item.name);
 }
});
