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

def build(base,output):
    api=Fabric(locations=str(base),silent="deep").load("lemma")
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
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(base.glob("*.tf")) if p.is_file()}
    metadata={"":{"source":"MorphGNT SBLGNT v6.12","license":"CC BY-SA 3.0","baseFingerprint":hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()},
      "lemma_freq":{"valueType":"int","description":"Frequency of exact source lemma across all base slots"},
      "dict_abc_order":{"valueType":"int","description":"Deterministic one-based Greek alphabetic lemma rank, accent-insensitive primary key; not legacy manual rank"},
      "lemma_search_key":{"valueType":"str","description":"Casefolded accent-insensitive Greek lookup key; source lemma unchanged"}}
    output.mkdir(parents=True,exist_ok=False)
    assert Fabric(locations=str(output),silent="deep").save(nodeFeatures=features,metaData=metadata)
    strip_volatile_tf_timestamps(output)
    loaded=Fabric(locations=[str(base),str(output)],silent="deep").load("lemma lemma_freq dict_abc_order lemma_search_key")
    assert loaded
    for name,values in features.items():
        assert dict(loaded.Fs(name).items())==values,name
    assert sum(counts.values())==len(slots)
    assert sum(1 for n in slots if loaded.F.lemma_freq.v(n)==1)==sum(v==1 for v in counts.values())
    (output/"manifest.json").write_text(json.dumps({"base_sha256":hashes,"slots":len(slots),"lemmas":len(counts),"features":list(features)},indent=2))
    print("Lexical core:",len(slots),"slots;",len(counts),"distinct exact lemmas;",len(features),"native features")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,default=Path("tf/morphgnt-v6.12"))
    p.add_argument("--output",type=Path,default=Path("local/lexical-core"))
    a=p.parse_args()
    build(a.base,a.output)
