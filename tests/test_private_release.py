import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import UpdateRules as u
import RulesSkills as r
import UserRuleSkills as users


class PrivateReleaseTests(unittest.TestCase):
    def setUp(self):
        self.text, self.version = r.body(ROOT)
        self.files = {k: (ROOT / k).read_bytes() for k in ("COMMON_RULES.md","AGENTS.md","UpdateRules.py")}
        self.files["SHA256SUMS.txt"] = "".join(r.sha(v)+"  "+k+"\n" for k,v in self.files.items()).encode()
        self.meta = {"tag_name":"rules-"+self.version,"assets":[
            {"name":k,"id":i,"size":len(v)} for i,(k,v) in enumerate(self.files.items(),1)]}
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.calls = []
        mock = patch.object(u.subprocess,"run",side_effect=self.api)
        mock.start()
        self.addCleanup(mock.stop)

    def api(self,args,**kwargs):
        self.calls.append(args)
        self.assertEqual(args[:4],["gh","api","--hostname","github.com"])
        url = args[4]
        self.assertTrue(url.startswith("repos/Madaimnim/madaimnim-game-framework/releases/"))
        if "/assets/" in url:
            self.assertIn("Accept: application/octet-stream",args)
            data=list(self.files.values())[int(url.split("/")[-1])-1]
        else:
            data=json.dumps(self.meta).encode()
        return subprocess.CompletedProcess(args,0,data,b"")

    def test_fallback_on_private_repository(self):
        with patch.object(u,"urlopen",side_effect=HTTPError("",404,"private",{},None)):
            self.assertEqual(u.load_release_bundle()["COMMON_RULES.md"],self.files["COMMON_RULES.md"])
        self.assertEqual(len(self.calls),5)

    def test_unauthorized_never_writes(self):
        with patch.object(u.subprocess,"run",return_value=subprocess.CompletedProcess([],1,b"",b"hidden")):
            with self.assertRaisesRegex(ValueError,"read access"):
                u.load_release_bundle(authenticated=True)
        self.assertEqual(list(self.root.iterdir()),[])

    def test_wrong_tag_or_draft(self):
        with self.assertRaises(ValueError):u.release_reader("2000-01-01.1",True)
        self.meta["draft"]=True
        with self.assertRaises(ValueError):u.release_reader(authenticated=True)

    def test_duplicate_asset(self):
        self.meta["assets"].append(self.meta["assets"][0])
        with self.assertRaises(ValueError):u.load_release_bundle(authenticated=True)

    def test_checksum_and_size(self):
        self.files["COMMON_RULES.md"]=b"X"+self.files["COMMON_RULES.md"][1:]
        with self.assertRaisesRegex(ValueError,"checksum"):u.load_release_bundle(authenticated=True)
        self.files["COMMON_RULES.md"]+=b"x"
        with self.assertRaisesRegex(ValueError,"Incomplete"):u.load_release_bundle(authenticated=True)

    def test_verify_does_not_write_even_on_mismatch(self):
        args=["UpdateRules.py","--central-root",str(self.root),"--verify-only","--authenticated"]
        for extra,result in [(b"",0),(b"extra",1)]:
            f=self.root/"COMMON_RULES.md"
            f.write_bytes(self.files[f.name]+extra)
            before=(f.read_bytes(),f.stat().st_mtime_ns)
            with patch.object(sys,"argv",args),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(u.main(),result)
            self.assertEqual(before,(f.read_bytes(),f.stat().st_mtime_ns))
            self.assertEqual(list(self.root.iterdir()),[f])

    def test_mixed_verification_rejected(self):
        with patch.object(sys,"argv",["UpdateRules.py","--verify-only","--apply"]),contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(u.main(),1)
        self.assertFalse(self.calls)


class MigrationTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.text,self.version=r.body(ROOT)
        self.assets={k:(ROOT/k).read_bytes() for k in ("RulesSkills.zip","RulesSkills.py")}
        m,files,raw=r.unpack(self.text,self.version,self.assets)
        self.saved={x["name"]:r.doctor_tree(ROOT/"RuleSkills"/x["name"]) for x in m["skills"]}
        self.key="cp-build-release"
        self.saved[self.key]["SKILL.md"]+=b"\nreviewed\n"
        self.saved["cp-fmv-framework"]={"SKILL.md":b"private","scripts/check.py":b"# test"}
        self.commit="1"*40
        self.lock=dict(version=self.version,repository=r.REPOSITORY.split("github.com/")[1],
                       manifestSha256=r.sha(raw),private=["cp-fmv-framework"],overrides={
                        self.key:dict(purpose="test",sha256=r.sha(self.saved[self.key]["SKILL.md"]))})
        mock=patch.object(r,"doctor_vault",return_value=(self.commit,self.lock,self.saved))
        mock.start()
        self.addCleanup(mock.stop)

    def deploy(self):
        return users.sync(self.home,self.text,self.version,self.assets,True,vault=self.home,commit=self.commit)

    def test_restore_and_no_residue(self):
        self.deploy()
        self.assertTrue(self.deploy()["unchanged"])
        with self.assertRaises(ValueError):users.sync(self.home,self.text,self.version,self.assets,True)
        users.rollback(self.home,True)
        self.assertEqual(list(self.home.iterdir()),[])

    def test_modified_install_protected(self):
        self.deploy()
        f=self.home/"skills"/self.key/"SKILL.md"
        f.write_bytes(b"local")
        with self.assertRaises(ValueError):self.deploy()
        with self.assertRaises(ValueError):users.rollback(self.home,True)
        self.assertEqual(f.read_bytes(),b"local")

    def test_stale_base_and_unknown_edits(self):
        self.lock["version"]="old"
        with self.assertRaisesRegex(ValueError,"Rebase"):self.deploy()
        self.lock["version"]=self.version
        self.saved[self.key]["SKILL.md"]=b"other"
        with self.assertRaisesRegex(ValueError,"Unreviewed"):self.deploy()
        self.assertFalse(list(self.home.iterdir()))

    def test_required_route_missing_even_under_budget(self):
        budget=json.loads((ROOT/"budgets.json").read_bytes())
        budget["limits"]["scope"]=99999
        original=r.build_scope
        def omit(*args):
            return original(*args).replace("H5 啟動容量與縮包","removed")
        with patch.object(r,"build_scope",side_effect=omit):
            result=r.doctor(ROOT,None,budget,None,{})
        self.assertTrue(any("h5/funplay missing" in e for e in result["errors"]))

    def test_pages_preserve_payload(self):
        mf=json.loads((ROOT/"RuleSkills/manifest.json").read_bytes())
        for item in mf["skills"]:
            if item["module"]=="catalog":continue
            text=r.read_module(self.text,mf,item["module"])
            count=(len(text)+r.PAGE_SIZE-1)//r.PAGE_SIZE
            self.assertEqual("".join(r.rule_page(text,i).split("\n",1)[1] for i in range(1,count+1)),text)

    def test_install_failure_cleanup_keeps_unrelated_file(self):
        keep=self.home/"other"
        keep.write_bytes(b"keep")
        with patch.object(users,"write_state",side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):self.deploy()
        self.assertEqual([keep],list(self.home.iterdir()))
        self.assertEqual(keep.read_bytes(),b"keep")

    def test_both_cli_targets_and_rollback(self):
        checks={k:r.sha(b) for k,b in self.assets.items()}
        checks["UserRuleSkills.py"]=r.sha((ROOT/"UserRuleSkills.py").read_bytes())
        for option in ("--codex-home","--claude-home"):
            start=["UserRuleSkills.py","--central-root",str(ROOT),option,str(self.home)]
            with patch.object(u,"release_reader",return_value=("rules-"+self.version,checks,self.assets.__getitem__)),contextlib.redirect_stdout(io.StringIO()):
                with patch.object(sys,"argv",start+["sync","--authenticated","--vault",str(self.home),"--commit",self.commit,"--apply"]):
                    self.assertEqual(users.main(),0)
                self.assertTrue((self.home/"skills"/self.key/"SKILL.md").exists())
                with patch.object(sys,"argv",start+["rollback","--apply"]):
                    self.assertEqual(users.main(),0)
                self.assertEqual([],list(self.home.iterdir()))

    def test_release_self_check_cannot_be_bypassed(self):
        args=["UserRuleSkills.py","--central-root",str(ROOT),"--codex-home",str(self.home),"sync","--authenticated","--apply"]
        with patch.object(u,"release_reader",return_value=("rules-"+self.version,{},None)),patch.object(sys,"argv",args),contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(users.main(),1)
        self.assertEqual([],list(self.home.iterdir()))

    def test_trial_requires_pinned_source_and_older_version(self):
        with patch.object(u,"release_reader") as network:
            with self.assertRaisesRegex(ValueError,"Pin|pin"):
                users.trial(self.home,"2"*40,"2026-01-01.1","codex")
            with self.assertRaisesRegex(ValueError,"prior release"):
                users.trial(self.home,self.commit,self.version,"claude")
            network.assert_not_called()

    def test_trial_rejects_version_confusion_without_touching_user(self):
        f=self.home/"sentinel"
        f.write_bytes(b"original")
        with patch.object(u,"release_reader",return_value=(
                "rules-2025-01-01.1",{},lambda name:self.text.encode())):
            with self.assertRaisesRegex(ValueError,"version mismatch"):
                users.trial(self.home,self.commit,"2025-01-01.1","codex")
        self.assertEqual(list(self.home.iterdir()),[f])
        self.assertEqual(f.read_bytes(),b"original")

    def test_stale_ledger_version_with_identical_files(self):
        self.deploy()
        state=users.load_state(self.home)
        state["version"]="older"
        users.write_state(self.home,state)
        stamps={f:f.stat().st_mtime_ns for f in (self.home/"skills").rglob("*") if f.is_file()}
        self.deploy()
        self.assertEqual(users.load_state(self.home)["version"],self.version)
        self.assertEqual(stamps,{f:f.stat().st_mtime_ns for f in stamps})
        self.assertTrue(self.deploy()["unchanged"])
        users.rollback(self.home,True)
        self.assertEqual(users.load_state(self.home)["version"],"older")
