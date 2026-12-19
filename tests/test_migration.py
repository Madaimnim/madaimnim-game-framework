"""Local migration acceptance; no GitHub credentials or live client homes."""
from pathlib import Path
import hashlib
import json
import os
import subprocess as sp
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import UpdateRules as u
import RulesSkills as r
import BuildRuleSkills as b
import UserRuleSkills as skills


class Migration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack=b.package()
        cls.version=u.normalized(cls.pack["COMMON_RULES.md"])[1]

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        self.folder=self.root/"runtime"

    def install(self):
        return u.runtime(self.folder,"update",lambda:self.pack)

    def test_package(self):
        files=self.pack
        checks={name:h for h,name in (line.split() for line in files["SHA256SUMS.txt"].decode().splitlines())}
        self.assertEqual(set(files)-{"SHA256SUMS.txt"},set(checks))
        for name,h in checks.items():
            self.assertEqual(hashlib.sha256(files[name]).hexdigest(),h)
        self.assertTrue(set(u.RUNTIME_FILES)<=set(files))

    def test_mixed_versions(self):
        for key in ("RulesSkills.py","COMMON_RULES.md","UpdateRules.py","budgets.json"):
            altered=dict(self.pack)
            altered[key]=b"{}" if key=="budgets.json" else altered[key].replace(self.version.encode(),b"2000-01-01.1") if key=="UpdateRules.py" else altered[key]+b"\n# change"
            with self.subTest(key=key),self.assertRaises((KeyError,ValueError)):
                u.runtime(self.folder,"update",lambda:altered)
            self.assertFalse((self.folder/u.STATE).exists())

    def test_bad_network_unknown_data_and_old_updater(self):
        active=self.install()
        state=(self.folder/u.STATE).read_bytes()
        def fail():raise TimeoutError("offline")
        with self.assertRaises(TimeoutError):u.runtime(self.folder,"update",fail)
        self.assertEqual(state,(self.folder/u.STATE).read_bytes())
        self.assertEqual(active,u.runtime(self.folder,"offline"))
        with self.assertRaises(ValueError):u.sync_central(active,self.pack)
        with self.assertRaises(ValueError):u.sync_central(self.folder,self.pack)
        (active/"COMMON_RULES.md").write_bytes(b"manual edit")
        with self.assertRaises(ValueError):self.install()
        self.assertEqual(b"manual edit",(active/"COMMON_RULES.md").read_bytes())

    def test_preserve_nonempty_root(self):
        (self.root/"sentinel").write_bytes(b"existing")
        with self.assertRaises(ValueError):u.runtime(self.root,"update",lambda:self.pack)
        self.assertEqual([self.root/"sentinel"],list(self.root.iterdir()))

    def test_no_change_does_not_rewrite(self):
        active=self.install()
        def stamp():return {p:p.stat().st_mtime_ns for p in self.folder.rglob("*")}
        before=stamp()
        self.assertEqual(self.install(),active)
        self.assertEqual(before,stamp())

    def test_pre_commit_io_failure(self):
        active=self.install()
        state=(self.folder/u.STATE).read_bytes()
        with patch.object(u.os,"replace",side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):u._commit_state(self.folder,{"active":None})
        self.assertEqual(state,(self.folder/u.STATE).read_bytes())
        self.assertEqual(active,u.runtime(self.folder,"offline"))
        self.assertEqual([],list(self.folder.glob(".pointer-*")))

    def test_parallel_processes(self):
        active=self.install()
        code="""from pathlib import Path
import sys,UpdateRules as u
root=Path(sys.argv[1])
try:
 u.runtime(root,'update',lambda:sys.exit(9))
except RuntimeError as e:
 if 'Another update' not in str(e):raise
 print(u.runtime(root,'offline').name)
else:sys.exit(8)
"""
        with u.writer_lock(self.folder):
            procs=[sp.Popen([sys.executable,"-B","-c",code,str(self.folder)],
                            stdout=sp.PIPE,stderr=sp.PIPE,cwd=ROOT) for _ in range(6)]
            results=[(p.communicate(timeout=40),p.returncode) for p in procs]
            for (out,err),rc in results:
                self.assertEqual(rc,0,err)
                self.assertEqual(out.decode().strip(),active.name)
            with self.assertRaises(RuntimeError):skills.rollback(self.folder,True)
        self.assertEqual(active,self.install())

    def test_process_exit_releases_lock(self):
        active=self.install()
        code="""from pathlib import Path
import os,sys,UpdateRules as u
with u.writer_lock(Path(sys.argv[1])):
 os._exit(71)
"""
        run=sp.run([sys.executable,"-B","-c",code,str(self.folder)],cwd=ROOT,timeout=30)
        self.assertEqual(run.returncode,71)
        self.assertEqual(active,u.runtime(self.folder,"offline"))
        self.assertEqual(active,self.install())

    def test_actions(self):
        workflow=(ROOT/".github/workflows/publish-rules.yml").read_text("utf8")
        verify,publish=workflow.split("\n  publish:\n")
        self.assertNotIn("contents: write",verify)
        self.assertIn("needs: verify",publish)
        self.assertIn("if: github.event_name == 'workflow_dispatch' && github.ref == 'refs/heads/main' && inputs.commit == github.sha",publish)
        self.assertIn("environment: rules-release",publish)
        self.assertIn("BuildRuleSkills.package()",publish)

    def test_approval_gate_offline(self):
        import io, textwrap
        workflow=(ROOT/".github/workflows/publish-rules.yml").read_text("utf8")
        source=textwrap.dedent(workflow.split("python - <<'PY'\n")[1].split("\n          PY")[0])
        compiled=compile(source,"publish-rules.yml","exec")
        def simulate(version,heads,fail=False):
            log=[]
            def api(req,timeout):
                url=req.full_url
                if url.endswith("/commits/main"):
                    value={"sha":next(heads)}
                elif "/matching-refs/" in url:
                    value=[]
                elif url.endswith("/releases"):
                    self.assertTrue(json.loads(req.data)["draft"])
                    log.append("draft")
                    value={"id":1,"upload_url":"https://example.invalid/upload"}
                elif "example.invalid/upload" in url:
                    log.append("upload")
                    value={"size":len(req.data),"digest":"invalid" if fail else "sha256:"+r.sha(req.data)}
                elif url.endswith("/releases/1") and req.method=="PATCH":
                    log.append("release")
                    value={"html_url":"offline"}
                else:raise AssertionError(url)
                return io.BytesIO(json.dumps(value).encode())
            # Patch only the Python snippet's HTTP interface. No GitHub token or API calls.
            env=dict(APPROVED_VERSION=version,GH_TOKEN="offline",GITHUB_REPOSITORY="local/fixture",GITHUB_SHA="reviewed")
            with patch("urllib.request.urlopen",side_effect=api),patch("os.environ",env),patch("builtins.print"):
                try:exec(compiled,{})
                except SystemExit:pass
            return log
        self.assertEqual(simulate("wrong",iter([])),[])
        self.assertEqual(simulate(self.version,iter(["changed"])),[])
        self.assertNotIn("release",simulate(self.version,iter(["reviewed"]),True))
        self.assertNotIn("release",simulate(self.version,iter(["reviewed","changed"])))
        self.assertEqual(simulate(self.version,iter(["reviewed"]*2)),["draft"]+["upload"]*len(self.pack)+["release"])
