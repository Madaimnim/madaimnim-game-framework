"""Preview, install or roll back the user-scoped CrazyPlay skills only."""
import argparse,base64,json,os,re,sys,tempfile
from pathlib import Path
import RulesSkills as rules

def home():
 return Path(os.environ.get("CODEX_HOME",str(Path.home()/".codex"))).resolve()

def safe(root,rel):
 private=re.fullmatch(r"cp-(?:fmv-framework|intake-review|reports|story-import)/(?:scripts/[a-z0-9_]+\.(?:py|ps1)|references/[a-z0-9-]+\.md)",rel)
 if not private and rel!="cp-localization-audit/scripts/audit.py" and not re.fullmatch(r"cp-[a-z0-9-]+/(?:SKILL\.md|agents/openai\.yaml)",rel):raise ValueError("Not an owned user skill path")
 p=root/rel
 for q in [p]+list(p.parents):
  if q==root.parent:break
  if q.is_symlink() or (hasattr(q,"is_junction") and q.is_junction()):raise ValueError("Linked user skill path preserved")
 return p

def state_path(user):return user/"crazyplay-skills-installed.json"

def atomic_write(path,data):
 tmp=None
 try:
  with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
   tmp=Path(f.name);f.write(data)
  os.replace(tmp,path)
 finally:
  if tmp is not None and tmp.exists():tmp.unlink()

def write_state(user,state):
 user.mkdir(parents=True,exist_ok=True)
 atomic_write(state_path(user),json.dumps(state,ensure_ascii=False,indent=2).encode("utf-8"))

def load_state(user):
 p=state_path(user)
 return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

def check_files(root,previous,wanted):
 # Preflight the whole transaction before changing any owned file.
 for rel in set(previous)|set(wanted):
  p=safe(root,rel)
  if p.exists() and (rel not in previous or rules.sha(p.read_bytes())!=previous[rel]):raise ValueError("Unknown/modified user skill preserved: "+rel)
  if not p.exists() and rel in previous:raise ValueError("Owned user skill missing: "+rel)
 for name in {Path(rel).parts[0] for rel in wanted}:
  folder=root/name
  if folder.exists():
   existing={str(p.relative_to(root)).replace("\\","/") for p in folder.rglob("*") if p.is_file() or p.is_symlink()}
   if existing-set(previous):raise ValueError("Unknown contents in skill folder preserved: "+name)

def write_files(root,wanted):
 for rel,data in wanted.items():
  p=safe(root,rel)
  if data is None:
   if p.exists():p.unlink()
  else:
   p.parent.mkdir(parents=True,exist_ok=True)
   atomic_write(p,data)

def vault_payload(vault,commit,version,manifest,release):
 # Only pinned, tracked files. Never execute code from the vault during install.
 rev,lock,saved=rules.doctor_vault(vault)
 if not re.fullmatch("[0-9a-f]{40}",commit or "") or rev!=commit:
  raise ValueError("Pin the reviewed Skill Vault commit")
 if (lock["version"]!=version or lock["manifestSha256"]!=rules.sha(manifest)
     or lock["repository"]!=rules.REPOSITORY.split("github.com/")[1]):
  raise ValueError("Rebase private extensions against this release first")
 base={k.split("/",1)[0] for k in release}
 private=set(lock["private"]);overrides=lock["overrides"]
 if private & base or set(saved)!=base|private or not set(overrides)<=base:
  raise ValueError("Unexpected vault names")
 wanted={}
 for name,files in saved.items():
  if "SKILL.md" not in files:raise ValueError("Missing private entry")
  for path,b in files.items():
   key=name+"/"+path
   if name not in private:
    if key not in release:raise ValueError("Unregistered private file")
    if name in overrides and path=="SKILL.md":
     if not overrides[name].get("purpose") or rules.sha(b)!=overrides[name]["sha256"]:
      raise ValueError("Unreviewed extension")
    elif b.replace(b"\r\n",b"\n")!=release[key].replace(b"\r\n",b"\n"):
     raise ValueError("Unregistered private edit: "+key)
   wanted[key]=b
 if not release.keys()<=wanted.keys():raise ValueError("Missing release files")
 return wanted

def new_dirs(root,files):
 missing=set()
 for rel in files:
  path=safe(root,rel).parent
  while path!=root.parent and not path.exists():
   missing.add(path.relative_to(root).as_posix())
   path=path.parent
 return sorted(missing,key=lambda k:len(Path(k).parts),reverse=True)

def prune_empty(root,files,names):
 # Only attempt rmdir of directories absent before this install. Never recurse.
 allowed={parent for rel in files for parent in safe(root,rel).parents if parent==root or root in parent.parents}
 for name in names:
  folder=root/name
  if folder in allowed and not folder.is_symlink():
   try:folder.rmdir()
   except OSError:pass

def restore_previous(user,state,apply):
 root=user/"skills"
 check_files(root,state["files"],{})
 previous=state["previous"]
 wanted={rel:None if value is None else base64.b64decode(value,validate=True)
         for rel,value in previous["data"].items()}
 if not set(state["files"])<=wanted.keys():raise ValueError("Incomplete rollback")
 for rel in wanted.keys()-state["files"].keys():
  if safe(root,rel).exists():raise ValueError("Former path in use")
 old=previous["ledger"]
 if apply:
  before={rel:safe(root,rel).read_bytes() if safe(root,rel).exists() else None for rel in wanted}
  try:
   write_files(root,wanted)
   if old is None:state_path(user).unlink()
   else:write_state(user,old)
   prune_empty(root,wanted,previous.get("dirs",[]))
  except Exception:
   write_files(root,before)
   raise
 return {"apply":apply,"restoreOwnedFiles":list(wanted),"gameChanges":False}

def sync(user,text,version,assets,apply=False,reviewed=None,only=None,vault=None,commit=None):
 if apply:
  from UpdateRules import writer_lock
  user.mkdir(parents=True,exist_ok=True)
  with writer_lock(user):
   return _sync(user,text,version,assets,apply,reviewed,only,vault,commit)
 return _sync(user,text,version,assets,apply,reviewed,only,vault,commit)

def _sync(user,text,version,assets,apply,reviewed,only,vault,commit):
 user=user.resolve();root=user/"skills";old=load_state(user)
 if old and old.get("rolledBack"):old=None
 m,files,manifest=rules.unpack(text,version,assets)
 wanted={rel[len(".agents/skills/"): ]:data for rel,data in files.items()}
 previous=dict(old["files"]) if old else {}
 if old and old.get("vault") and not vault:
  raise ValueError("Private install requires explicit vault sync")
 if vault:
  if reviewed is not None or only:raise ValueError("Use full vault sync")
  wanted=vault_payload(vault,commit,version,manifest,wanted)
  # Adopt exact committed bytes only. Unknown files and local edits still fail preflight.
  for rel,data in wanted.items():
   path=safe(root,rel)
   if path.is_file() and path.read_bytes()==data:previous[rel]=rules.sha(data)
 if only:
  if not old or reviewed is not None or only not in {x["name"] for x in m["skills"]}:
   raise ValueError("Select one already managed skill")
  wanted={k:v for k,v in wanted.items() if k.startswith(only+"/")}
  previous={k:v for k,v in previous.items() if k.startswith(only+"/")}
  if not previous or set(previous)!=set(wanted):raise ValueError("Partial sync requires matching managed paths")
 for rel,digest in (reviewed or {}).items():
  if rel not in wanted or rel in previous or not re.fullmatch("[0-9a-f]{64}",digest):
   raise ValueError("Only reviewed, unmanaged release files can be adopted: "+rel)
  previous[rel]=digest
 check_files(root,previous,wanted)
 before={rel:safe(root,rel).read_bytes() if safe(root,rel).exists() else None for rel in set(previous)|set(wanted)}
 report={"category":"瘋玩（CrazyPlay）","version":version,"scope":"user","skillsRoot":str(root),"apply":apply,"skills":[x["displayName"] for x in m["skills"] if not only or x["name"]==only],"gameChanges":False,"projectOptInChanges":False}
 if vault:
  report.update(vault=commit,skills=sorted({k.split("/")[0] for k in wanted}))
  if set(previous)-set(wanted):raise ValueError("Review retired vault files before removal")
  if old and old.get("version")==version and old.get("vault")==commit and old["files"]=={k:rules.sha(v) for k,v in wanted.items()} and before==wanted:
   return dict(report,unchanged=True)
 if not apply:return report
 original=dict(old.get("originalFiles",{})) if old else {}
 for rel,b in before.items():
  if rel not in original:original[rel]=None if b is None else base64.b64encode(b).decode()
 missing=new_dirs(root,wanted)
 ledger_before=state_path(user).read_bytes() if state_path(user).exists() else None
 check_files(root,previous,wanted)
 try:
  changes={**{k:None for k in set(previous)-set(wanted)},**wanted}
  write_files(root,{k:b for k,b in changes.items() if b!=before.get(k)})
  ledger={"version":version,"files":{k:rules.sha(v) for k,v in wanted.items()},"originalFiles":original,"rolledBack":False}
  if only:
   ledger={**old,"files":{**old["files"],**ledger["files"]},"originalFiles":original,
           "skillVersions":{**old.get("skillVersions",{}),only:version}}
  if vault:
   prior={k:v for k,v in old.items() if k!="previous"} if old else None
   ledger.pop("originalFiles")
   ledger.update(vault=commit,previous={"ledger":prior,"dirs":missing,"data":{
    k:None if b is None else base64.b64encode(b).decode() for k,b in before.items()}})
   check_files(root,ledger["files"],wanted)
  write_state(user,ledger)
 except Exception:
  write_files(root,before)
  prune_empty(root,wanted,missing)
  if ledger_before is None:
   if state_path(user).exists():state_path(user).unlink()
  else:atomic_write(state_path(user),ledger_before)
  raise
 return report

def rollback(user,apply=False):
 if apply:
  from UpdateRules import writer_lock
  with writer_lock(user):
   return _rollback(user,apply)
 return _rollback(user,apply)

def _rollback(user,apply):
 root=user/"skills";state=load_state(user)
 if not state or state.get("rolledBack"):raise ValueError("No active user-skill installation")
 if "previous" in state:return restore_previous(user,state,apply)
 if state.get("vault"):raise ValueError("One-step rollback already consumed")
 check_files(root,state["files"],{})
 wanted={rel:None if b is None else base64.b64decode(b) for rel,b in state["originalFiles"].items()}
 # Previous releases may have removed an owned file; do not overwrite a new occupant.
 for rel in set(wanted)-set(state["files"]):
  if safe(root,rel).exists():raise ValueError("Former owned path reused; preserve: "+rel)
 report={"apply":apply,"restoreOwnedFiles":list(wanted),"gameChanges":False,"projectOptInChanges":False}
 if apply:
  before={rel:safe(root,rel).read_bytes() if safe(root,rel).exists() else None for rel in wanted}
  try:
   write_files(root,wanted);state["rolledBack"]=True;write_state(user,state)
  except Exception:write_files(root,before);raise
 return report

def trial(vault,commit,prior,target):
 """Use only a new disposable user root; never install into either real client."""
 import UpdateRules as updater
 rev,lock,saved=rules.doctor_vault(vault)
 if rev!=commit:raise ValueError("Review and pin the vault HEAD first")
 version=lock["version"]
 order=lambda value:tuple(map(int,re.split(r"[.-]",value)))
 if not re.fullmatch(r"\d{4}-\d{2}-\d{2}\.\d+",prior) or order(prior)>=order(version):
  raise ValueError("Expected a prior release")
 def bundle(v):
  tag,_,read=updater.release_reader(v,True,rules.LIMIT)
  text,actual,_=updater.normalized(read("COMMON_RULES.md"))
  if tag!="rules-"+actual or actual!=v:raise ValueError("Release version mismatch")
  return text,v,{k:read(k) for k in ("RulesSkills.py","RulesSkills.zip")}
 def snapshot(path):
  return {p.relative_to(path).as_posix():rules.sha(p.read_bytes()) if p.is_file() else None
          for p in path.rglob("*")}
 old,new=bundle(prior),bundle(version)
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp)/target
  sync(root,*old,apply=True)
  before=snapshot(root)
  options=dict(vault=vault,commit=rev)
  sync(root,*new,**options)
  if snapshot(root)!=before:raise ValueError("Preview modified trial")
  sync(root,*new,apply=True,**options)
  installed=snapshot(root)
  if load_state(root)["version"]!=version or any(
      rules.doctor_tree(root/"skills"/k)!=files for k,files in saved.items()):
   raise ValueError("Installed content mismatch")
  if not sync(root,*new,apply=True,**options).get("unchanged") or installed!=snapshot(root):
   raise ValueError("Repeat sync mismatch")
  rollback(root,True)
  if before!=snapshot(root):raise ValueError("Rollback mismatch")
 if os.path.lexists(tmp):raise ValueError("Trial directory retained")
 return dict(target=target,source=prior,upgraded=version,verifiedSkills=len(saved),
             previousFiles=sum(x is not None for x in before.values()),vault=rev,
             previewUnchanged=True,repeatUnchanged=True,restored=True,reclaimed=True,
             liveInstall=False,transport="authenticated GitHub Release by tag")

def main():
 p=argparse.ArgumentParser(description=__doc__);dest=p.add_mutually_exclusive_group();dest.add_argument("--codex-home",type=Path,default=home());p.add_argument("--central-root",type=Path)
 dest.add_argument("--claude-home",type=Path,help="Explicit alternate user skill destination")
 sub=p.add_subparsers(dest="command",required=True)
 for command in ["sync","rollback"]:s=sub.add_parser(command);s.add_argument("--apply",action="store_true")
 sub.choices["sync"].add_argument("--only")
 sub.choices["sync"].add_argument("--adopt-json",type=Path,help="Reviewed local extension paths and SHA256 values, only for first migration")
 sub.choices["sync"].add_argument("--authenticated",action="store_true")
 sub.choices["sync"].add_argument("--vault",type=Path)
 sub.choices["sync"].add_argument("--commit")
 demo=sub.add_parser("trial",help="Isolated previous-release upgrade and rollback; never touches installed skills")
 demo.add_argument("--target",choices=["codex","claude"],required=True)
 demo.add_argument("--from-version",required=True)
 demo.add_argument("--vault",type=Path,required=True)
 demo.add_argument("--commit",required=True)
 a=p.parse_args()
 target=a.claude_home or a.codex_home
 try:
  if a.command=="trial":
   result=trial(a.vault,a.commit,a.from_version,a.target)
  elif a.command=="rollback":result=rollback(target.resolve(),a.apply)
  else:
   import UpdateRules
   center=a.central_root or UpdateRules.central_location();text,version=rules.body(center)
   # Only immutable published payloads are installed; verify this executable and reader too.
   if bool(a.vault)!=bool(a.commit):raise ValueError("Provide vault and commit together")
   _,sums,read=UpdateRules.release_reader(version,a.authenticated,rules.LIMIT)
   for name in ["RulesSkills.py","UserRuleSkills.py"]:
    if rules.sha((Path(__file__).parent/name).read_bytes())!=sums.get(name):raise ValueError("Local installer/reader differs from published release: "+name)
   assets={name:read(name) for name in ("RulesSkills.py","RulesSkills.zip")}
   result=sync(target,text,version,assets,a.apply,json.loads(a.adopt_json.read_text(encoding="utf-8-sig")) if a.adopt_json else None,a.only,a.vault,a.commit)
  print(json.dumps(result,ensure_ascii=False,indent=2));return 0
 except Exception as error:print("CrazyPlay skills unchanged or restored: "+str(error),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
