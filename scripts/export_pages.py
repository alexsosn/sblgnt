"""Export separately licensed official text and optional MorphGNT annotations."""
import argparse
import hashlib
import json
from pathlib import Path
from tf.fabric import Fabric
from scripts.audit_faithlife_text_tf import audit_faithlife_tf
from scripts.compare_faithlife_refs import FAITHLIFE_COMMIT

def export(source, tf, output, morph_tf=None):
    audit = audit_faithlife_tf(source, tf)
    api = Fabric(locations=str(tf)).load("book chapter verse source_text")
    assert api
    rows = []
    for n in api.F.otype.s("verse"):
        book, chapter, verse = api.T.sectionFromNode(n)
        rows.append(dict(book=book, chapter=chapter, verse=verse,
                         text=api.F.source_text.v(n)))
    assert len(rows)==7939
    output.mkdir(parents=True, exist_ok=False)
    data = (json.dumps(rows,ensure_ascii=False,separators=(",",":"))+"\n").encode()
    (output/"verses.json").write_bytes(data)
    manifest = dict(source="https://github.com/Faithlife/SBLGNT",
                    revision=FAITHLIFE_COMMIT, license="CC-BY-4.0",
                    license_url="https://creativecommons.org/licenses/by/4.0/",
                    copyright="Copyright 2010 Society of Biblical Literature and Logos Bible Software",
                    editor="Michael W. Holmes",
                    changes="Text-Fabric conversion and verse JSON export; original verse text excluding trailing ASCII padding",
                    audit=audit, sha256=hashlib.sha256(data).hexdigest())
    (output/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Validated Pages export:",len(rows),"verses")
    if morph_tf is not None:
        from scripts.stage_base_release import scan_candidate_tf
        from scripts.release_rights import evaluate_release, load_release_manifest
        if not evaluate_release(load_release_manifest(), "morphgnt-base-v6.12")["distribution_allowed"]:
            raise ValueError("MorphGNT publication not approved")
        inventory = scan_candidate_tf(morph_tf)
        a = Fabric(locations=str(morph_tf)).loadAll()
        if not a:
            raise RuntimeError("MorphGNT load failed")
        fields = ["text","word","lemma","morph_pos","morph_case","morph_gender","morph_number","morph_person","morph_tense","morph_voice","morph_mood","morph_degree"]
        records = []
        for v in a.F.otype.s("verse"):
            b,ch,vs = a.T.sectionFromNode(v)
            words = [{f:a.Fs(f).v(w) for f in fields if a.Fs(f).v(w) is not None} for w in a.L.d(v,otype="word")]
            records.append(dict(book=b,chapter=ch,verse=vs,words=words))
        if len(records)!=7927 or sum(len(v["words"]) for v in records)!=137554:
            raise ValueError("Unexpected MorphGNT corpus size")
        data=(json.dumps(records,ensure_ascii=False,separators=(",",":"))+"\n").encode()
        (output/"morphgnt.json").write_bytes(data)
        (output/"morphgnt-manifest.json").write_text(json.dumps(dict(source="https://github.com/morphgnt/sblgnt", revision="aaed91e57c8e4a8dc9a2383e129ca5e75fe6393d", license="CC-BY-SA-3.0", text_license="CC-BY-4.0", attribution="James K. Tauber (ed.), MorphGNT SBLGNT v6.12, DOI 10.5281/zenodo.376200; SBL Greek New Testament, Michael W. Holmes (ed.), copyright 2010 SBL and Logos", changes="TF conversion and decoded morphology exported as independent verse records; no token alignment to Faithlife edition", sha256=hashlib.sha256(data).hexdigest(), tf_inventory=inventory),indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("source","tf","output"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--morph-tf",type=Path)
    a=p.parse_args()
    export(a.source,a.tf,a.output,a.morph_tf)
