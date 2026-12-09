/* Reconcile existing phrase metadata; never rewrite phrase text or infer source validation. */
export function reconcile(registry,phrases){
 const fields=["section","rhetorical_function","claim_form","evidence_states","source_id","condition","avoid_when","review_state"];
 const grouped=new Map(),phraseIds=new Set();
 for(const p of phrases){if(!p.phrase_id||phraseIds.has(p.phrase_id)||!p.function_id)throw Error("Invalid phrase ID");phraseIds.add(p.phrase_id);if(!grouped.has(p.function_id))grouped.set(p.function_id,[]);grouped.get(p.function_id).push(p);}
 const known=new Set(),newFunctions=[];
 for(const fn of registry.functions){if(known.has(fn.function_id))throw Error("Duplicate function ID");known.add(fn.function_id);if((grouped.get(fn.function_id)||[]).length!==fn.variant_count)throw Error("Existing variant count mismatch: "+fn.function_id);}
 for(const [id,rows] of grouped){if(known.has(id))continue;const first=rows[0];for(const k of fields){if(!Object.hasOwn(first,k)||rows.some(p=>JSON.stringify(p[k])!==JSON.stringify(first[k])))throw Error("Conflicting metadata: "+id+" "+k);}
 const variants=rows.map(p=>p.variant_index).sort((a,b)=>a-b);if(variants.some((n,i)=>n!==i+1))throw Error("Nonconsecutive variants: "+id);
 newFunctions.push({function_id:id,...Object.fromEntries(fields.map(k=>[k,first[k]])),variant_count:rows.length});}
 const functions=[...registry.functions,...newFunctions];
 return {registry:{...registry,total_functions:functions.length,total_original_phrases:phrases.length,functions},added:newFunctions.map(x=>x.function_id)};
}
