"""STEPBible TBESG lemma-level candidates, not contextual disambiguation."""
import argparse,hashlib,json,re,unicodedata
from collections import defaultdict
from pathlib import Path
from tf.fabric import Fabric
from scripts.build_base_tf import strip_volatile_tf_timestamps
REV="5de0a47f35f0fc13dfe1430d104e5db8a4285f9c"
SOURCE="https://github.com/STEPBible/STEPBible-Data"
def key(s):
    return "".join(c for c in unicodedata.normalize("NFD",s.casefold()) if not unicodedata.combining(c))
# Reviewed against pinned TBESG rows and Tauber Strong mappings.
# These are dictionary-entry candidates, never replacement source lemmas.
REVIEWED_ALIASES = [["ἀποκρίνομαι",611,"ἀποκρίνω"],["οὕτω(ς)",3779,"οὕτως"],["πορεύομαι",4198,"πορεύω"],["ἀποθνῄσκω",599,"ἀποθνήσκω"],["φοβέομαι",5399,"φοβέω"],["ἀπόλλυμι",622,"ἀπολλύω"],["εὐαγγελίζω",2097,"εὐαγγελίζομαι"],["Ἡρῴδης",2264,"Ἡρώδης"],["δείκνυμι",1166,"δεικνύω"],["ἐκπορεύομαι",1607,"ἐκπορεύω"],["ἔξεστι(ν)",1832,"ἔξεστι"],["προσκαλέομαι",4341,"προσκαλέω"],["Μαριάμ",3137,"Μαρία"],["ὀμνύω",3660,"ὄμνυμι"],["Ἕλλην",1672,"Ἕλλην=Ἕλλην"],["μιμνῄσκομαι",3403,"μιμνήσκω"],["χαρίζομαι",5483,"χαρίζω"],["τεσσεράκοντα",5062,"τεσσαράκοντα"],["ἐκλέγομαι",1586,"ἐκλέγω"],["ἕνεκεν",1752,"ἕνεκα"]]
REVIEWED_ALIASES += [["ἐπιλαμβάνομαι",1949,"ἐπιλαμβάνω"],["εἰσπορεύομαι",1531,"εἰσπορεύω"],["κοιμάομαι",2837,"κοιμάω"],["μέχρι(ς)",3360,"μέχρι"],["χρυσοῦς",5552,"χρύσεος"],["ἑκατοντάρχης",1543,"ἑκατόνταρχος"],["Καφαρναούμ",2584,"Καπερναούμ"],["γεύομαι",1089,"γεύω"],["ἀνέχομαι",430,"ἀνέχω"],["ἐπαγγέλλομαι",1861,"ἐπαγγέλλω"],["πετεινόν",4071,"πετεινός"],["ἀμφότεροι",297,"ἀμφότερος"],["ἀφίσταμαι",868,"ἀφίστημι"],["ἐντέλλομαι",1781,"ἐντέλλω"],["διαλέγομαι",1256,"διαλέγω"],["ἐκπλήσσομαι",1605,"ἐκπλήσσω"],["κολλάομαι",2853,"κολλάω"],["προσλαμβάνομαι",4355,"προσλαμβάνω"],["εἴκοσι(ν)",1501,"εἴκοσι"],["ζῳοποιέω",2227,"ζωοποιέω"]]
ALIAS_INDEX={(key(lemma),number):key(head) for lemma,number,head in REVIEWED_ALIASES}
def build(base,mappings,source,output):
    rows=[]
    by_number=defaultdict(list)
    by_head=defaultdict(list)
    for line in source.read_text(encoding="utf-8-sig").splitlines():
        p=line.split("\t")
        if not re.fullmatch(r"G\d{4,5}",p[0]):continue
        if len(p)<8:raise ValueError(f"Malformed lexical row: {p[0]}")
        row=tuple(p[:8])
        if not row[3]:continue
        i=len(rows)
        rows.append(row)
        by_number[int(row[0][1:])].append(i)
        for head in re.split(r"[,/]",row[3]):
            by_head[key(head.strip())].append(i)
    assert len(rows)>5000
    a=Fabric(locations=[str(base),str(mappings)],silent="deep").load("lemma strongs morph_pos")
    assert a and a.F.otype.maxSlot==137554
    features={f:{} for f in ("step_gloss","step_ids","step_match","step_definition","step_entry_refs")}
    missing=set()
    diagnostics=[]
    pos_types={"adjective":{"A"},"adverb":{"ADV"},"noun":{"N"},"verb":{"V"},"preposition":{"PREP"},"conjunction":{"CONJ","COND"},"definite_article":{"ART"},"interjection":{"INTJ"},"personal_pronoun":{"PERP","REFP","POSP"},"relative_pronoun":{"RELP"},"demonstrative_pronoun":{"DEMP"},"interrogative_indefinite_pronoun":{"INTG","IMPP"},"particle":{"PART","NEG"}}
    for lex in a.F.otype.s("lex"):
        lemma=a.F.lemma.v(lex)
        nums=[int(s) for s in (a.F.strongs.v(lex) or "").split() if s.isdigit()]
        numbered={i for n in nums for i in by_number[n]}
        spelled=set(by_head.get(key(lemma),()))
        matches=numbered & spelled
        status="number_and_head"
        if not matches:
            matches=spelled
            status="head_only_candidate"
        if not matches:
            matches={i for i in numbered for number in nums
                     if int(rows[i][0][1:])==number
                     and (key(lemma),number) in ALIAS_INDEX
                     and ALIAS_INDEX[key(lemma),number] in
                         {key(h.strip()) for h in re.split(r"[,/]",rows[i][3])}}
            status="reviewed_number_alias"
        if not matches:
            missing.add(lemma)
            diagnostics.append({"lemma":lemma,"pos":a.F.morph_pos.v(lex),"frequency":len(a.E.oslots.s(lex)),"strongs":nums,"number_candidates":[{"head":rows[i][3],"morph":rows[i][5],"gloss":rows[i][6]} for i in sorted(numbered)]})
            continue
        pos=a.F.morph_pos.v(lex)
        compatible={i for i in matches if rows[i][5].split(":")[-1].split("-")[0].upper() in pos_types.get(pos,set())}
        if compatible:
            matches=compatible
            status += "_pos_supported"
        else:
            status += "_pos_unconfirmed"
        selected=[rows[i] for i in sorted(matches)]
        glosses=list(dict.fromkeys(r[6].strip() for r in selected if r[6].strip()))
        ids=list(dict.fromkeys(r[1].split()[0] for r in selected if r[1].strip()))
        # Full source articles are stored only on lexical nodes, not repeated on tokens.
        # Keep each candidate's source row identity and original article together.
        articles=[f"[TBESG row {i+1}; {rows[i][1]}] {rows[i][7]}" for i in sorted(matches) if rows[i][7].strip()]
        if articles:features["step_definition"][lex]="\n\n".join(articles)
        features["step_entry_refs"][lex]=" ".join(str(i+1) for i in sorted(matches))
        for n in (lex,*a.E.oslots.s(lex)):
            if glosses:features["step_gloss"][n]=" | ".join(glosses)
            if ids:features["step_ids"][n]=" ".join(ids)
            features["step_match"][n]=status
    md={"":{"source":SOURCE,"sourceRevision":REV,"license":"CC BY 4.0","attribution":"Tyndale House Cambridge and STEPBible.org"}}
    for f in features:md[f]={"valueType":"str","description":"Lemma-level TBESG candidates; not contextual sense assignments"}
    md["step_definition"]["description"]="Original TBESG article markup, grouped by source candidate; lex nodes only"
    md["step_entry_refs"]["description"]="One-based ordinal of parsed TBESG source records; lex nodes only"
    output.mkdir(parents=True,exist_ok=False)
    assert Fabric(locations=str(output),silent="deep").save(nodeFeatures=features,metaData=md)
    strip_volatile_tf_timestamps(output)
    b=Fabric(locations=[str(base),str(mappings),str(output)],silent="deep").load(" ".join(features))
    assert b
    for f,v in features.items():assert dict(b.Fs(f).items())==v
    report={"source":SOURCE,"revision":REV,"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"rows":len(rows),"coverage":{f:{"words":sum(n<=a.F.otype.maxSlot for n in v),"lex":sum(n>a.F.otype.maxSlot for n in v)} for f,v in features.items()},"match_status":dict(__import__("collections").Counter(features["step_match"].values())),"unmatched_lemmas":sorted(missing),"reviewed_aliases":REVIEWED_ALIASES}
    (output/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    diagnostics.sort(key=lambda d:(-d["frequency"],d["lemma"],d["pos"]))
    (output/"unmatched.json").write_text(json.dumps(diagnostics,ensure_ascii=False,indent=2))
    print("Most frequent unmatched:",json.dumps(diagnostics[:20],ensure_ascii=False))
    print(json.dumps({k:v for k,v in report.items() if k!="unmatched_lemmas"}))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("base","mappings","source","output"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    build(a.base,a.mappings,a.source,a.output)
