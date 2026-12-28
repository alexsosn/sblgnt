"""Native slot-preserving lexical features for the pinned MorphGNT TF base."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import unicodedata as ud
from tf.fabric import Fabric
from scripts.build_base_tf import strip_volatile_tf_timestamps

def alphabet_key(s):
    return "".join(c for c in ud.normalize("NFD",s.casefold()) if not ud.combining(c))

# Accent-insensitive scholarly search transliteration, not phonetic Greek.
# Preserve vowel length distinctions eta/omega and rough breathing.
ROMAN = dict(zip("αβγδεζηθικλμνξοπρστυφχψω",(
    "a","b","g","d","e","z","ē","th","i","k","l","m","n","x","o","p","r","s","t","y","ph","ch","ps","ō")))
def transliterate(s):
    clusters=[]
    for c in ud.normalize("NFD",s.casefold()):
        if ud.combining(c) and clusters:
            clusters[-1]+=c
        else:
            clusters.append(c)
    result=[]
    for i,cluster in enumerate(clusters):
        c=cluster[0]
        if c.isalpha() and c not in ROMAN:
            raise ValueError(f"Unmapped letter {c!r} in {s!r}")
        v=ROMAN.get(c,c)
        if c=="γ" and i+1<len(clusters) and clusters[i+1][0] in "γκξχ":
            v="n"
        if c=="υ" and i and clusters[i-1][0] in "αεοη" and "\u0308" not in cluster:
            v="u"
        if "\u0314" in cluster:
            if c=="ρ": v+="h"
            elif i==1 and clusters[0][0] in "αεοη" and c in "ιυ" and "\u0308" not in cluster:
                result.insert(0,"h")
            else: v="h"+v
        if "\u0345" in cluster: v+="i"
        result.append(v)
    return "".join(result)

assert transliterate("ἄνθρωπος")=="anthrōpos"
assert transliterate("εὑρίσκω")=="heuriskō"
assert transliterate("ἄγγελος")=="angelos"
assert transliterate("ῥῆμα")=="rhēma"

# BHSA-inspired aliases, not an assertion of cross-language grammatical identity.
# Greek tense categories retain their distinctions; no Hebrew stem equivalents.
ALIASES = {
    "sp": ("morph_pos", {"adjective":"adjv","conjunction":"conj","adverb":"advb",
        "interjection":"intj","noun":"subs","preposition":"prep","verb":"verb",
        "definite_article":"art","demonstrative_pronoun":"prde",
        "interrogative_indefinite_pronoun":None,"personal_pronoun":"prps",
        "relative_pronoun":None,"particle":None}),
    "gn": ("morph_gender", {"masculine":"m","feminine":"f","neuter":"n"}),
    "nu": ("morph_number", {"singular":"sg","plural":"pl"}),
    "ps": ("morph_person", {"first":"p1","second":"p2","third":"p3"}),
    "vt": ("morph_tense", {"present":"pres","imperfect":"impf","future":"fut",
        "aorist":"aor","perfect":"perf","pluperfect":"plup"}),
    "case": ("morph_case", {"nominative":"nom","genitive":"gen","dative":"dat",
        "accusative":"acc","vocative":"voc"}),
    "mood": ("morph_mood", None),
    "voice": ("morph_voice", None),
    "degree": ("morph_degree", None),
}

def build_lex_graph(base, overlay, output):
    """Extend the graph without renumbering any existing node."""
    from collections import defaultdict
    a=Fabric(locations=[str(base),str(overlay)],silent="deep").loadAll()
    assert a
    nf={f:dict(a.Fs(f).items()) for f in a.Fall()}
    ef={}
    md={}
    for f in a.Fall():
        md[f]=dict(a.TF.features[f].metaData)
    for f in a.Eall():
        if f=="oslots":
            ef[f]={n:set(a.E.oslots.s(n)) for n in range(a.F.otype.maxSlot+1,a.F.otype.maxNode+1)}
        else:
            ef[f]=dict(a.Es(f).items())
        md[f]=dict(a.TF.features[f].metaData)
    md["otext"]=dict(a.TF.features["otext"].metaData)
    groups=defaultdict(set)
    for n in a.F.otype.s("word"):
        groups[a.F.lemma.v(n),a.F.morph_pos.v(n)].add(n)
    oldmax=a.F.otype.maxNode
    links={}
    for i,((lemma,pos),words) in enumerate(sorted(groups.items()),oldmax+1):
        nf["otype"][i]="lex"
        ef["oslots"][i]=words
        for f,v in {"lemma":lemma,"lex_utf8":lemma,"morph_pos":pos,
                    "lemma_translit":transliterate(lemma),"lemma_search_key":alphabet_key(lemma),
                    "lemma_freq":a.F.lemma_freq.v(min(words)),"dict_abc_order":a.F.dict_abc_order.v(min(words)),
                    "languageISO":"grc"}.items():
            nf[f][i]=v
        nf.setdefault("lex_freq",{})[i]=len(words)
        for n in words:
            links[n]={i}
    ef["lexeme"]=links
    md["lexeme"]={"valueType":"int","edgeValues":False,"description":"Word to exact source lemma and POS group"}
    md["lex_freq"]={"valueType":"int","description":"Frequency of exact lemma and source POS combination"}
    md[""]={"source":"MorphGNT SBLGNT v6.12","license":"CC BY-SA 3.0"}
    output.mkdir(parents=True,exist_ok=False)
    assert Fabric(locations=str(output),silent="deep").save(nodeFeatures=nf,edgeFeatures=ef,metaData=md)
    strip_volatile_tf_timestamps(output)
    b=Fabric(locations=str(output),silent="deep").loadAll()
    assert b and b.F.otype.maxSlot==a.F.otype.maxSlot
    for f in a.Fall():
        assert {n:v for n,v in b.Fs(f).items() if n<=oldmax}==dict(a.Fs(f).items()),f
    for n in range(a.F.otype.maxSlot+1,oldmax+1):
        assert tuple(a.E.oslots.s(n))==tuple(b.E.oslots.s(n)),n
    assert len(b.F.otype.s("lex"))==len(groups)
    assert sum(b.F.lex_freq.v(n) for n in b.F.otype.s("lex"))==a.F.otype.maxSlot
    for n in a.F.otype.s("word"):
        lex,=b.E.lexeme.f(n)
        assert b.F.lemma.v(lex)==a.F.lemma.v(n)
        assert b.F.morph_pos.v(lex)==a.F.morph_pos.v(n)
        assert n in b.E.oslots.s(lex)
    print("Lex graph:",len(groups),"lemma/POS nodes; all existing node IDs preserved")

def build(base,output):
    api=Fabric(locations=str(base),silent="deep").load("lemma word "+" ".join(sorted({source for source,_ in ALIASES.values()})))
    assert api and api.F.otype.maxSlot==137554
    slots=api.F.otype.s("word")
    assert len(slots)==137554
    lemmas={n:api.F.lemma.v(n) for n in slots}
    assert all(lemmas.values())
    counts=Counter(lemmas.values())
    order={l:i for i,l in enumerate(sorted(counts,key=lambda s:(alphabet_key(s),s)),1)}
    features={"lemma_freq":{n:counts[l] for n,l in lemmas.items()},
              "dict_abc_order":{n:order[l] for n,l in lemmas.items()},
              "lemma_search_key":{n:alphabet_key(l) for n,l in lemmas.items()}}
    features.update({"lex_utf8":lemmas,"g_word_utf8":{n:api.F.word.v(n) for n in slots},
                     "languageISO":{n:"grc" for n in slots}})
    features["lemma_translit"]={n:transliterate(l) for n,l in lemmas.items()}
    features["translit"]={n:transliterate(api.F.word.v(n)) for n in slots}
    for name,(source,mapping) in ALIASES.items():
        values={}
        for n in slots:
            raw=api.Fs(source).v(n)
            if raw is None: continue
            value=raw if mapping is None else mapping[raw]
            if value is not None: values[n]=value
        features[name]=values
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(base.glob("*.tf")) if p.is_file()}
    metadata={"":{"source":"MorphGNT SBLGNT v6.12","license":"CC BY-SA 3.0","baseFingerprint":hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()},
      "lemma_freq":{"valueType":"int","description":"Frequency of exact source lemma across all base slots"},
      "dict_abc_order":{"valueType":"int","description":"Deterministic one-based Greek alphabetic lemma rank, accent-insensitive primary key; not legacy manual rank"},
      "lemma_search_key":{"valueType":"str","description":"Casefolded accent-insensitive Greek lookup key; source lemma unchanged"}}
    for name in features:
        if name not in metadata:
            metadata[name]={"valueType":"str","description":"BHSA-inspired source-local alias; original MorphGNT annotation retained; Greek-specific categories are extensions"}
    for name in ("lemma_translit","translit"):
        metadata[name]={"valueType":"str","description":"Accent-insensitive scholarly search romanization v1; eta/omega, rough breathing and iota subscript retained; not phonetic or reversible"}
    output.mkdir(parents=True,exist_ok=False)
    assert Fabric(locations=str(output),silent="deep").save(nodeFeatures=features,metaData=metadata)
    strip_volatile_tf_timestamps(output)
    loaded=Fabric(locations=[str(base),str(output)],silent="deep").load("lemma "+" ".join(features))
    assert loaded
    for name,values in features.items():
        assert dict(loaded.Fs(name).items())==values,name
    assert sum(counts.values())==len(slots)
    assert sum(1 for n in slots if loaded.F.lemma_freq.v(n)==1)==sum(v==1 for v in counts.values())
    (output/"manifest.json").write_text(json.dumps({"base_sha256":hashes,"slots":len(slots),"lemmas":len(counts),"features":{name:len(values) for name,values in features.items()},"alias_rules":ALIASES},indent=2))
    print("Lexical core:",len(slots),"slots;",len(counts),"distinct exact lemmas;",len(features),"native features")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,default=Path("tf/morphgnt-v6.12"))
    p.add_argument("--output",type=Path,default=Path("local/lexical-core"))
    p.add_argument("--lex-graph",type=Path,help="Optional complete graph with appended lex nodes")
    a=p.parse_args()
    build(a.base,a.output)
    if a.lex_graph is not None:
        build_lex_graph(a.base,a.output,a.lex_graph)
