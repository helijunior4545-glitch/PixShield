"use strict";
const el=id=>document.getElementById(id);
let generation=0;
function base(){return "/api/organizations/"+encodeURIComponent(el("org").value)+"/credentials/"}
function append(host,tag,text){const node=document.createElement(tag);node.textContent=text;host.append(node);return node}
function csrf(){const raw=document.cookie.split(";").map(s=>s.trim()).find(s=>s.startsWith("csrftoken="));return raw?decodeURIComponent(raw.slice(10)):""}
function forget(){el("secretInput").value="";el("secretInput").type="password";el("secret").hidden=true;el("result").textContent=""}
async function api(url,method="GET",data,token){
  const res=await fetch(url,{method,cache:"no-store",headers:{"Content-Type":"application/json","X-CSRFToken":csrf(),...(token?{"Authorization":"Bearer "+token}:{})},...(data===undefined?{}:{body:JSON.stringify(data)})});
  const value=await res.json();
  if(!res.ok)throw Error(value.error||"Falha na solicitação");
  return value;
}
async function refresh(){
  const g=++generation;
  el("notice").textContent="Carregando…";el("keys").replaceChildren();el("metrics").replaceChildren();
  const url=base();
  try{
    const data=await api(url);if(g!==generation)return;
    const keys=data.keys;
    append(el("metrics"),"p","Credenciais recentes: "+keys.length+" · Chamadas contabilizadas: "+keys.reduce((n,k)=>n+k.total_requests,0));
    for(const k of keys){
      const item=append(el("keys"),"article","");
      append(item,"h3",k.label+" · "+k.scope);
      append(item,"p",(k.active?"Ativa":"Revogada")+" · "+k.total_requests+" chamadas");
      if(k.active){
        const button=append(item,"button","Revogar");button.type="button";
        button.addEventListener("click",async()=>{
          if(!window.confirm("Revogar esta chave?"))return;
          button.disabled=true;
          try{await api(url+k.id+"/","DELETE");if(g===generation){forget();await refresh()}}
          catch(err){if(g===generation)el("notice").textContent=err.message;button.disabled=false}
        });
      }
    }
    el("notice").textContent="Credenciais carregadas";
  }catch(err){if(g===generation)el("notice").textContent=err.message}
}
if(el("org")){
  el("org").addEventListener("change",()=>{forget();refresh()});
  el("clearKey").addEventListener("click",forget);
  el("showKey").addEventListener("click",()=>{el("secretInput").type=el("secretInput").type==="password"?"text":"password"});
  el("copyKey").addEventListener("click",async()=>{
    try{await navigator.clipboard.writeText(el("secretInput").value);el("notice").textContent="Chave copiada"}
    catch(err){el("notice").textContent="Mostre a chave e copie manualmente"}
  });
  el("keyForm").addEventListener("submit",async event=>{
    event.preventDefault();const g=generation;const btn=el("keyForm").querySelector("button");btn.disabled=true;forget();
    try{
      const value=await api(base(),"POST",{label:el("label").value,scope:el("scope").value});
      if(g===generation){el("secretInput").value=value.token;el("secret").hidden=false;await refresh()}
    }catch(err){if(g===generation)el("notice").textContent=err.message}
    finally{btn.disabled=false}
  });
  el("playForm").addEventListener("submit",async event=>{
    event.preventDefault();const g=generation,token=el("secretInput").value;
    if(!token){el("result").textContent="Crie uma chave nesta sessão para usar o playground.";return}
    try{
      const value=await api("/api/v1/analyze/","POST",{message:el("message").value},token);
      if(g===generation&&token===el("secretInput").value){
        el("result").textContent=JSON.stringify(value,null,2);await refresh();
      }
    }catch(err){if(g===generation)el("result").textContent=err.message}
  });
  refresh();
}
