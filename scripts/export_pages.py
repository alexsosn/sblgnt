"""Export only the independently audited CC BY 4.0 official text layer."""
import argparse
import hashlib
import json
from pathlib import Path
from tf.fabric import Fabric
from scripts.audit_faithlife_text_tf import audit_faithlife_tf
from scripts.compare_faithlife_refs import FAITHLIFE_COMMIT

def export(source, tf, output):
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

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("source","tf","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    export(a.source,a.tf,a.output)
