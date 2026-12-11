import contextlib,io,importlib.util,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('central_updater',Path(__file__).resolve().parents[1]/'UpdateRules.py');u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
def rules(v='2026-10-30.3'):
 return (u.MARKER+'\n# Rules\nRulesVersion: '+v+'\n'+'Preserve all unrelated user data. '*5+'\n').encode()
class CentralRulesTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.base=Path(self.tmp.name);self.center=self.base/'shared';self.bundle={'COMMON_RULES.md':rules(),'UpdateRules.py':b'# verified updater\n','AGENTS.md':b'# Shared maintenance\n'}
 def init(self):
  with contextlib.redirect_stdout(io.StringIO()):u.sync_central(self.center,self.bundle)
 def project(self,name='project'):
  p=self.base/name;p.mkdir();(p/'AGENTS.md').write_text('RulesSource: '+u.OFFICIAL_SOURCE+'\n');(p/'COMMON_RULES.md').write_bytes(self.bundle['COMMON_RULES.md']);return p
 def test_initial_install_and_two_projects_use_one_body(self):
  self.init()
  for name in ['a','b']:
   p=self.project(name);r=u.migrate_project_pointer(p,self.bundle,self.center,True);self.assertEqual(r['rulesPath'],str(self.center/'COMMON_RULES.md'));self.assertTrue((p/'COMMON_RULES.md').read_text(encoding="utf-8").startswith(u.POINTER_MARKER));self.assertNotIn(u.MARKER,(p/'COMMON_RULES.md').read_text(encoding="utf-8"))
 def test_preview_does_not_change_project(self):
  self.init();p=self.project();before=(p/'COMMON_RULES.md').read_bytes();u.migrate_project_pointer(p,self.bundle,self.center,False);self.assertEqual(before,(p/'COMMON_RULES.md').read_bytes());self.assertFalse((p/'Tools').exists())
 def test_modified_same_version_rules_are_preserved(self):
  self.init();p=self.project();(p/'COMMON_RULES.md').write_bytes(rules()+b'private amendment\n');before=(p/'COMMON_RULES.md').read_bytes()
  with self.assertRaises(ValueError):u.migrate_project_pointer(p,self.bundle,self.center,True)
  self.assertEqual(before,(p/'COMMON_RULES.md').read_bytes());self.assertFalse((p/'Tools').exists())
 def test_modified_updater_blocks_before_pointer_write(self):
  self.init();p=self.project();(p/'Tools').mkdir();(p/'Tools/UpdateRules.py').write_text('# custom work\n');before=(p/'COMMON_RULES.md').read_bytes()
  with self.assertRaises(ValueError):u.migrate_project_pointer(p,self.bundle,self.center,True)
  self.assertEqual(before,(p/'COMMON_RULES.md').read_bytes())
 def test_idempotence_and_modified_pointer_preserved(self):
  self.init();p=self.project();u.migrate_project_pointer(p,self.bundle,self.center,True);before=(p/'COMMON_RULES.md').stat().st_mtime_ns;self.assertEqual(u.migrate_project_pointer(p,self.bundle,self.center,True)['status'],'current');self.assertEqual(before,(p/'COMMON_RULES.md').stat().st_mtime_ns);(p/'COMMON_RULES.md').write_text(u.POINTER_TEXT+'custom\n')
  with self.assertRaises(ValueError):u.migrate_project_pointer(p,self.bundle,self.center,True)
 def test_central_cache_updates_and_protects_local_edits(self):
  self.init();self.bundle['COMMON_RULES.md']=rules('2026-10-30.4')
  with contextlib.redirect_stdout(io.StringIO()):u.sync_central(self.center,self.bundle)
  self.bundle['COMMON_RULES.md']=rules('2026-10-30.5');p=self.center/'COMMON_RULES.md';p.write_bytes(p.read_bytes()+b'work in progress\n');before=p.read_bytes()
  with self.assertRaises(ValueError):u.sync_central(self.center,self.bundle)
  self.assertEqual(before,p.read_bytes())
 def test_machine_config_and_new_machine_default(self):
  home=self.base/'home';home.mkdir()
  with patch.dict(u.os.environ,{'CODEX_HOME':str(home)}):
   self.assertEqual(u.central_location(),home/'shared-rules');self.center.mkdir();(home/'shared-rules.json').write_text(json.dumps({'root':str(self.center)}));self.assertEqual(u.central_location(),self.center)
 def test_cli_checks_remote_and_keeps_project_pointer(self):
  self.init();p=self.project();u.migrate_project_pointer(p,self.bundle,self.center,True);before=(p/'COMMON_RULES.md').read_bytes()
  with patch.object(u.sys,'argv',['UpdateRules.py','--central-root',str(self.center),'--project-root',str(p)]),patch.object(u,'load_release_bundle',return_value=self.bundle) as remote,contextlib.redirect_stdout(io.StringIO()):self.assertEqual(u.main(),0);remote.assert_called_once()
  self.assertEqual(before,(p/'COMMON_RULES.md').read_bytes())


class CommittedPointerTests(unittest.TestCase):
    def test_committed_pointer_without_state_can_be_synced(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            project = root / "project"
            project.mkdir()
            (project / "AGENTS.md").write_text("RulesSource: " + u.OFFICIAL_SOURCE + "\n", encoding="utf-8")
            (project / "COMMON_RULES.md").write_text(u.POINTER_TEXT, encoding="utf-8")
            (project / "Tools").mkdir()
            updater = b"# verified updater\n"
            (project / "Tools/UpdateRules.py").write_bytes(updater)
            git_directory = project / ".git"
            git_directory.mkdir()
            center = root / "shared"
            center.mkdir()
            bundle = {"COMMON_RULES.md": rules(), "UpdateRules.py": updater}

            def git_result(path, *args):
                if args == ("rev-parse", "--show-toplevel"):
                    return str(project)
                if args == ("rev-parse", "--absolute-git-dir"):
                    return str(git_directory)
                if args == ("show", "HEAD:COMMON_RULES.md"):
                    return u.POINTER_TEXT.strip()
                return None

            with patch.object(u, "git", side_effect=git_result):
                result = u.migrate_project_pointer(project, bundle, center, apply=True)
            self.assertEqual(result["status"], "current")
            self.assertTrue(result["readbackVerified"])
            self.assertEqual((project / "COMMON_RULES.md").read_text(encoding="utf-8"), u.POINTER_TEXT)
            self.assertTrue((git_directory / "madaimnim-updater.json").is_file())

    def test_inaccessible_discovery_path_is_skipped(self):
        with patch.object(Path, "stat", side_effect=FileNotFoundError("unreadable path")):
            self.assertTrue(u.is_link(Path("unreadable")))


    def test_committed_legacy_pointer_without_state_upgrades(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            project = root / "project"
            project.mkdir()
            (project / "AGENTS.md").write_text("RulesSource: " + u.OFFICIAL_SOURCE + "\n", encoding="utf-8")
            (project / "COMMON_RULES.md").write_text(u.LEGACY_POINTER_TEXT, encoding="utf-8")
            (project / "Tools").mkdir()
            updater = b"# verified updater\n"
            (project / "Tools/UpdateRules.py").write_bytes(updater)
            git_directory = project / ".git"
            git_directory.mkdir()
            center = root / "shared"
            center.mkdir()
            bundle = {"COMMON_RULES.md": rules(), "UpdateRules.py": updater}

            def git_result(path, *args):
                if args == ("rev-parse", "--show-toplevel"):
                    return str(project)
                if args == ("rev-parse", "--absolute-git-dir"):
                    return str(git_directory)
                if args == ("show", "HEAD:COMMON_RULES.md"):
                    return u.LEGACY_POINTER_TEXT.strip()
                return None

            with patch.object(u, "git", side_effect=git_result):
                result = u.migrate_project_pointer(project, bundle, center, apply=True)
            self.assertEqual(result["status"], "updated")
            self.assertTrue(result["readbackVerified"])
            self.assertEqual((project / "COMMON_RULES.md").read_text(encoding="utf-8"), u.POINTER_TEXT)
            self.assertTrue((git_directory / "madaimnim-updater.json").is_file())

    def test_inaccessible_discovery_path_is_skipped(self):
        with patch.object(Path, "stat", side_effect=FileNotFoundError("unreadable path")):
            self.assertTrue(u.is_link(Path("unreadable")))


class OnDemandStyleTests(unittest.TestCase):
 def bundle(self):
  import hashlib
  styles={"STYLE-001.md":b"# style one", "STYLE-002.md":b"# style two"}
  manifest={"schemaVersion":1,"styles":[{"id":k[:-3],"file":k,"sha256":hashlib.sha256(v).hexdigest()} for k,v in styles.items()]}
  return {"COMMON_RULES.md":rules(),"UpdateRules.py":b"# updater","AGENTS.md":b"# maintenance","ArtStyles_manifest.json":json.dumps(manifest).encode(),**styles}
 def test_default_sync_never_installs_styles_even_if_bundle_contains_them(self):
  with tempfile.TemporaryDirectory() as directory:
   with contextlib.redirect_stdout(io.StringIO()):u.sync_central(Path(directory),self.bundle())
   self.assertFalse((Path(directory)/"ArtStyles").exists())
 def test_explicit_style_only_installs_requested_description(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory)
   with contextlib.redirect_stdout(io.StringIO()):u.sync_central(root,self.bundle(),style_ids=["STYLE-002"])
   self.assertTrue((root/"ArtStyles/STYLE-002.md").is_file())
   self.assertFalse((root/"ArtStyles/STYLE-001.md").exists())
 def test_default_network_fetch_does_not_request_style_assets(self):
  import hashlib
  bundle=self.bundle();requests=[]
  checks="".join(hashlib.sha256(v).hexdigest()+"  "+k+"\n" for k,v in bundle.items()).encode()
  class Response(io.BytesIO):
   def geturl(self):return "https://github.com/verified"
  def download(url,timeout=30):
   requests.append(url)
   if url.endswith("/releases/latest"):return Response(json.dumps({"tag_name":"rules-2026-10-30.3"}).encode())
   name=url.rsplit("/",1)[-1]
   return Response(checks if name=="SHA256SUMS.txt" else bundle[name])
  with patch.object(u,"urlopen",side_effect=download):
   result=u.load_release_bundle()
  self.assertNotIn("ArtStyles_manifest.json",result)
  self.assertFalse(any("ArtStyles" in x or "STYLE-" in x for x in requests))
  self.assertIn("AGENTS.md",result)
  requests.clear()
  with patch.object(u,"urlopen",side_effect=download):result=u.load_release_bundle(style_ids=["STYLE-002"])
  self.assertIn("STYLE-002.md",result)
  self.assertNotIn("STYLE-001.md",result)
  self.assertFalse(any("STYLE-001.md" in x for x in requests))
 def test_invalid_explicit_style_preserves_existing_cache(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory)
   with self.assertRaises(ValueError):u.sync_central(root,self.bundle(),style_ids=["STYLE-999"])
   self.assertFalse((root/"COMMON_RULES.md").exists())


class LegacyPilotPointerTests(CentralRulesTests):
 def test_exact_released_legacy_pointer_upgrades(self):
  self.init();p=self.project();u.migrate_project_pointer(p,self.bundle,self.center,True)
  (p/"COMMON_RULES.md").write_text(u.LEGACY_POINTER_TEXT,encoding="utf-8")
  result=u.migrate_project_pointer(p,self.bundle,self.center,True)
  self.assertEqual(result["status"],"updated");self.assertEqual((p/"COMMON_RULES.md").read_text(encoding="utf-8"),u.POINTER_TEXT)
 def test_edited_legacy_pointer_is_preserved(self):
  self.init();p=self.project();u.migrate_project_pointer(p,self.bundle,self.center,True)
  value=u.LEGACY_POINTER_TEXT+"private amendment\n";(p/"COMMON_RULES.md").write_text(value,encoding="utf-8")
  with self.assertRaises(ValueError):u.migrate_project_pointer(p,self.bundle,self.center,True)
  self.assertEqual((p/"COMMON_RULES.md").read_text(encoding="utf-8"),value)
