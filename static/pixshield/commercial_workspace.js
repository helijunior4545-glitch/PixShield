(()=>{"use strict";
const el=id=>document.getElementById("commercial-"+id),org=el("org"),tx=el("transaction");
if(!org)return;
const keys=["lifecycle","timeline","trust","relationships","reconciliation","declarations"];
let generation=0;
const labels={order:"Pedido",payment:"Pagamento",delivery:"Entrega",communication:"Comunicação",refund:"Devolução",dispute:"Contestação",other:"Outros",declared:"Declarado",not_recorded:"Não registrado",unknown:"Desconhecido",integrity_conflict:"Conflito de integridade",declared_with_conflict:"Declarado com conflito",buyer:"Comprador",seller:"Vendedor",affirm:"Afirma",deny:"Nega",match:"Hash correspondente",mismatch:"Hash divergente",unsealed:"Sem selo",payment_for:"Pagamento do pedido",delivery_for:"Entrega do pedido",refund_for:"Devolução do pagamento",dispute_for:"Contestação do pagamento",order_authorized:"Pedido autorizado",payment_made:"Pagamento realizado",delivery_received:"Entrega recebida",refund_received:"Devolução recebida",terms_agreed:"Termos aceitos"};
const label=x=>labels[x]||String(x);
const money=x=>Number.isSafeInteger(x)?(x/100).toLocaleString("pt-BR",{style:"currency",currency:"BRL"}):"Valor indisponível";
const line=(key,value,warning=false)=>{const p=document.createElement("p");p.textContent=value;if(warning)p.className="warning";el(key).append(p)};
const base=()=>"/api/organizations/"+encodeURIComponent(org.value)+"/commercial-transactions/";
async function get(url){const r=await fetch(url,{credentials:"same-origin",cache:"no-store"});if(!r.ok)throw Error("HTTP "+r.status);return r.json()}
function clear(){el("results").hidden=true;keys.forEach(k=>el(k).replaceChildren())}
async function list(){const g=++generation;clear();tx.replaceChildren();tx.disabled=true;el("status").textContent="Carregando transações…";try{const data=await get(base());if(g!==generation)return;for(const item of data.transactions){const option=document.createElement("option");option.value=item.id;option.textContent=item.reference+" · "+money(item.amount_cents);tx.append(option)}tx.disabled=!tx.options.length;if(tx.disabled){el("status").textContent="Nenhuma transação registrada.";return}await detail()}catch(e){if(g===generation)el("status").textContent="Não foi possível consultar transações."}}
async function detail(){const g=++generation;clear();if(!tx.value)return;el("status").textContent="Carregando investigação…";const url=base()+encodeURIComponent(tx.value)+"/";try{const results=await Promise.all(keys.map(k=>get(url+k+"/")));if(g!==generation)return;const [l,t,i,r,f,d]=results;
for(const s of l.stages)line("lifecycle",label(s.kind)+" · "+label(s.status)+" · "+s.record_count+" registro(s)",s.integrity_conflict_count>0);
for(const s of [...t.dated,...t.undated])line("timeline",label(s.kind)+" · "+s.source_reference+" · "+(s.occurred_at||"Data não declarada"));
for(const s of i.records)line("trust",label(s.kind)+" · "+label(s.integrity)+" · fonte não verificada",s.integrity==="mismatch");
for(const s of r.relationships)line("relationships",label(s.relation)+" · "+s.source+" → "+s.target,s.integrity_conflict);
for(const [k,v] of Object.entries(f.declared_totals_cents))line("reconciliation",label(k)+" · "+money(v));
line("reconciliation","Líquido declarado: "+(f.arithmetic_available?money(f.declared_net_payment_cents):"Indisponível"),!f.arithmetic_available);
for(const s of f.review_signals)line("reconciliation",s,true);
for(const s of d.topics)line("declarations",label(s.topic)+" · Comprador: "+(s.positions.buyer.map(label).join(", ")||"Sem registro")+" · Vendedor: "+(s.positions.seller.map(label).join(", ")||"Sem registro"),s.cross_party_conflict||s.internal_conflict_parties.length>0);
keys.forEach((k,n)=>{if(results[n].truncated)line(k,"Amostra truncada; análise incompleta.",true);if(!el(k).children.length)line(k,"Nenhum registro.")});
el("results").hidden=false;el("status").textContent="Conclusão inconclusiva · consultas independentes, sem confirmação externa.";
}catch(e){if(g===generation){clear();el("status").textContent="Investigação indisponível. Nenhum resultado parcial exibido."}}}
org.addEventListener("change",list);tx.addEventListener("change",detail);el("refresh").addEventListener("click",list);list();
})();
