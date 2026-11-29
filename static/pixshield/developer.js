"use strict";
const el=id=>document.getElementById(id);
let generation=0, busy=false;
function lock(value){busy=value;el("org").disabled=value;el("keyForm").querySelector("button").disabled=value;el("keys").querySelectorAll("button").forEach(b=>b.disabled=value)}
function reveal(value){el("secretInput").value=value.token;el("secret").hidden=false;}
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
      append(item,"p",(!k.active?"Revogada":k.expires_at&&Date.parse(k.expires_at)<=Date.now()?"Expirada":"Ativa")+" · "+k.total_requests+" chamadas");
      append(item,"p","Validade: "+(k.expires_at?new Date(k.expires_at).toLocaleString("pt-BR"):"Sem expiração (legada)"));
      if(k.active){
        const days=append(item,"input","");days.type="number";days.min="1";days.max="365";days.value="90";days.setAttribute("aria-label","Dias de validade da rotação");
        const rotate=append(item,"button","Rotacionar");rotate.type="button";
        rotate.addEventListener("click",async()=>{
          if(busy)return;const n=Number(days.value);if(!Number.isInteger(n)||n<1||n>365){el("notice").textContent="Validade deve ser de 1 a 365 dias";return}
          if(!window.confirm("Rotacionar? O token anterior perderá a validade imediatamente."))return;
          lock(true);forget();el("notice").textContent="Rotacionando…";try{const value=await api(url+k.id+"/","POST",{expires_in_days:n});reveal(value);await refresh()}catch(err){el("notice").textContent=err.message}finally{lock(false)}
        });
        const button=append(item,"button","Revogar");button.type="button";
        button.addEventListener("click",async()=>{
          if(busy||!window.confirm("Revogar esta chave?"))return;
          lock(true);
          try{await api(url+k.id+"/","DELETE");if(g===generation){forget();await refresh()}}
          catch(err){if(g===generation)el("notice").textContent=err.message;}finally{lock(false)}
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
    event.preventDefault();if(busy)return;const g=generation;lock(true);forget();
    try{
      const value=await api(base(),"POST",{label:el("label").value,scope:el("scope").value,expires_in_days:Number(el("expiry").value)});
      if(g===generation){el("secretInput").value=value.token;el("secret").hidden=false;await refresh()}
    }catch(err){if(g===generation)el("notice").textContent=err.message}
    finally{lock(false)}
  });
  el("playForm").addEventListener("submit",async event=>{
    event.preventDefault();if(busy)return;const g=generation,token=el("secretInput").value;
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
