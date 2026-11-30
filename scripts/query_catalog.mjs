import {readFileSync,statSync} from "node:fs";
import {parseCsv,findCatalogExtended} from "./catalog.mjs";
const [path,...query]=process.argv.slice(2);
if(!path||!query.length){console.error("Usage: node scripts/query_catalog.mjs <authorized-local-index.csv> <query>");process.exit(2)}
try{
 const size=statSync(path);
 if(!size.isFile()||size.size>100*1024*1024)throw Error("Regular CSV file <=100 MiB required");
 const rows=parseCsv(readFileSync(path,"utf8"));
 console.log(JSON.stringify(findCatalogExtended(rows,query.join(" ")),null,2));
}catch(e){console.error(e.message);process.exitCode=1}
