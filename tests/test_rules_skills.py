import contextlib,copy,importlib.util,io,json,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("rules_skills",ROOT/"RulesSkills.py");r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
class RuleSkillsTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  spec=importlib.util.spec_from_file_location("rule_bundle",ROOT/"BuildRuleSkills.py");builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder);builder.generate(check=True)
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name).resolve();self.p=self.root/"project";(self.p/"Tools").mkdir(parents=True)
  (self.p/"Tools/rules-skill-pilot.json").write_text(json.dumps({"enabled":True,"projectCoreHeadings":["Required"]}))
  self.text,self.version=r.body(ROOT);self.m=json.loads((ROOT/"RuleSkills/manifest.json").read_text(encoding="utf-8"))
  self.assets={"RulesSkills.py":(ROOT/"RulesSkills.py").read_bytes(),"RulesSkills.zip":(ROOT/"RulesSkills.zip").read_bytes()}
 def install(self):
  with patch.object(r,"snapshot_path",return_value=self.root/"snapshot.json"):return r.install(self.p,self.text,self.version,self.assets)
 def test_named_rules(self):
  f=self.p/"Sample_PROJECT_RULES.md";f.write_text("# Sample\n## Required\nCurrent")
  self.assertIn("Current",r.project_parts(self.p)[0])
  (self.p/"PROJECT_RULES.md").write_text("obsolete")
  with self.assertRaises(ValueError):r.project_parts(self.p)
 def test_local_extensions(self):
  folder=self.root/"skills"/"cp-example";folder.mkdir(parents=True);(folder/"SKILL.md").write_text("private")
  with patch.dict("os.environ",{"CODEX_HOME":str(self.root)}):
   self.assertEqual(r.local_extensions(self.m),["cp-example"])
 def test_canonical_coverage(self):
  r.validate(self.text,self.version,self.m);ss=r.sections(self.text)
  for n in range(2,10):
   entries=[e for e in self.m["skills"] if {"section":n} in e["selectors"]]
   self.assertTrue(entries);self.assertEqual(r.read_module(self.text,self.m,entries[0]["module"]),ss[n])
 def test_cloud_origin_is_in_build_and_playback_not_documents(self):
  for module in ['build-release','fmv-playback']:
   out=r.read_module(self.text,self.m,module)
   self.assertIn('### CDN 回源改寫與共用影片',out)
   self.assertIn('先以隔離路徑驗證公開與簽名請求',out)
  self.assertNotIn('CDN 回源改寫與共用影片',r.read_module(self.text,self.m,'delivery-docs'))
 def test_scoped_build(self):
  b=r.read_module(self.text,self.m,"build-release")+"\n### Future\nkeep me\n"
  exe=r.build_scope(b,["exe"],["none"])
  for h in ["打包與進版確認","識別與檔名","完整包體集中","成品留存","keep me","第 5 節"]: self.assertIn(h,exe)
  for h in ["### Android","### H5","### 平台 SDK","### CDN"]:self.assertNotIn(h,exe)
  mixed=r.build_scope(b,["android","h5"],["none","mugua"])
  for h in ["### Android","### AVPro","### H5","### 平台 SDK","### 木瓜／游點澀"]:self.assertIn(h,mixed)
  self.assertEqual(mixed.count("### 成品留存"),1)
  self.assertIn("### 平台與瀏覽器驗收矩陣",r.build_scope(b,["h5"],["none"]))
 def test_core_contains_inventory_and_conditional_reading(self):
  core=r.sections(self.text)[0]+r.sections(self.text)[1]
  self.assertIn('projectInventory',core)
  self.assertIn('未啟用或校驗失敗',core)
  self.assertIn('平台渠道打包（APK／EXE／H5）',core)
 def test_localization_does_not_load_build(self):
  out=r.read_module(self.text,self.m,"localization");self.assertIn("## 5.",out);self.assertNotIn("## 7.",out);self.assertNotIn("AndroidBundle",out)
 def test_art_keeps_texture_contract(self):
  out=r.read_module(self.text,self.m,"art");self.assertIn("Compression None",out);self.assertIn("九宮格",out)
 def test_changed_rules_rejected(self):
  with self.assertRaises(ValueError):r.validate(self.text+"changed",self.version,self.m)
 def test_missing_section_rejected(self):
  with self.assertRaises(ValueError):r.sections(self.text.replace("## 9.","## Other",1))
 def test_avpro_subsection_isolated(self):
  out=r.read_module(self.text,self.m,"build-release","AVPro Android 渲染與打包檢查");self.assertIn("Multithreaded Rendering",out);self.assertNotIn("### Android 共用正式簽章",out)
 def test_project_core_keeps_constraints_and_hides_history(self):
  (self.p/"PROJECT_RULES.md").write_text("# Project\n\n## Required\nNever delete player data.\n\n## OldHistory\n"+"obsolete "*1000)
  out,chunks=r.project_parts(self.p);self.assertIn("Never delete player data",out);self.assertIn("OldHistory",out);self.assertNotIn("obsolete obsolete",out)
 def test_missing_project_constraint_stops(self):
  (self.p/"PROJECT_RULES.md").write_text("# Project\n\n## Other\ntext")
  with self.assertRaises(ValueError):r.project_parts(self.p)
 def test_install_and_update_are_idempotent(self):
  self.install();first=(self.p/"Tools/rules-skills-installed.json").read_bytes();self.install();self.assertEqual(first,(self.p/"Tools/rules-skills-installed.json").read_bytes());self.assertFalse((self.p/"Assets").exists())
 def test_unknown_skill_preserved(self):
  p=self.p/".agents/skills/cp-art/SKILL.md";p.parent.mkdir(parents=True);p.write_text("user skill")
  with self.assertRaises(ValueError):self.install()
  self.assertEqual(p.read_text(),"user skill");self.assertFalse((self.p/"Tools/RulesSkills.py").exists())
 def test_modified_installed_skill_preserved(self):
  self.install();p=self.p/".agents/skills/cp-art/SKILL.md";p.write_text("local changes")
  before=(self.p/"Tools/rules-skills-installed.json").read_bytes()
  with self.assertRaises(ValueError):self.install()
  self.assertEqual(p.read_text(),"local changes");self.assertEqual(before,(self.p/"Tools/rules-skills-installed.json").read_bytes())
 def test_archive_traversal_stops_before_writes(self):
  buf=io.BytesIO()
  with zipfile.ZipFile(buf,"w") as z:z.writestr("../escape","bad")
  self.assets["RulesSkills.zip"]=buf.getvalue()
  with self.assertRaises(ValueError):self.install()
  self.assertFalse((self.root/"escape").exists());self.assertFalse((self.p/".agents").exists())
 def test_tampered_skill_stops(self):
  buf=io.BytesIO()
  with zipfile.ZipFile(io.BytesIO(self.assets["RulesSkills.zip"])) as old,zipfile.ZipFile(buf,"w") as new:
   for key in old.namelist():new.writestr(key,b"tamper" if key=="cp-art/SKILL.md" else old.read(key))
  self.assets["RulesSkills.zip"]=buf.getvalue()
  with self.assertRaises(ValueError):self.install()
  self.assertFalse((self.p/".agents").exists())
 def test_not_opted_in_preserved(self):
  (self.p/"Tools/rules-skill-pilot.json").write_text('{"enabled":false}')
  with self.assertRaises(ValueError):self.install()
  self.assertFalse((self.p/".agents").exists())
 def rollback_fixture(self):
  p=self.p/"AGENTS.md";p.write_text("start\nPILOT\nunrelated later note\n")
  f=self.p/"Tools/RulesSkills.py";f.write_text("owned")
  state={"project":str(self.p),"patches":[{"path":str(p),"changes":[{"before":"FULL","after":"PILOT"}]}],"originalFiles":{"Tools/RulesSkills.py":None},"afterFiles":{"Tools/RulesSkills.py":r.sha(f.read_bytes())},"aliases":[]}
  snapshot=self.root/"snapshot.json";snapshot.write_text(json.dumps(state));return p,f,snapshot
 def test_rollback_preserves_later_notes(self):
  p,f,snapshot=self.rollback_fixture()
  with patch.object(r,"snapshot_path",return_value=snapshot),contextlib.redirect_stdout(io.StringIO()):r.rollback(self.p,True)
  self.assertEqual(p.read_text(),"start\nFULL\nunrelated later note\n");self.assertFalse(f.exists())
 def test_rollback_conflict_is_atomic(self):
  p,f,snapshot=self.rollback_fixture();f.write_text("user changes")
  with patch.object(r,"snapshot_path",return_value=snapshot),self.assertRaises(ValueError):r.rollback(self.p,True)
  self.assertIn("PILOT",p.read_text());self.assertEqual(f.read_text(),"user changes")
 def test_game_path_cannot_be_managed(self):
  with self.assertRaises(ValueError):r.safe(self.p,"Assets/game.cs")
 def test_no_network_on_current_sync(self):
  self.install()
  center=self.root/"shared";center.mkdir();(center/"COMMON_RULES.md").write_text(self.text,encoding="utf-8")
  with patch.object(r.sys,"argv",["RulesSkills.py","--project-root",str(self.p),"--central-root",str(center),"sync"]),patch.object(r,"fetch",side_effect=AssertionError("unexpected network")),contextlib.redirect_stdout(io.StringIO()):self.assertEqual(r.main(),0)
 def test_catalog_reads_no_domain_body(self):
  self.install();center=self.root/"shared";center.mkdir();(center/"COMMON_RULES.md").write_text(self.text,encoding="utf-8")
  out=io.StringIO()
  with patch.object(r.sys,"argv",["RulesSkills.py","--project-root",str(self.p),"--central-root",str(center),"list"]),contextlib.redirect_stdout(out):self.assertEqual(r.main(),0)
  data=json.loads(out.getvalue());self.assertEqual(len(data["skills"]),14);self.assertNotIn("Multithreaded Rendering",out.getvalue())
 def test_read_only_project(self):
  p=self.p/"Tools/rules-skill-pilot.json";cfg=json.loads(p.read_text());cfg.update(readOnly=True,projectRulesSha256="0"*64)
  p.write_text(json.dumps(cfg))
  (self.p/"PROJECT_RULES.md").write_text("## Required\nChanged")
  with self.assertRaises(ValueError):r.project_parts(self.p)
  with self.assertRaises(ValueError):self.install()
 def test_page_boundaries_and_change(self):
  def emit(text,page):
   out,err=io.StringIO(),io.StringIO()
   with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):r.emit_rules(text,page)
   return out.getvalue(),err.getvalue()
  text="甲\n"*3001
  raw,hint=emit(text,None)
  self.assertEqual(raw,text+"\n");self.assertIn("--page 3",hint)
  parts=[]
  for n in (1,2,3):
   response,_=emit(text,n)
   head,rest=response.split("\n",1)
   body,tail=rest[:-1].rsplit("\n",1)
   self.assertEqual(tail,"END "+head)
   parts.append(body)
  self.assertEqual("".join(parts),text)
  self.assertNotEqual(emit(text,1)[0],emit(text+"!",1)[0])
 def test_mark_required(self):
  (self.p/"PROJECT_RULES.md").write_text("## Required\nKeep\n## Extra\nDetail")
  core,_=r.project_parts(self.p)
  self.assertIn("[core] Required",core)
  self.assertNotIn("[core] Extra",core)
 def test_lookup_pinned_scope(self):
  body="## Required\nRequired detail\n## Other\nOther detail\n"
  (self.p/"PROJECT_RULES.md").write_text(body)
  config=self.p/"Tools/rules-skill-pilot.json"
  cfg=dict(enabled=True,readOnly=True,projectId="Game",projectCoreHeadings=["Required"],projectRulesSha256=r.sha(body.encode()),lookup={"pause":["Required"],"settings":["Other"]})
  config.write_text(json.dumps(cfg))
  with patch.object(r,"check_target"):
   def lookup(topic):return r.lookup_rules(self.p,self.text,self.m,topic,"Game")
   self.assertIn("Required detail",lookup("pause"))
   self.assertNotIn("Other detail",lookup("pause"))
   self.assertNotIn("Required detail",lookup("settings"))
   self.assertIn("Other detail",lookup("settings"))
   (self.p/"PROJECT_RULES.md").write_text(body+"update")
   with self.assertRaises(ValueError):lookup("pause")
 def test_lookup_full_fallback_and_utf8(self):
  import subprocess,sys,os
  (self.p/"Tools/rules-skill-pilot.json").unlink()
  (self.p/"PROJECT_RULES.md").write_text("## Full\nEnd")
  with patch.object(r,"check_target"):
   self.assertIn("## Full\nEnd",r.lookup_rules(self.p,self.text,self.m,"pause","Game"))
  data=subprocess.check_output([sys.executable,"-B",str(ROOT/"RulesSkills.py"),"--central-root",str(ROOT),"core","--page","1"],env=dict(os.environ,PYTHONIOENCODING="ascii"))
  self.assertIn("規範",data.decode("utf8"))
