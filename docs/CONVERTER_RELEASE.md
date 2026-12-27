# Converter-only software distribution

**Deliverable:** an allowlisted, reproducible source-code ZIP of the Python
converters, independent verification tools, local edition-specific TF app
profiles, documentation, the repository's software LICENSE and CITATION.cff, and the
source-only metadata registry. It does **not** contain MorphGNT/Faithlife
source checkouts, historical TF datasets, generated `.tf` features,
apparatus records, BibleOL dictionary exports, Excel notebooks or caches.

## Build and verify

Run from the repository root with Python 3.12:

```bash
python -m unittest discover -s tests -p 'test_package_converter*.py' -v
python -m scripts.package_converter --output /tmp/sblgnt-converter.zip
python -m scripts.package_converter --verify /tmp/sblgnt-converter.zip
```

`build_archive` will not overwrite an existing output or put the archive
within its input repository. The output includes `SOFTWARE_MANIFEST.json`,
with exact SHA-256 hashes and byte sizes for every included file.
The archive has deterministic ordering, fixed timestamps and file permissions.
The release CI builds it twice, compares the ZIP bytes, verifies its contents
against the checked-out code, then uploads only the software ZIP.

**Use the ZIP artifact from the converter-package CI job** if you need only software. Main-branch GitHub-generated source archives instead contain the two approved native datasets and the conversion software. They exclude historical tf/2022 and programs via export-ignore. Ordinary clones preserve historical files.

## Isolated software tag candidate

For a separate software-only tag, use the isolated staging procedure below. A normal main-branch tag is appropriate for the corpus release, which includes approved data.

From a reviewed source checkout, first create and verify the software ZIP as
above. Then create a **separate local, parentless Git commit and lightweight
tag** containing precisely those approved ZIP files plus
`SOFTWARE_MANIFEST.json` (no corpus, GitHub remote, or publication):

```bash
python -m release.stage_software_tag \
  --source-root . \
  --archive /tmp/sblgnt-converter.zip \
  --destination /tmp/sblgnt-software-tag-candidate \
  --tag converter-v0.1.0-rc1

python -m release.stage_software_tag \
  --source-root . \
  --archive /tmp/sblgnt-converter.zip \
  --destination /tmp/sblgnt-software-tag-candidate \
  --tag converter-v0.1.0-rc1 --verify-only

git -C /tmp/sblgnt-software-tag-candidate archive \
  --format=zip --output=/tmp/sblgnt-source-snapshot.zip converter-v0.1.0-rc1
```

The version here is **an example release-candidate label**, not a published
version. Staging requires `git` and an absent destination outside the source
checkout. It fails if the verified ZIP differs from the checked-out source,
the tag syntax is invalid, the commit has a parent, the source snapshot
contains anything outside the ZIP manifest, or bytes differ. The Git commit
uses a fixed author date solely for deterministic verification. It is a
**local unsigned lightweight tag**, not a software signature or proof of
third-party permissions.

The source tag snapshot is verified against the ZIP's exact approved file
bytes, but its container-level ZIP bytes need not match the deterministic
`sblgnt-converter.zip` release asset: Git and the software packager use
different archive metadata. For an eventual published software asset, attach
the **original verified ZIP**, never the corpus-bearing `main` snapshot.

## Publication compatibility gate

The default app now loads morphgnt-v6.12. Public source archives include the approved native editions. Historical 2022 users should explicitly pin commit 448be243aef64d3ee4465632ab881877be76266a or use a local clone. The public corpus release workflow checks rights, hashes, archive scope and a fresh clone app. The isolated software tag mechanism above remains optional, not a prerequisite for a normal corpus release. Do not publish a stable software release from an orphan software-only tree as the latest release of the corpus repository: TF's /releases/latest discovery and complete.zip fallback require corpus data (issue #60). For optional software-only prereleases use --prerelease and --verify-tag; the supported default tf.app.use now targets the corpus release. The pinned historical app remains a separate compatibility path.

## Run the converter

Extract the verified archive. Start Python in the extracted
`sblgnt-converter/` directory. Install the required public software
dependency (`text-fabric==13.1.0`) in your own Python environment.
Download or clone the original upstream *data* separately if you choose
to use them. Supply those paths to the commands; the software ZIP does not
retrieve, include or automatically redistribute source text.

For MorphGNT source-base conversion:

```bash
python -m pip install text-fabric==13.1.0
python -m scripts.build_base_tf \
  --source-dir /path/to/your/morphgnt-sblgnt-checkout \
  --source-commit aaed91e57c8e4a8dc9a2383e129ca5e75fe6393d \
  --output /path/to/private/new-tf-directory
```

The source checkout must match the **exact pinned commit**; the output
directory must be new and outside the checkout. For the Faithlife plaintext,
native XML-word and apparatus converters see the separate guides in this ZIP.

To run a native cross-edition search from the terminal, write a UTF-8
Text-Fabric Search template containing a canonical `verse` node and execute
`python -m scripts.query_unified_tf --tf-dir /tmp/sblgnt-unified --query-file query.tfq --limit 100`.
It prints only verse references and counts (no Greek or source notes) from
source-pinned local data. See [the unified search guide](UNIFIED_NATIVE_TF.md#search-from-the-terminal)
for a reproducible query and feature-loading options.

You may load locally generated TF with the four standalone profiles or the fifth unified advanced-app profile
(`scripts.local_tf_app`), query verses via `scripts.inspect_verse`,
or validate local candidates against original source checkouts. None of
those operations implies morphological or textual identity across editions.

## Release policy

- **Software-only archive:** publish after code review, deterministic archive
  verification, a verified software license, core tests and appropriate
  converter smoke tests. Upstream *corpus redistribution* permission is not
  a blocker because upstream corpus data are absent.
- **Generated/input corpus files:** not part of this release. A future
  request to bundle them is a separate data-publication decision, covered
  by `release/source_rights.json` and issue #16.
- **Existing Git-tracked legacy TF:** remains accessible for historical
  audits and the original remote 2022 app. Current `git archive` excludes both `tf/2022` and `programs/`; ordinary clones retain them. A source snapshot is **not** a substitute for the reviewed
  code-only ZIP. See #33 for the pending rights and compatibility migration.

The ZIP manifest proves byte-for-byte containment against the selected
software files. It does not by itself establish the license of any
third-party code copied into those files; keep normal code-dependency and
software-license review in the converter release process.

## Unified native Text-Fabric corpus

The software ZIP also contains `scripts.build_unified_tf`, `scripts.audit_unified_tf`, `scripts.smoke_unified_tf` and [the unified schema and query guide](UNIFIED_NATIVE_TF.md). Users provide their own pinned MorphGNT and Faithlife checkouts. All four editions can then be converted locally into one native TF graph, queried with one `api.S.search()` or one high-level `A.search()` via `load_local_unified_app`. No Greek corpus or XML/JSON blob features are bundled.
