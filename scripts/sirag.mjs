import {readFileSync,statSync} from "node:fs";
import {operations} from "./operation_registry.mjs";
const [operation,path]=process.argv.slice(2);

try{if(!Object.hasOwn(operations,operation)||!path)throw Error("Usage: node scripts/sirag.mjs <"+Object.keys(operations).join("|")+"> <authorized-input.json>");const s=statSync(path);if(!s.isFile()||s.size>20*1024*1024)throw Error("Expected regular input file <=20 MiB");const input=JSON.parse(readFileSync(path,"utf8"));console.log(JSON.stringify(await operations[operation](input),null,2));}catch(e){console.error(e.message);process.exitCode=1}
