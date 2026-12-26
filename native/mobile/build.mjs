import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
const root=path.dirname(fileURLToPath(import.meta.url)),url=process.env.CHOOSABLE_URL;
if(!url||new URL(url).protocol!=='https:')throw Error('Set CHOOSABLE_URL to your deployed HTTPS server');
fs.rmSync(path.join(root,'www'),{recursive:true,force:true});fs.cpSync(path.join(root,'../../web'),path.join(root,'www'),{recursive:true});
fs.writeFileSync(path.join(root,'www/config.js'),'window.CHOOSABLE_API = '+JSON.stringify(new URL(url).origin)+';');
