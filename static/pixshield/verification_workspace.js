(()=>{"use strict";
const el=k=>document.getElementById("v-"+k),org=el("org"),tx=el("tx"),ev=el("evidence");
if(!org)return;
let generation=0;
const panels=["sources","plan","corroboration","exclusions"];
const base=()=>"/api/organizations/"+encodeURIComponent(org.value)+"/";
const txbase=()=>base()+"commercial-transactions/"+encodeURIComponent(tx.value)+"/";
const labels={confirm:"Confirma",contradict:"Contradiz",unknown:"Desconhece",registered:"Cadastrada",revoked:"Revogada",match:"Hash correspondente",mismatch:"Hash divergente",unsealed:"Sem selo",aligned_confirmations:"Confirmações alinhadas",aligned_contradictions:"Contradições alinhadas",conflicting:"Divergência",incomplete:"Incompleto",insufficient:"Insuficiente",foreign_source:"Fonte externa à organização",revoked_source:"Fonte revogada",scope_conflict:"Escopo incompatível",integrity_conflict:"Conflito de integridade",invalid_signature:"Assinatura inválida"};
const label=k=>labels[k]||String(k);
function line(panel,value){const p=document.createElement("p");p.textContent=value;el(panel).append(p)}
function clear(){el("results").hidden=true;panels.forEach(k=>el(k).replaceChildren())}
function reset(select){select.replaceChildren();select.disabled=true}
function option(select,value,text){const o=document.createElement("option");o.value=value;o.textContent=text;select.append(o)}
async function get(url){const r=await fetch(url,{credentials:"same-origin",cache:"no-store"});if(!r.ok)throw Error("HTTP "+r.status);return r.json()}
function fail(g){if(g===generation){clear();el("status").textContent="Consulta indisponível. Nenhum resultado parcial exibido."}}
async function list(){const g=++generation;clear();reset(tx);reset(ev);el("status").textContent="Carregando transações…";try{const d=await get(base()+"commercial-transactions/");if(g!==generation)return;for(const t of d.transactions)option(tx,t.id,t.reference);tx.disabled=!tx.options.length;if(tx.disabled){el("status").textContent="Nenhuma transação registrada.";return}await evidence()}catch(e){fail(g)}}
async function evidence(){const g=++generation;clear();reset(ev);el("status").textContent="Carregando evidências…";try{const d=await get(txbase()+"verification-plan/");if(g!==generation)return;for(const p of d.plans)option(ev,p.evidence_id,p.kind+" · "+p.evidence_id);ev.disabled=!ev.options.length;if(ev.disabled){el("status").textContent="Nenhuma evidência registrada.";return}await detail()}catch(e){fail(g)}}
async function detail(){const g=++generation;clear();if(!ev.value)return;el("status").textContent="Revalidando atestações…";try{const [s,p,c]=await Promise.all([get(base()+"verification-sources/"),get(txbase()+"verification-plan/"),get(txbase()+"evidence/"+encodeURIComponent(ev.value)+"/corroboration/")]);if(g!==generation)return;const plan=p.plans.find(x=>x.evidence_id===ev.value);if(!plan||c.evidence_id!==ev.value)throw Error("Inconsistent selection");
for(const source of s.sources)line("sources",source.reference+" · "+source.source_type+" · "+label(source.status)+" · identidade não verificada");
if(!s.sources.length)line("sources","Nenhuma fonte cadastrada.");
line("plan","Integridade: "+label(plan.integrity));line("plan","Fontes candidatas: "+(plan.candidate_source_types.join(", ")||"Nenhuma"));line("plan","Verificações necessárias: "+plan.required_checks.join(", "));
line("corroboration","Padrão: "+label(c.pattern));line("corroboration","Grupos de chaves: "+c.valid_key_groups);line("corroboration","Fontes registradas com atestações válidas: "+c.registered_sources);line("corroboration","Grupos com chave compartilhada: "+c.shared_key_groups);for(const [k,v] of Object.entries(c.positions))line("corroboration",label(k)+": "+v);line("corroboration","Grupos contraditórios: "+c.conflicting_key_groups);
for(const [k,v] of Object.entries(c.excluded))line("exclusions",label(k)+": "+v);
if(!Object.keys(c.excluded).length)line("exclusions","Nenhuma exclusão na amostra consultada.");
if(s.truncated||p.truncated||c.truncated)line("exclusions","Amostra truncada; resultados incompletos.");
line("exclusions","Independência institucional não comprovada. Consultas não constituem snapshot atômico.");
el("results").hidden=false;el("status").textContent="Conclusão inconclusiva · nenhuma decisão financeira automática.";
}catch(e){fail(g)}}
org.addEventListener("change",list);tx.addEventListener("change",evidence);ev.addEventListener("change",detail);el("refresh").addEventListener("click",list);list();
})();
