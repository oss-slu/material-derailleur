FROM node:18-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm install --legacy-peer-deps --no-audit --no-fund \
 && npm install ajv@8 --legacy-peer-deps --no-audit --no-fund \
 && npm cache clean --force \
 && rm -rf /tmp/* /root/.npm \
 && node -e 'const fs=require("fs"),p=require("path"),{execFileSync}=require("child_process"),N=8,nm="/app/node_modules",sz=d=>{const s=fs.lstatSync(d);return s.isDirectory()?fs.readdirSync(d).reduce((a,f)=>a+sz(p.join(d,f)),0):s.size};fs.rmSync(p.join(nm,".cache"),{recursive:true,force:true});const entries=[];for(const d of fs.readdirSync(nm)){const full=p.join(nm,d);if(d.startsWith("@")&&fs.lstatSync(full).isDirectory()){for(const c of fs.readdirSync(full))entries.push(p.join(d,c));}else entries.push(d);}const b=Array.from({length:N},(_,i)=>({dir:`/opt/nm${i+1}`,bytes:0}));b.forEach(x=>fs.mkdirSync(x.dir,{recursive:true}));entries.map(e=>({e,bytes:sz(p.join(nm,e))})).sort((x,y)=>y.bytes-x.bytes).forEach(({e,bytes})=>{b.sort((x,y)=>x.bytes-y.bytes);const src=p.join(nm,e),dst=p.join(b[0].dir,e);fs.mkdirSync(p.dirname(dst),{recursive:true});try{fs.renameSync(src,dst);}catch{execFileSync("mv",[src,dst]);}b[0].bytes+=bytes;});console.log("client layers:",b.map((x,i)=>`nm${i+1}:${(x.bytes/1048576).toFixed(1)}MB`).join(" "));'

FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
COPY --from=builder /opt/nm1 /app/node_modules/
COPY --from=builder /opt/nm2 /app/node_modules/
COPY --from=builder /opt/nm3 /app/node_modules/
COPY --from=builder /opt/nm4 /app/node_modules/
COPY --from=builder /opt/nm5 /app/node_modules/
COPY --from=builder /opt/nm6 /app/node_modules/
COPY --from=builder /opt/nm7 /app/node_modules/
COPY --from=builder /opt/nm8 /app/node_modules/
COPY . .
EXPOSE 3000
CMD ["npm", "start"]

