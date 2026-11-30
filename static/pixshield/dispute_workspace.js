(()=>{"use strict";
const el=k=>document.getElementById("d-"+k),org=el("org"),tx=el("tx"),dispute=el("dispute");
if(!org)return;
let generation=0,claims=[];
const panels=["summary","requirements","timeline","conflicts","gaps","workflow"];
const base=()=>"/api/organizations/"+encodeURIComponent(org.value)+"/commercial-transactions/";
const txbase=()=>base()+encodeURIComponent(tx.value)+"/disputes/";
const labels={buyer:"Comprador",seller:"Vendedor",unknown:"Desconhecido",non_delivery:"Não entrega",unauthorized_payment:"Pagamento não autorizado",payment_disputed:"Pagamento contestado",refund_disputed:"Reembolso contestado",terms_disputed:"Termos contestados",other:"Outros",order:"Pedido",payment:"Pagamento",delivery:"Entrega",communication:"Comunicação",refund:"Reembolso",not_recorded:"Não registrada",awaiting_verification:"Aguardando verificação",integrity_review:"Revisar integridade",unsealed_review:"Revisar selo",match:"Hash correspondente",mismatch:"Hash divergente",unsealed:"Sem selo",pending:"Pendente",completed:"Concluída"};
const label=k=>labels[k]||String(k);
function line(panel,value){const p=document.createElement("p");p.textContent=value;el(panel).append(p)}
function clear(){el("results").hidden=true;panels.forEach(k=>el(k).replaceChildren())}
function reset(s){s.replaceChildren();s.disabled=true}
function option(s,value,text){const o=document.createElement("option");o.value=value;o.textContent=text;s.append(o)}
async function get(url){const r=await fetch(url,{credentials:"same-origin",cache:"no-store"});if(!r.ok)throw Error("HTTP "+r.status);return r.json()}
function fail(g){if(g===generation){clear();el("status").textContent="Consulta indisponível. Nenhum resultado parcial exibido."}}
async function list(){const g=++generation;clear();reset(tx);reset(dispute);claims=[];el("status").textContent="Carregando transações…";try{const d=await get(base());if(g!==generation)return;for(const t of d.transactions)option(tx,t.id,t.reference);tx.disabled=!tx.options.length;if(tx.disabled){el("status").textContent="Nenhuma transação registrada.";return}await disputes()}catch(e){fail(g)}}
async function disputes(){const g=++generation;clear();reset(dispute);claims=[];el("status").textContent="Carregando contestações…";try{const d=await get(txbase());if(g!==generation)return;claims=d.disputes;for(const c of claims)option(dispute,c.id,c.reference+" · "+label(c.reason));dispute.disabled=!dispute.options.length;if(dispute.disabled){el("status").textContent="Nenhuma contestação registrada.";return}await detail()}catch(e){fail(g)}}
async function detail(){const g=++generation;clear();if(!dispute.value)return;el("status").textContent="Consultando investigação…";try{const id=dispute.value,url=txbase()+encodeURIComponent(id)+"/";const [a,p,w]=await Promise.all([get(url+"analysis/"),get(url+"gaps/"),get(url+"workflow/")]);if(g!==generation)return;const c=claims.find(x=>x.id===id);if(!c||a.dispute_id!==id||p.dispute_id!==id||a.transaction_id!==tx.value)throw Error("Selection mismatch");
line("summary",c.reference+" · "+label(c.reason)+" · "+label(c.claimant));line("summary","Valor contestado: "+(Number.isSafeInteger(c.amount_cents)?(c.amount_cents/100).toLocaleString("pt-BR",{style:"currency",currency:"BRL"}):"Consultar valor exato no registro"));line("summary","Identidade não verificada; contexto da transação, não vínculo individual da alegação.");
for(const r of a.requirements.requirements)line("requirements",label(r.kind)+" · "+label(r.status)+" · "+r.records.length+" registros");
for(const e of [...a.timeline.dated,...a.timeline.undated])line("timeline",label(e.kind)+" · "+(e.occurred_at||"Sem data declarada")+" · "+label(e.integrity));
if(!a.timeline.dated.length&&!a.timeline.undated.length)line("timeline","Nenhuma evidência registrada na amostra.");
line("conflicts","Reconciliação aritmética: "+(a.reconciliation.arithmetic_available?"Disponível (valores declarados)":"Incompleta"));
for(const s of a.reconciliation.review_signals)line("conflicts",s);
for(const t of a.declarations.topics)if(t.cross_party_conflict||t.internal_conflict_parties.length)line("conflicts","Divergência de declarações: "+t.topic);
for(const v of a.corroboration)if(v.observed_conflict||Object.keys(v.excluded).length)line("conflicts","Revisar atestações: "+v.evidence_id);
line("conflicts","Independência institucional não comprovada.");
for(const [i,wave] of p.parallel_waves.entries())line("gaps","Onda "+(i+1)+": "+wave.join(", "));
line("gaps","Sugestões, não verificações executadas.");
line("workflow",w.initialized?w.tasks.filter(t=>t.status==="completed").length+"/"+w.tasks.length+" tarefas concluídas":"Plano ainda não inicializado.");
for(const t of w.tasks)line("workflow",t.id+" · "+label(t.status)+" · Responsável: "+(t.assignee_id??"Não atribuído"));
if(w.initialized)line("workflow","Plano congelado; pode não refletir novas evidências.");
if(a.truncated||p.truncated)line("summary","Amostra truncada: investigação incompleta.");
line("summary","Consultas não constituem snapshot atômico.");
el("results").hidden=false;el("status").textContent="Conclusão inconclusiva · nenhuma decisão financeira automática.";
}catch(e){fail(g)}}
org.addEventListener("change",list);tx.addEventListener("change",disputes);dispute.addEventListener("change",detail);el("refresh").addEventListener("click",list);list();
})();
