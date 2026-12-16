"""Read-only discovery for text-serialized Unity projects. Python 3.10+."""
import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

def find(s, pattern):
    m = re.search(pattern, s, re.M)
    return m[1].strip() if m else ""

def audit(root, web):
    issues, gaps, review = [], [], []
    assets = root / "Assets"
    if not assets.is_dir():
        raise SystemExit("Expected a Unity root containing Assets")
    if web:
        base = root / "Platforms/H5"
        entries = json.loads((base / "SourceManifest.json").read_bytes())["files"]
        files = {k: (root if r["common"] else base/"Source") / k
                 for k,r in entries.items() if k.startswith("Assets/")}
    else:
        files = {p.relative_to(root).as_posix():p for p in assets.rglob("*") if p.is_file()}
    tables, shared, fonts, sources, tools = {}, {}, {}, Counter(), []
    refs, story, ids = [], [], set()
    markers = set()
    for k,p in files.items():
        if k.endswith("/UiTextSetting.cs.meta") and p.is_file() and p.resolve().is_relative_to(root):
            guid = find(p.read_text(encoding="utf-8-sig"), r"^guid: (\w+)")
            if guid: markers.add(guid)
    for k,p in files.items():
        if p.suffix not in (".cs",".asset",".unity",".prefab",".csv"): continue
        if not p.is_file() or not p.resolve().is_relative_to(root):
            gaps.append(k)
            continue
        if p.suffix == ".csv":
            try:
                with p.open(encoding="utf-8-sig",newline="") as f:
                    rows = csv.DictReader(f)
                    if "textKey" not in (rows.fieldnames or []): continue
                    if set(rows.fieldnames) & {"sim","tra","eng","jpn","kor","nameSim"}:
                        review.append(k+" inline language fields")
                    for i,row in enumerate(rows,2):
                        story.append((k,i,row.get("textKey")))
            except (UnicodeError,csv.Error): gaps.append(k)
            continue
        if p.suffix==".asset":
            with p.open("rb") as f: head=f.read(4096)
            if not any(x in head for x in (b"m_TableCollectionName:",b"m_LocaleId:",b"m_SharedData:",b"m_AtlasTextures:",b"--- !u!28 ")) and not re.search("font|localiz|sdf|table",k,re.I):
                continue
        try: s=p.read_text(encoding="utf-8-sig")
        except UnicodeError:
            gaps.append(k)
            continue
        if p.suffix==".cs":
            if re.search(r"BakeAndValidate|TryAddCharacters|ValidateSceneLanguage|class (LocaleSelection|StoryRuntimeText|LocaleSelectorSceneValidation|UiTypographyAudit)",s):
                tools.append(k)
            if "/Editor/" not in k and re.search(r"TryAddCharacters|ForceMeshUpdate|FindObjectsOfType<TMP_Text>",s):
                review.append(k+" runtime font/mesh scan")
            continue
        if not s.startswith("%YAML"):
            if p.suffix in (".prefab",".unity"): gaps.append(k)
            continue
        if p.suffix in (".unity",".prefab"):
            objects = [b for b in s.split("--- !u!114 &")[1:] if " stripped" not in b.splitlines()[0]]
            tags, local, labels = {}, {}, []
            for block in objects:
                b=block.split("--- !u!",1)[0]
                obj=find(b,r"m_GameObject: \{fileID: (-?\d+)")
                script=find(b,r"m_Script: .*guid: (\w+)")
                if script in markers: tags[obj]=find(b,r"^  source: (\d+)")
                if "m_TableEntryReference:" in b:
                    entry=find(b,r"m_KeyId: (\d+)")
                    local[obj]=entry
                    if entry and entry!="0": refs.append((k,entry))
                if script in ("f4688fdb7df04437aeb418b961361dc5","9541d86e2fd84c1d9990edf0852d74ab"):
                    labels.append(obj)
            for obj in labels:
                tag=tags.get(obj)
                kind={"1":"localized","2":"runtime","3":"symbol"}.get(tag,"review")
                if tag is None and obj in local: kind="localized"
                if kind=="localized" and obj not in local: kind="review"
                sources[kind]+=1
                if kind=="review": review.append(k+"#"+obj)
            continue
        if "m_AtlasTextures:" in s:
            textures=dict(re.findall(r"(?ms)^--- !u!28 &(-?\d+)\nTexture2D:(?:(?!^--- !u!).)*?m_CompleteImageSize: (\d+)",s))
            atlas=find(s,r"m_AtlasTextures:\n((?:  - .*\n)+)")
            live=set(re.findall(r"fileID: (-?\d+)",atlas))
            if not live or "0" in live or live-set(textures): review.append(k+" atlas reference")
            if find(s,r"m_AtlasPopulationMode: (\d+)")!="0": review.append(k+" dynamic/unknown")
            extra=sorted(textures.keys()-live)
            if extra: review.append(k+" inspect subassets")
            fonts[k]=dict(pages=len(live),rawBytes=sum(map(int,textures.values())),candidateIds=extra)
        if re.search(r"(?m)^  m_TableCollectionName: .+",s) and "m_Entries:" in s:
            entries=re.findall(r"(?m)^  - m_Id: (\d+)\n    m_Key: (.*)$",s)
            if not entries: gaps.append(k)
            if len(entries)!=len(dict(entries)) or len(entries)!=len(set(v for _,v in entries)): issues.append(k+" duplicate")
            shared[k]=dict(entries)
            ids.update(shared[k])
        if "m_TableData:" in s and "m_LocaleId:" in s:
            pairs=re.findall(r"(?m)^  - m_Id: (\d+)\n    m_Localized: *(.*)$",s)
            if len(pairs)!=len(dict(pairs)): issues.append(k+" duplicate ID")
            if not pairs: gaps.append(k)
            tables[k]=dict(pairs)
    if not shared or not tables: gaps.append("No supported Localization table pair")
    if not fonts: gaps.append("No TMP atlas recognized")
    if not sources: gaps.append("No TMP in serialized scenes/prefabs")
    keys={v for d in shared.values() for v in d.values()}
    for path in shared:
        if len(shared)>1 and not any(k.startswith(path.removesuffix(" Shared Data.asset")+"_") for k in tables):
            gaps.append(path+" no matching locale table")
    for k,d in tables.items():
        match=[a for path,a in shared.items() if k.startswith(path.removesuffix(" Shared Data.asset")+"_")]
        if len(match)!=1:
            if len(shared)!=1: gaps.append(k+" collection mapping"); continue
            match=list(shared.values())
        for i in set(match[0])^set(d): issues.append(k+" mismatch "+i)
        for i,v in d.items():
            if v.strip() in ("",'""',"''"): issues.append(k+" empty "+i)
    for k,i,key in story:
        if not key or key not in keys: issues.append(f"{k}:{i} missing {key}")
    for k,i in refs:
        if i not in ids: review.append(k+" unresolved ID "+i)
    return dict(scope="H5" if web else "Assets",shared={k:len(d) for k,d in shared.items()},
                tables={k:len(d) for k,d in tables.items()},textKeyRows=len(story),tmp=sources,
                fonts=fonts,tools=sorted(tools),issues=issues,gaps=gaps,review=review)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("--h5",action="store_true")
    args=parser.parse_args()
    print(json.dumps(audit(args.project.resolve(),args.h5),ensure_ascii=False,indent=2))
