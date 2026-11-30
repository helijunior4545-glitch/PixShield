(()=>{"use strict";
const el=k=>document.getElementById("c-"+k),org=el("org"),tx=el("tx");
if(!org)return;
let generation=0;
const engines=[["temporal","temporal-review","pixshield.temporal.review.v1"],["financial","financial-review","pixshield.financial.review.v1"],["reuse","evidence-reuse","pixshield.evidence.reuse.v1"],["source","source-review","pixshield.source.review.v1"],["manipulation","manipulation-review","pixshield.manipulation.review.v1"]];
const labels={record_integrity_mismatch:"Conflito de integridade",invalid_content_digest_format:"Hash de conteúdo inválido",reference_multiple_content_digests:"Referência com hashes distintos",missing_record_seal:"Selo ausente",signed_position_conflict:"Posições assinadas divergentes",same_key_position_conflict:"Posições conflitantes na mesma chave",shared_key_review:"Chave compartilhada",excluded_attestation_review:"Atestação excluída",cross_party_declaration_conflict:"Declarações de partes divergentes",internal_party_declaration_conflict:"Declarações internas divergentes",declared_sequence_review:"Sequência declarada divergente",declared_event_after_recording:"Evento declarado após registro",repeated_reference_review:"Referência repetida",declared_payment_exceeds_order:"Pagamento declarado superior ao pedido",declared_delivery_exceeds_order:"Entrega declarada superior ao pedido",declared_refund_exceeds_payment:"Reembolso declarado superior ao pagamento",declared_dispute_exceeds_payment:"Contestação declarada superior ao pagamento"};
function line(k,v){const p=document.createElement("p");p.textContent=v;el(k).append(p)}
function clear(){el("results").hidden=true;for(const k of ["summary",...engines.map(e=>e[0])])el(k).replaceChildren()}
function fail(g){if(g===generation){clear();el("status").textContent="Consulta indisponível. Nenhum resultado parcial exibido."}}
const base=()=>"/api/organizations/"+encodeURIComponent(org.value)+"/commercial-transactions/";
async function get(url){const r=await fetch(url,{credentials:"same-origin",cache:"no-store"});if(!r.ok)throw Error("HTTP "+r.status);return r.json()}
async function list(){const g=++generation;clear();tx.replaceChildren();tx.disabled=true;el("status").textContent="Carregando transações…";try{const d=await get(base());if(g!==generation)return;for(const t of d.transactions){const o=document.createElement("option");o.value=t.id;o.textContent=t.reference;tx.append(o)}tx.disabled=!tx.options.length;if(tx.disabled){el("status").textContent="Nenhuma transação registrada.";return}await detail()}catch(e){fail(g)}}
async function detail(){const g=++generation;clear();if(!tx.value)return;const id=tx.value,url=base()+encodeURIComponent(id)+"/";el("status").textContent="Consultando cinco motores…";try{
const results=await Promise.all(engines.map(e=>get(url+e[1]+"/")));if(g!==generation)return;
results.forEach((d,i)=>{if(d.schema!==engines[i][2]||d.transaction_id!==id||d.conclusion!=="inconclusive"||d.funds_action!=="none"||!Array.isArray(d.review_signals)||typeof d.truncated!=="boolean")throw Error("Invalid response")});
line("summary","Transação: "+id);line("summary","Cinco motores consultados; sinais podem se sobrepor e não representam uma pontuação de fraude.");line("summary","Consultas não constituem snapshot atômico. Identidade e conteúdo original não verificados.");
if(results.some(d=>d.truncated))line("summary","Amostra truncada: investigação incompleta.");
results.forEach((d,i)=>{const k=engines[i][0];line(k,d.review_signals.length+" sinais na amostra"+(d.truncated?" · incompleta":""));if(!d.review_signals.length)line(k,"Nenhum sinal observado; isso não comprova ausência de problemas.");
for(const s of d.review_signals){line(k,labels[s.code]||s.code||"Correspondência entre transações");const ids=[...(s.evidence_ids||[]),...(s.declaration_ids||[]),...(s.evidence_id?[s.evidence_id]:[])];if(ids.length)line(k,"Registros: "+ids.join(", "));if(s.topic)line(k,"Tema: "+s.topic);for(const m of s.matches||[])line(k,"Transação "+m.transaction_id+" · evidência "+m.evidence_id+" · "+m.match_types.join(", "));}
if(k==="temporal"){line(k,"Sem data: "+d.undated_ids.length+" · excluídos: "+d.excluded.length);for(const c of d.comparisons)line(k,c.categories.join(" / ")+" · "+c.status)}
if(k==="financial"){for(const [kind,c] of Object.entries(d.categories))line(k,kind+" · "+c.status+" · "+(Number.isSafeInteger(c.declared_cents)?String(c.declared_cents)+" centavos":"Valor não exibido")+" · exclusões: "+c.exclusions.length);line(k,"Valores declarados não selados.")}
if(k==="reuse")line(k,"Registros excluídos: "+d.excluded_ids.length);
if(k==="source"){for(const a of d.attestation_summaries)line(k,a.evidence_id+" · "+a.valid_key_groups+" grupos de chaves · "+a.pattern);line(k,"Independência não comprovada.")}
if(k==="manipulation"){for(const gap of d.verification_gaps)line(k,(labels[gap.code]||gap.code)+" · "+gap.evidence_ids.join(", "));line(k,"Conteúdo original e âncora externa não verificados.")}
});
el("results").hidden=false;el("status").textContent="Conclusão inconclusiva · nenhuma decisão financeira automática.";
}catch(e){fail(g)}}
org.addEventListener("change",list);tx.addEventListener("change",detail);el("refresh").addEventListener("click",list);list();
})();
