"use strict";
(()=>{
const $=id=>document.getElementById(id);
const form=$("lex-form");if(!form)return;
const norm=s=>String(s??"").normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().replace(/ς/g,"σ");
const base="data/lexicon/";
let indexPromise,selected=null,request=0,hits=[],shown=0,contexts=[],visible=0;
const cache=new Map();
function get(path){
 if(!cache.has(path))cache.set(path,fetch(base+path).then(r=>{if(!r.ok)throw Error("HTTP "+r.status);return r.json();}).catch(e=>{cache.delete(path);throw e;}));
 return cache.get(path);
}
function node(tag,text,parent){const n=document.createElement(tag);n.textContent=text;parent.append(n);return n;}
function button(text,parent,fn){const b=node("button",text,parent);b.type="button";b.onclick=fn;return b;}
function index(){return indexPromise??=(get("index.json").then(rows=>{if(rows.length!==5535)throw Error("Unexpected lexicon size");return rows;}).catch(e=>{indexPromise=null;throw e;}));}
function plainArticle(s){
 // Source markup is never inserted as executable HTML.
 return String(s).replace(/<br\s*\/?\s*>/gi,"\n").replace(/<[^>]*>/g,"");
}
function renderHits(){
 for(const row of hits.slice(shown,shown+40)){
  const li=node("li","",$("lex-results"));
  const b=button(row.lemma+" · "+row.morph_pos.replaceAll("_"," "),li,()=>open(row.id,true));
  b.dataset.lexId=row.id;b.lang="grc";
  if(row.step_gloss)node("small",row.step_gloss,li);
  node("small",row.count.toLocaleString("en")+" occurrences",li);
 }
 shown=Math.min(shown+40,hits.length);$("lex-more").hidden=shown>=hits.length;
}
async function search(){
 try{
 const rows=await index(),q=norm($("lex-query").value.trim()),field=$("lex-field").value,exact=$("lex-exact").checked;
 const matches=x=>exact?norm(x)===q:norm(x).includes(q);
 hits=rows.filter(r=>!q||(field==="form"?r.forms.some(matches):field==="strongs"?String(r.strongs??"").split(/\s+/).some(x=>matches(x)||matches("G"+x)||matches("G"+x.padStart(4,"0"))):matches(r[field])));
 hits.sort((a,b)=>a.lemma.localeCompare(b.lemma,"el")||a.morph_pos.localeCompare(b.morph_pos));
 shown=0;$("lex-results").replaceChildren();$("lex-status").textContent=hits.length.toLocaleString("en")+" lexical entries";renderHits();
 const u=new URL(location.href);u.searchParams.set("lex-q",$("lex-query").value);u.searchParams.set("lex-field",field);u.searchParams.set("lex-exact",exact?"1":"0");u.hash="lexicon";history.replaceState(null,"",u);
 }catch(e){$("lex-status").textContent="Lexicon unavailable: "+e.message;}
}
function renderContexts(){
 const target=$("lex-content");
 for(const c of contexts.slice(visible,visible+30)){
 const p=node("p","",target),ref=c.ref;
 const a=node("a",ref[0].replaceAll("_"," ")+" "+ref[1]+":"+ref[2],p);
 a.href="?book="+encodeURIComponent(ref[0])+"&chapter="+ref[1]+"&verse="+ref[2]+"#v-"+ref[2];a.title="Open corresponding Faithlife verse";
 const line=node("span","",p);line.className="lex-context";line.lang="grc";
 for(const [id,w] of c.words){node(id===c.slot?"mark":"span",w+" ",line);}
 }
 visible=Math.min(visible+30,contexts.length);
 const old=$("lex-context-more");if(old)old.remove();
 if(visible<contexts.length){const b=button("More occurrences",target,renderContexts);b.id="lex-context-more";}
}
async function tab(which){
 const id=selected?.id,epoch=++request;if(!id)return;
 const target=$("lex-content");target.replaceChildren();
 for(const b of document.querySelectorAll("[data-lex-tab]"))b.setAttribute("aria-pressed",String(b.dataset.lexTab===which));
 if(which==="definition"){
  if(selected.step_definition){const p=node("div",plainArticle(selected.step_definition),target);p.className="lex-definition";}
  else node("p","No dictionary article available.",target);
 }else if(which==="forms"){
  const list=node("ul","",target);for(const [w,n] of selected.forms){node("li",w+" · "+n,list);}
 }else{
  try{const rows=await get("contexts/"+id+".json");if(epoch!==request)return;contexts=rows;visible=0;renderContexts();}
  catch(e){if(epoch===request)node("p","Concordance unavailable: "+e.message,target);}
 }
}
async function open(id,scroll=false){
 const epoch=++request;selected=null;$("lex-detail").hidden=false;$("lex-content").replaceChildren();$("lex-heading").textContent="Loading entry…";
 try{
 const entry=await get("entries/"+id+".json");if(epoch!==request)return;selected=entry;
 $("lex-heading").textContent=entry.lemma;
 $("lex-meta").textContent=[entry.lemma_translit,entry.morph_pos.replaceAll("_"," "),entry.strongs&&"Strong "+entry.strongs,entry.gk&&"GK "+entry.gk,entry.count+" occurrences"].filter(Boolean).join(" · ");
 $("lex-gloss").textContent=entry.step_gloss??"";
 $("lex-dictform").textContent=entry.lemma_dictform??"";
 $("lex-match").textContent=entry.step_match?entry.step_match.replaceAll("_"," "):"";
 const u=new URL(location.href);u.searchParams.set("lex",id);u.searchParams.delete("lex-pos");u.hash="lexicon";history.replaceState(null,"",u);
 await tab("definition");if(scroll&&matchMedia("(max-width:680px)").matches)$("lex-heading").scrollIntoView({block:"start"});
 }catch(e){if(epoch===request)$("lex-heading").textContent="Entry unavailable: "+e.message;}
}
form.addEventListener("submit",e=>{e.preventDefault();search();});
$("lex-more").onclick=renderHits;
for(const b of document.querySelectorAll("[data-lex-tab]"))b.onclick=()=>tab(b.dataset.lexTab);
const p=new URLSearchParams(location.search);
if(p.has("lex-q")){$("lex-query").value=p.get("lex-q");$("lex-field").value=p.get("lex-field")||"lemma";$("lex-exact").checked=p.get("lex-exact")==="1";search();}
if(/^\d+$/.test(p.get("lex")||""))open(p.get("lex"));
else if(p.has("lex-pos")&&p.has("lex-q"))index().then(rows=>{const found=rows.find(r=>r.lemma===p.get("lex-q")&&r.morph_pos===p.get("lex-pos"));if(found)open(found.id);}).catch(e=>{$("lex-status").textContent=e.message;});
})();
