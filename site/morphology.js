"use strict";
(() => {
const $=id=>document.getElementById(id);
const form=$("morph-form");
if(!form)return;
const fields=["pos","case","gender","number","person","tense","voice","mood","degree"];
const norm=s=>String(s??"").normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().replace(/ς/g,"σ");
let corpus=null,pending=null,hits=[],shown=0;
function node(tag,text,parent){const n=document.createElement(tag);n.textContent=text;parent.append(n);return n;}
async function load(){
 if(corpus)return corpus;
 if(pending)return pending;
 $("morph-status").textContent="Loading MorphGNT annotations…";
 pending=(async()=>{
  const r=await fetch("data/morphgnt.json");if(!r.ok)throw Error("HTTP "+r.status);
  const rows=await r.json();
  if(rows.length!==7927||rows.reduce((n,v)=>n+v.words.length,0)!==137554)throw Error("Unexpected data size");
  corpus=rows;
  for(const field of fields){
   const values=new Set();
   for(const v of rows)for(const w of v.words)if(w["morph_"+field])values.add(w["morph_"+field]);
   const sel=$("m-"+field);
   for(const value of [...values].sort())sel.add(new Option(value.replaceAll("_"," "),value));
  }
  $("morph-status").textContent="MorphGNT v6.12 · 137,554 annotated tokens";
  return corpus;
 })();
 try{return await pending;}catch(e){pending=null;throw e;}
}
function inspect(w,v){
 const panel=$("morph-detail");panel.replaceChildren();
 node("strong",w.word+" · "+w.lemma,panel);
 const dl=node("dl","",panel);
 for(const f of fields)if(w["morph_"+f]){
 node("dt",f,dl);node("dd",w["morph_"+f].replaceAll("_"," "),dl);}
 const b=node("button","Find all occurrences of this lemma",panel);b.type="button";
 b.onclick=()=>{form.reset();$("m-lemma").value=w.lemma;search();};
 const link=node("a","Open dictionary entry",panel);
 link.href="?lex-q="+encodeURIComponent(w.lemma)+"&lex-field=lemma&lex-exact=1&lex-pos="+encodeURIComponent(w.morph_pos)+"#lexicon";
}
function render(){
 for(const hit of hits.slice(shown,shown+40)){
  const {v,i}=hit;const li=node("li","",$("morph-results"));
  const label=v.book.replaceAll("_"," ")+" "+v.chapter+":"+v.verse;
  const a=node("a",label,li);a.href="?book="+encodeURIComponent(v.book)+"&chapter="+v.chapter+"&verse="+v.verse+"#v-"+v.verse;
  a.title="Open corresponding verse in Faithlife edition";
  const p=node("p","",li);p.lang="grc";
  v.words.forEach((w,j)=>{const b=node("button",w.text??w.word,p);b.type="button";b.className="morph-token"+(i===j?" match":"");b.onclick=()=>inspect(w,v);});
 }
 shown=Math.min(shown+40,hits.length);
 $("morph-more").hidden=shown>=hits.length;
}
async function search(){
 try{
 await load();
 const lemma=norm($("m-lemma").value.trim()),surface=norm($("m-surface").value.trim());
 const filters=fields.map(f=>[f,$("m-"+f).value]).filter(x=>x[1]);
 const url=new URL(location.href);
 for(const key of ["lemma","surface",...fields]){
  const value=$("m-"+key).value.trim();
  if(value)url.searchParams.set("m-"+key,value);else url.searchParams.delete("m-"+key);
 }
 url.hash="morphology";history.replaceState(null,"",url);
 hits=[];shown=0;$("morph-results").replaceChildren();
 if(!lemma&&!surface&&!filters.length){$("morph-status").textContent="Specify a lemma, word form or grammatical category."; $("morph-more").hidden=true;return;}
 for(const v of corpus)v.words.forEach((w,i)=>{
 if((!lemma||norm(w.lemma)===lemma)&&(!surface||norm(w.word)===surface)&&filters.every(([f,value])=>w["morph_"+f]===value))hits.push({v,i});
 });
 $("morph-status").textContent=hits.length.toLocaleString("en")+" matching tokens · "+new Set(hits.map(h=>h.v)).size.toLocaleString("en")+" verses";
 render();
 }catch(e){$("morph-status").textContent="Morphology unavailable: "+e.message;}
}
$("morph-load").onclick=async()=>{try{await load();$("morph-load").hidden=true;}catch(e){$("morph-status").textContent=e.message;}};
form.addEventListener("submit",e=>{e.preventDefault();search();});
$("morph-more").onclick=render;
const params=new URLSearchParams(location.search);
if(["lemma","surface",...fields].some(k=>params.has("m-"+k))){
 load().then(()=>{
  for(const key of ["lemma","surface",...fields])$("m-"+key).value=params.get("m-"+key)||"";
  $("morph-load").hidden=true;search();
 }).catch(e=>{$("morph-status").textContent=e.message;});
}

})();
