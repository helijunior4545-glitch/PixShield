"use strict";
const el=id=>document.getElementById(id);
let generation=0;
function line(host,text){const p=document.createElement("p");p.textContent=text;host.append(p);}
async function get(url){const r=await fetch(url,{cache:"no-store"});if(!r.ok)throw Error("Consulta indisponível ("+r.status+")");return r.json();}
async function load(){
 const g=++generation,org=el("org").value;
 for(const id of ["metrics","events","keys"])el(id).replaceChildren();
 el("notice").textContent=org?"Carregando…":"Selecione uma organização proprietária.";
 if(!org)return;
 const base="/api/organizations/"+encodeURIComponent(org)+"/";
 const q=new URLSearchParams({severity:el("severity").value,kind:el("kind").value});
 try{
  const [a,b]=await Promise.all([get(base+"security-events/?"+q),get(base+"credentials/")]);
  if(g!==generation)return;
  for(const severity of ["high","medium","info"])line(el("metrics"),severity+": "+a.events.filter(x=>x.severity===severity).reduce((n,x)=>n+x.count,0));
  for(const x of a.events)line(el("events"),x.bucket+" | "+x.severity+" | "+x.kind+" | "+x.credential_id+" | "+x.count);
  for(const x of b.keys)line(el("keys"),x.label+" | "+(!x.active?"Revogada":x.expires_at&&Date.parse(x.expires_at)<=Date.now()?"Expirada":"Ativa")+" | "+x.total_requests+" requisições | "+(x.expires_at||"Sem expiração"));
  el("notice").textContent="Consulta concluída.";
 }catch(e){if(g===generation)el("notice").textContent=e.message;}
}
for(const id of ["org","severity","kind"])el(id).addEventListener("change",load);
el("refresh").addEventListener("click",load);
load();
