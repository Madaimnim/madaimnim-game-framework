"""Versioned on-demand shared rules; no game mutations."""
import argparse,base64,hashlib,io,json,os,re,subprocess,sys,tempfile,zipfile
from pathlib import Path,PurePosixPath
from urllib.request import urlopen
REPOSITORY="https://github.com/Madaimnim/madaimnim-game-framework"
LIMIT=2097152
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(b):return b.decode("utf-8-sig").replace("\r\n","\n").rstrip()+"\n"
def sections(text):
 ms=list(re.finditer(r"(?m)^## (\d+)\. .+$",text)); out={}
 for i,m in enumerate(ms):
  if int(m[1]) in out:raise ValueError("Duplicate section")
  out[int(m[1])]=text[m.start():ms[i+1].start() if i+1<len(ms) else len(text)]
 if set(out)!=set(range(10)):raise ValueError("Missing canonical section")
 return out
def subheading(text,name):
 ms=list(re.finditer(r"(?m)^### (.+)$",text))
 for i,m in enumerate(ms):
  if m[1]==name:return text[m.start():ms[i+1].start() if i+1<len(ms) else len(text)]
 raise ValueError("Missing subsection: "+name)
def body(root):
 text=norm((Path(root)/"COMMON_RULES.md").read_bytes());m=re.search(r"(?m)^RulesVersion: (\d{4}-\d{2}-\d{2}\.\d+)$",text)
 if not text.startswith("<!-- MADAIMNIM_GAME_FRAMEWORK_RULES -->") or not m:raise ValueError("Not canonical rules")
 return text,m[1]
def build_scope(block,targets,channels):
 # Unknown sections and the preamble always survive.
 targets=set(targets);channels=set(channels)
 skip={"網頁與串流快取、更新及預熱","CDN 回源改寫與共用影片"}
 if "android" not in targets:skip.update(["Android 共用正式簽章","AVPro Android 渲染與打包檢查"])
 if "h5" not in targets:skip.update(["H5 啟動容量與縮包（要求打 H5 時執行）","H5 開始、聲音與行動瀏覽器畫面"])
 if "h5" not in targets or not channels.intersection({"mugua","youdianse","all"}):skip.add("木瓜／游點澀 H5 固定啟動連結")
 if channels=={"none"}:
  skip.update(["平台 SDK 共用接入與授權續接","平台渠道差異與打包接線"])
  if "h5" not in targets:skip.add("平台與瀏覽器驗收矩陣")
 kept=[s for s in re.split(r"(?m)(?=^### )",block) if s and s.splitlines()[0][4:] not in skip]
 if not any(s.startswith("### 打包與進版確認") for s in kept):raise ValueError("Missing build preflight")
 return "".join(kept)+"\n涉及部署、快取、Manifest、回源或影片來源時依第 0 節另讀對應小節。\n"

def read_module(text,m,module,heading=None):
 entry=next((x for x in m["skills"] if x["module"]==module),None)
 if entry is None or module=="catalog":raise ValueError("Use list for catalog; unknown module")
 ss=sections(text);parts=[]
 for selector in entry["selectors"]:
  block=ss[selector["section"]]
  parts.extend([subheading(block,h) for h in selector["headings"]] if selector.get("headings") else [block])
 out="\n".join(parts)
 return subheading(out,heading) if heading else out
def validate(text,version,m):
 if m.get("rulesVersion")!=version or m.get("commonSha256")!=sha(text.encode()):raise ValueError("Version/hash mismatch; sync or fall back to full rules")
 if len({x["name"] for x in m["skills"]})!=len(m["skills"]):raise ValueError("Duplicate skill")
 covered=set()
 for x in m["skills"]:
  if not re.fullmatch(r"cp-[a-z0-9-]{1,55}",x["name"]):raise ValueError("Unsafe skill name")
  for s in x["selectors"]:
   if not s.get("headings"):covered.add(s["section"])
  if x["module"]!="catalog":read_module(text,m,x["module"])
 if not set(range(2,10)).issubset(covered):raise ValueError("Unrouted section")
def safe(root,rel):
 if not (rel==".agents/skills/cp-localization-audit/scripts/audit.py" or rel in {"Tools/RulesSkills.py","Tools/rules-skills-manifest.json","Tools/rules-skills-installed.json","Tools/rules-skill-pilot.json"} or re.fullmatch(r"\.agents/skills/cp-[a-z0-9-]+/(?:SKILL\.md|agents/openai\.yaml)",rel)):raise ValueError("Not a managed skill path")
 p=PurePosixPath(rel)
 if p.is_absolute() or ".." in p.parts or "\\" in rel or ":" in rel:raise ValueError("Unsafe relative path")
 path=Path(root).joinpath(*p.parts)
 for q in [path]+list(path.parents):
  if q==Path(root).parent:break
  if q.is_symlink() or (hasattr(q,"is_junction") and q.is_junction()):raise ValueError("Linked managed path")
 return path
def project_rules_path(project):
 candidates=[f for f in project.glob("*_PROJECT_RULES.md") if f.is_file()]
 legacy=project/"PROJECT_RULES.md"
 if legacy.exists():candidates.append(legacy)
 if len(candidates)!=1:raise ValueError("Expected exactly one project rules file")
 if candidates[0].is_symlink():raise ValueError("Linked project rules")
 return candidates[0]

def project_parts(project):
 config=json.loads((project/"Tools/rules-skill-pilot.json").read_text(encoding="utf-8"))
 if config.get("enabled") is not True:raise ValueError("Project not opted in")
 if "projectId" in config:check_target(project,config["projectId"])
 text=norm(project_rules_path(project).read_bytes())
 if "projectRulesSha256" in config and sha(text.encode())!=config["projectRulesSha256"]:
  raise ValueError("Project rules changed; review required sections before using index")
 ms=list(re.finditer(r"(?m)^## (.+)$",text));chunks={}
 for i,m in enumerate(ms):
  if m[1] in chunks:raise ValueError("Ambiguous project section")
  chunks[m[1]]=text[m.start():ms[i+1].start() if i+1<len(ms) else len(text)]
 required=config["projectCoreHeadings"]
 if any(h not in chunks for h in required):raise ValueError("Required project constraint missing")
 prefix=text[:ms[0].start()] if ms else text
 index="\n## Project section index\n"+"\n".join(("- [core] " if h in required else "- ")+h+" ("+str(len(t))+" chars)" for h,t in chunks.items())+"\n"
 return prefix+"\n".join(chunks[h] for h in required)+index,chunks
def snapshot_path(project):
 p=subprocess.run(["git","-C",str(project),"rev-parse","--absolute-git-dir"],capture_output=True,check=True)
 return Path(p.stdout.decode().strip())/"rules-skill-pilot/active.json"
def rollback(project,apply=False):
 state_path=snapshot_path(project);state=json.loads(state_path.read_text(encoding="utf-8"));plans=[]
 if state["project"]!=str(project):raise ValueError("Wrong rollback project")
 allowed={project/"AGENTS.md",project/"PROJECT_RULES.md",project.parent/"AGENTS.md"}
 for item in state["patches"]:
  p=Path(item["path"])
  if p.resolve() not in allowed:raise ValueError("Unsafe rollback instruction path")
  text=p.read_bytes().decode("utf-8")
  for change in reversed(item["changes"]):
   if text.count(change["after"])!=1:raise ValueError("Managed instructions changed; merge required: "+str(p))
   text=text.replace(change["after"],change["before"],1)
  plans.append((p,text.encode("utf-8")))
 for rel,value in state["afterFiles"].items():
  p=safe(project,rel)
  if not p.is_file() or sha(p.read_bytes())!=value:raise ValueError("Modified skill preserved: "+rel)
 for alias in state.get("aliases",[]):
  if Path(alias["path"])!=project.parent/".agents/skills" or Path(alias["target"])!=project/".agents/skills" or Path(alias["path"]).resolve()!=Path(alias["target"]).resolve():raise ValueError("Discovery alias changed")
 print(json.dumps({"apply":apply,"restoreInstructions":[str(p) for p,_ in plans],"removeManagedFiles":list(state["afterFiles"]),"gameChanges":False},ensure_ascii=False,indent=2))
 if not apply:return
 for p,data in plans:p.write_bytes(data)
 for rel in reversed(list(state["afterFiles"])):
  p=safe(project,rel);old=state["originalFiles"].get(rel)
  if old is None:p.unlink()
  else:p.write_bytes(base64.b64decode(old))
 for alias in state.get("aliases",[]):
  if any(Path(alias["target"]).rglob("SKILL.md")):print("Keeping alias for unrelated skills")
  else:os.rmdir(alias["path"])
 state["rolledBack"]=True;state_path.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding="utf-8")
 print("Pilot rolled back. Start a new conversation. No game/build/cloud changes.")
def fetch(version):
 if not re.fullmatch(r"\d{4}-\d{2}-\d{2}\.\d+",version):raise ValueError("Unsafe release version")
 base=REPOSITORY+"/releases/download/rules-"+version+"/"
 def get(name):
  with urlopen(base+name,timeout=30) as r:
   if not r.geturl().startswith("https://"):raise ValueError("Insecure redirect")
   b=r.read(LIMIT+1)
   if len(b)>LIMIT:raise ValueError("Oversized release asset")
   return b
 sums={}
 for line in get("SHA256SUMS.txt").decode().splitlines():
  value,name=line.split()
  if not re.fullmatch("[a-f0-9]{64}",value):raise ValueError("Invalid checksum")
  sums[name]=value
 assets={name:get(name) for name in ["RulesSkills.py","RulesSkills.zip"]}
 for name,b in assets.items():
  if sha(b)!=sums.get(name):raise ValueError("Release checksum mismatch")
 return assets
def unpack(text,version,assets):
 contents={}
 with zipfile.ZipFile(io.BytesIO(assets["RulesSkills.zip"])) as z:
  if sum(x.file_size for x in z.infolist())>LIMIT:raise ValueError("Oversized expanded bundle")
  for x in z.infolist():
   p=PurePosixPath(x.filename)
   if x.is_dir() or p.is_absolute() or ".." in p.parts or "\\" in x.filename or ":" in x.filename or x.filename in contents:raise ValueError("Unsafe archive")
   contents[x.filename]=z.read(x)
 blob=contents.pop("manifest.json");m=json.loads(blob);validate(text,version,m)
 if m["readerSha256"]!=sha(assets["RulesSkills.py"]):raise ValueError("Reader checksum mismatch")
 wanted={}
 for x in m["skills"]:
  rel=x["name"]+"/SKILL.md";data=contents.pop(rel)
  if sha(data)!=x["sha256"]:raise ValueError("Skill checksum mismatch")
  wanted[".agents/skills/"+rel]=data
  if x["name"]=="cp-localization-audit":
   script="cp-localization-audit/scripts/audit.py";data=contents.pop(script)
   if sha(data)!=x.get("auditSha256"):raise ValueError("Audit tool checksum mismatch")
   wanted[".agents/skills/"+script]=data
  if x.get("uiSha256"):
   ui=x["name"]+"/agents/openai.yaml";data=contents.pop(ui)
   if sha(data)!=x["uiSha256"]:raise ValueError("UI checksum mismatch")
   wanted[".agents/skills/"+ui]=data
 if contents:raise ValueError("Unexpected bundle entry")
 return m,wanted,blob
def install(project,text,version,assets):
 config=json.loads((project/"Tools/rules-skill-pilot.json").read_text(encoding="utf-8"))
 if not config.get("enabled") or config.get("readOnly"):raise ValueError("Explicit installation opt-in required")
 m,wanted,blob=unpack(text,version,assets)
 if config.get("skillScope")=="user":wanted={}
 wanted["Tools/RulesSkills.py"]=assets["RulesSkills.py"];wanted["Tools/rules-skills-manifest.json"]=blob
 ledger_path=project/"Tools/rules-skills-installed.json"
 previous=json.loads(ledger_path.read_text(encoding="utf-8"))["files"] if ledger_path.exists() else {}
 for rel in set(previous)|set(wanted):
  p=safe(project,rel)
  if p.exists() and (rel not in previous or sha(p.read_bytes())!=previous[rel]):raise ValueError("Unknown/modified installed file: "+rel)
  if not p.exists() and rel in previous:raise ValueError("Installed file removed: "+rel)
 before={rel:safe(project,rel).read_bytes() if safe(project,rel).exists() else None for rel in set(previous)|set(wanted)}
 old_ledger=ledger_path.read_bytes() if ledger_path.exists() else None
 try:
  for rel,data in wanted.items():
   p=safe(project,rel);p.parent.mkdir(parents=True,exist_ok=True)
   with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:temp=Path(f.name);f.write(data)
   os.replace(temp,p)
  for rel in set(previous)-set(wanted):safe(project,rel).unlink()
  ledger_path.write_text(json.dumps({"version":version,"files":{k:sha(v) for k,v in wanted.items()}},ensure_ascii=False,indent=2),encoding="utf-8")
 except Exception:
  for rel,data in before.items():
   p=safe(project,rel)
   if data is None:
    if p.exists():p.unlink()
   else:p.write_bytes(data)
  if old_ledger is None:
   if ledger_path.exists():ledger_path.unlink()
  else:ledger_path.write_bytes(old_ledger)
  raise
 snap=snapshot_path(project)
 if snap.exists():
  state=json.loads(snap.read_text(encoding="utf-8"))
  for rel in set(previous)-set(wanted):
   # Removed owned discovery files must not block a later full pilot rollback.
   state["afterFiles"].pop(rel,None)
  for rel,data in wanted.items():
   if rel not in state["originalFiles"]:state["originalFiles"][rel]=base64.b64encode(before[rel]).decode() if before.get(rel) is not None else None
   state["afterFiles"][rel]=sha(data)
  state["afterFiles"]["Tools/rules-skills-installed.json"]=sha(ledger_path.read_bytes())
  snap.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding="utf-8")
 return m
def local_extensions(m):
 root=Path(os.environ.get("CODEX_HOME") or Path.home()/".codex")/"skills"
 managed={x["name"] for x in m["skills"]}
 return [p.parent.name for p in sorted(root.glob("cp-*/SKILL.md")) if p.parent.name not in managed and p.is_file()]

def check_target(project,expected):
 if not expected or not re.fullmatch(r"[A-Za-z0-9_-]+",expected):
  raise ValueError("Supply the intended project ID via --expect")
 if project.name not in (expected,expected+"_Project") or (project.name!=expected and project.parent.name!=expected):
  raise ValueError("Task ID does not match project/workspace")
 gitroot=subprocess.check_output(["git","-C",str(project),"rev-parse","--show-toplevel"]).decode("utf-8").strip()
 if Path(gitroot).resolve()!=project or not (project/"ProjectSettings/ProjectVersion.txt").is_file():
  raise ValueError("Expected the Unity Git root")
 for parent in [Path.cwd(),*Path.cwd().parents]:
  if (parent/"AIWorkspace/H5Source.json").is_file() and parent.resolve()!=project.parent:
   raise ValueError("Working in another workspace")
  if (parent/"ProjectSettings/ProjectVersion.txt").is_file() and parent.resolve()!=project:
   raise ValueError("Working in another Unity project")

PAGE_SIZE=3000
def rule_page(text,page):
 if page is None:return text
 n=PAGE_SIZE
 total=max(1,(len(text)+n-1)//n)
 if not 1<=page<=total:raise ValueError("Invalid page")
 return f"[{page}/{total}]\n"+text[(page-1)*n:page*n]

def emit_rules(text,page):
 block=rule_page(text,page)
 total=max(1,(len(text)+PAGE_SIZE-1)//PAGE_SIZE)
 if page is None:
  if total>1:print(f"長文共 {total} 頁。截斷時用 --page 1 至 --page {total} 補讀。",file=sys.stderr)
  print(block)
  return
 label,payload=block.split("\n",1)
 mark=label+" "+sha(text.encode())[:16]
 print(mark)
 print(payload)
 print("END "+mark)

def temporary_inventory(project,group=None,area="temporary"):
 """Read metadata only. A review flag never implies permission to delete."""
 import stat,time
 workspace=project.parent
 ai=workspace/"AIWorkspace"
 temp={"temporary":ai/"Temporary","library":project/"Library","localization":ai/"Localization"}[area]
 config=ai/"H5Source.json"
 def linked(s):
  return stat.S_ISLNK(s.st_mode) or bool(getattr(s,"st_file_attributes",0)&1024)
 for p in (ai,temp,config):
  if linked(p.lstat()):raise ValueError("Linked inventory root or source configuration")
 if not project.is_dir() or not temp.is_dir():raise ValueError("Expected project and requested inventory directories")
 cfg=json.loads(config.read_text(encoding="utf-8-sig"))
 protected=[project/"Library/H5Build/Current"]
 if "projectPath" in cfg and not Path(cfg["projectPath"]).resolve().is_relative_to(workspace):raise ValueError("Source outside workspace")
 if "originProject" in cfg and Path(cfg["originProject"]).resolve()!=project:
  raise ValueError("H5 origin differs from project")
 if "sourceRoot" in cfg and not Path(cfg["sourceRoot"]).resolve().is_relative_to(workspace):
  raise ValueError("H5 source outside workspace")
 for key in ("projectPath","sourceRoot","originProject","manifest","buildTool","outputRoot"):
  if key not in cfg:continue
  path=Path(cfg[key])
  if not path.is_absolute():raise ValueError("Unresolved source: "+key)
  required=key in ("projectPath","sourceRoot")
  if required and not path.is_dir():raise ValueError("Missing source: "+key)
  if key!="originProject":protected.extend((path,path.resolve()))
 if not ("projectPath" in cfg or "sourceRoot" in cfg):raise ValueError("Unknown H5 source")
 if group:
  if group in (".","..") or not re.fullmatch(r"[\w.-]+",group):raise ValueError("Expected one folder name")
  if group.rstrip(". ")!=group or (temp/group).is_reserved():raise ValueError("Unsafe group")
  temp=temp/group
  if linked(temp.lstat()) or not temp.is_dir():raise ValueError("Unsafe group")
 now=time.time()
 rows=[]
 for entry in temp.iterdir():
  scan=entry
  if os.name=="nt" and not str(entry).startswith("\\\\"):
   scan=Path("\\\\?\\"+str(entry))
  pending=[scan];size=count=skipped=0;latest=0;projects=[]
  locked=any(entry.is_relative_to(p) or p.is_relative_to(entry) for p in protected)
  if area=="library" and (project/"Temp/UnityLockfile").exists():locked=True
  while pending:
   path=pending.pop()
   s=path.lstat()
   if linked(s):
    skipped+=1
    continue
   if stat.S_ISDIR(s.st_mode):
    with os.scandir(path) as children:
     pending.extend(Path(item.path) for item in children)
    continue
   if not stat.S_ISREG(s.st_mode):
    skipped+=1
    continue
   count+=1;size+=s.st_size;latest=max(latest,s.st_mtime)
   if path.name=="UnityLockfile":locked=True
   if path.name=="ProjectVersion.txt" and path.parent.name=="ProjectSettings":
    projects.append(str(path.parent.parent.relative_to(scan.parent)))
  days=int((now-latest)//86400) if latest else None
  state="protected" if locked else "incomplete" if skipped else "review" if size>=2**30 or (days is not None and days>=7) else "inventory"
  rows.append(dict(name=entry.name,files=count,bytes=size,daysSinceNewestFile=days,skippedLinksOrSpecial=skipped,status=state,unityProjects=sorted(projects)))
 return sorted(rows,key=lambda x:(-x["bytes"],x["name"]))

def lookup_rules(project,text,m,topic,expected):
 check_target(project,expected)
 module,headings={
  "pause":("fmv-playback",["Unity正式來源與工具"]),
  "settings":("unity-ui",["Unity正式來源與工具","UI排版與控制權"])
 }[topic]
 common=[read_module(text,m,module,h) for h in headings]
 path=project/"Tools/rules-skill-pilot.json"
 if path.exists():
  cfg=json.loads(path.read_text(encoding="utf-8"))
  if cfg.get("projectId")!=expected or not cfg.get("projectRulesSha256") or cfg.get("readOnly") is not True:
   raise ValueError("Unverified project lookup profile")
  _,parts=project_parts(project)
  selected=cfg["lookup"][topic]
  if not isinstance(selected,list) or not selected or len(set(selected))!=len(selected):
   raise ValueError("Invalid project lookup headings")
  project_text="\n".join(parts[h] for h in selected)
 else:
  project_text=norm(project_rules_path(project).read_bytes())
 return "\n".join(["RulesVersion: "+m["rulesVersion"],expected+" / "+topic+" / source lookup only",*common,project_text])

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--project-root",type=Path,default=Path(__file__).resolve().parent.parent);p.add_argument("--central-root",type=Path)
 sub=p.add_subparsers(dest="command",required=True)
 for name in ["core","list","project-core","sync"]:
  r=sub.add_parser(name)
  if name in ("core","project-core"):r.add_argument("--page",type=int)
 r=sub.add_parser("lookup");r.add_argument("topic",choices=["pause","settings"]);r.add_argument("--expect",required=True);r.add_argument("--page",type=int,default=1)
 r=sub.add_parser("inventory");r.add_argument("--group");r.add_argument("--expect",required=True)
 r.add_argument("--area",choices=["temporary","library","localization"],default="temporary")
 r.add_argument("--top",type=int)
 r=sub.add_parser("read");r.add_argument("--page",type=int);r.add_argument("module");r.add_argument("--heading")
 r.add_argument("--target",choices=["exe","android","h5"],action="append")
 r.add_argument("--channel",choices=["none","erolabs","mugua","youdianse","funplay","all"],action="append")
 r=sub.add_parser("project-read");r.add_argument("heading");r.add_argument("--page",type=int)
 r=sub.add_parser("rollback");r.add_argument("--apply",action="store_true")
 a=p.parse_args();a.project_root=a.project_root.resolve()
 try:
  if a.command=="rollback":rollback(a.project_root,a.apply);return 0
  if a.central_root:center=a.central_root
  else:
   import UpdateRules
   center=UpdateRules.central_location()
  text,version=body(center);location=a.project_root/"Tools/rules-skills-manifest.json"
  if not location.exists():location=Path(__file__).parent/"RuleSkills/manifest.json"
  m=json.loads(location.read_text(encoding="utf-8")) if location.exists() else None
  if a.command=="sync":
   if m is not None:
    try:
     validate(text,version,m);ledger=json.loads((a.project_root/"Tools/rules-skills-installed.json").read_text(encoding="utf-8"))
     for rel,value in ledger["files"].items():
      if sha(safe(a.project_root,rel).read_bytes())!=value:raise ValueError("Modified installed file")
     print("Rule skills current: "+version);return 0
    except (ValueError,FileNotFoundError):pass
   m=install(a.project_root,text,version,fetch(version));print("Verified rule skills installed: "+m["rulesVersion"]);return 0
  if m is None:raise ValueError("Rule skills not installed")
  validate(text,version,m)
  if a.command=="lookup":
   if sha(Path(__file__).read_bytes())!=m["readerSha256"]:raise ValueError("Reader checksum mismatch")
   emit_rules(lookup_rules(a.project_root,text,m,a.topic,a.expect),a.page)
   return 0
  if a.command=="inventory":
   check_target(a.project_root,a.expect)
   if a.top is not None and a.top<1:raise ValueError("Invalid --top")
   rows=temporary_inventory(a.project_root,a.group,a.area)
   if a.area=="library" and (a.project_root/"Temp/UnityLockfile").exists():
    print("Unity lock present: treat all Library entries as protected",file=sys.stderr)
   git=["git","--no-optional-locks","-C",str(a.project_root),"ls-files","-z","--others","--exclude-standard"]
   untracked=subprocess.check_output(git).count(b"\0")
   print(f"{a.expect} {a.project_root} {a.area} rows={len(rows)} untracked={untracked}",file=sys.stderr)
   if a.top:
    all_protected=all(r["status"]=="protected" for r in rows)
    rows=[r for i,r in enumerate(rows) if i<a.top or (not all_protected and r["status"]=="protected") or r["skippedLinksOrSpecial"] or r["unityProjects"]]
   print(json.dumps(rows,ensure_ascii=False));return 0
  if a.command=="list":print(json.dumps({"version":version,"localExtensions":local_extensions(m),"scope":"CrazyPlay shared-rule catalog; localExtensions are local only; confirm user/project installation ledger and runtime availability","skills":[{k:x[k] for k in ["name","module","description","displayName"]} for x in m["skills"]]},ensure_ascii=False,indent=2))
  elif a.command=="core":ss=sections(text);emit_rules("RulesVersion: "+version+"\n"+ss[0]+ss[1],a.page)
  elif a.command=="read":
   out=read_module(text,m,a.module,a.heading)
   if a.target or a.channel:
    if a.heading or a.module!="build-release" or not a.target:p.error("Use --target with read build-release only, without --heading")
    out=build_scope(out,a.target,a.channel or ["all"])
   emit_rules("RulesVersion: "+version+"\n"+out,a.page)
  else:
   core,chunks=project_parts(a.project_root)
   if a.command=="project-core":emit_rules(core,a.page)
   elif a.heading in chunks:emit_rules(chunks[a.heading],a.page)
   else:raise ValueError("Unknown project heading; use project-core")
  return 0
 except Exception as error:
  prefix="Stopped: verify target first, then use full rules if lookup is unavailable: " if a.command in ("inventory","lookup") else "Skill trial unavailable; preserve files and read full canonical/project rules: "
  print(prefix+str(error),file=sys.stderr);return 1
if __name__=="__main__":
 for stream in (sys.stdout,sys.stderr):
  if hasattr(stream,"reconfigure"):stream.reconfigure(encoding="utf-8")
 sys.exit(main())
