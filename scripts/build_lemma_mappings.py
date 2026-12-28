"""Independent Tauber lemma mapping overlay. No inferred token-sense assignments."""
import argparse,hashlib,json,unicodedata
from pathlib import Path
import yaml
from tf.fabric import Fabric
from scripts.build_base_tf import strip_volatile_tf_timestamps
REV="255d130d2f4d16937cf02fc7336a23206e9f93ea"
URL=f"https://raw.githubusercontent.com/jtauber/greek-lemma-mappings/{REV}/lexemes.yaml"

def build(base,source,output):
    data=yaml.safe_load(source.read_text(encoding="utf-8"))
    index={}
    for lemma,record in data.items():
        key=unicodedata.normalize("NFC",lemma)
        if key in index and index[key]!=record:
            raise ValueError(f"Conflicting NFC keys: {lemma}")
        index[key]=record
    a=Fabric(locations=str(base),silent="deep").load("lemma")
    assert a and a.F.otype.maxSlot==137554
    fields={"lemma_dictform":"full-citation-form","strongs":"strongs","gk":"gk"}
    features={f:{} for f in fields}
    missing=set()
    for n in a.F.otype.s("word")+a.F.otype.s("lex"):
        lemma=a.F.lemma.v(n)
        record=index.get(unicodedata.normalize("NFC",lemma))
        if record is None:
            missing.add(lemma)
            continue
        for f,k in fields.items():
            candidates=record if isinstance(record,list) else [record]
            values=[]
            for candidate in candidates:
                if not isinstance(candidate,dict):raise ValueError((lemma,candidate))
                value=candidate.get(k)
                if value is None:continue
                for item in (value if isinstance(value,list) else [value]):
                    if not isinstance(item,(int,str)):raise ValueError((lemma,k,item))
                    if str(item) and str(item) not in values:values.append(str(item))
            if values:features[f][n]=(" " if f in ("strongs","gk") else " | ").join(values)
    md={"":{"source":URL,"sourceRevision":REV,"license":"CC BY-SA 4.0"}}
    for f,k in fields.items():
        md[f]={"valueType":"str","description":f"Tauber lemma-level {k}; exact NFC match, not contextual sense assignment"}
    output.mkdir(parents=True,exist_ok=False)
    assert Fabric(locations=str(output),silent="deep").save(nodeFeatures=features,metaData=md)
    strip_volatile_tf_timestamps(output)
    b=Fabric(locations=[str(base),str(output)],silent="deep").load(" ".join(fields))
    assert b
    for f,v in features.items():assert dict(b.Fs(f).items())==v
    report={"revision":REV,"source":URL,"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"base_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(base.glob("*.tf")) if p.is_file()},"coverage":{f:{"words":sum(n<=a.F.otype.maxSlot for n in v),"lex":sum(n>a.F.otype.maxSlot for n in v)} for f,v in features.items()},"unmatched_lemmas":sorted(missing)}
    (output/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps(report["coverage"]))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    build(a.base,a.source,a.output)
