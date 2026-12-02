import {readFileSync,statSync} from "node:fs";
import {operations} from "./operation_registry.mjs";
import {inspectAtlasCatalog} from "../integrations/repository-discovery/resolve.mjs";
const [operation,path]=process.argv.slice(2);

try{if((!Object.hasOwn(operations,operation)&&operation!=="atlasCatalog")||!path)throw Error("Usage: node scripts/sirag.mjs <atlasCatalog|"+Object.keys(operations).join("|")+"> <authorized-input.json>");const s=statSync(path);if(!s.isFile()||s.size>20*1024*1024)throw Error("Expected regular input file <=20 MiB");const input=JSON.parse(readFileSync(path,"utf8"));const result=operation==="atlasCatalog"?inspectAtlasCatalog(input,{topic:process.argv[4]}):await operations[operation](input);console.log(JSON.stringify(result,null,2));}catch(e){console.error(e.message);process.exitCode=1}
