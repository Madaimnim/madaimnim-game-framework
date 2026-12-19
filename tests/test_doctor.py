import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import RulesSkills as r


class DoctorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.homes = {k: self.work / k for k in ("codex", "claude")}
        self.project = self.work / "work" / "project"
        self.project.mkdir(parents=True)
        for home in self.homes.values():
            (home / "skills").mkdir(parents=True)
        for directory in [self.homes["codex"], self.project.parent, self.project]:
            (directory / "AGENTS.md").write_bytes(b"a\r\n")
        (self.project / "PROJECT_RULES.md").write_bytes(b"abc")
        self.budget = json.loads((ROOT / "budgets.json").read_bytes())
        mf = ROOT / "RuleSkills/manifest.json"
        self.manifest = json.loads(mf.read_bytes())
        self.lock = dict(version=self.manifest["rulesVersion"], manifestSha256=r.sha(mf.read_bytes()),
                         private=[], overrides={})
        self.saved = {x["name"]: r.doctor_tree(mf.parent / x["name"]) for x in self.manifest["skills"]}
        self.key = "cp-build-release"

    def audit(self):
        with patch.object(r, "doctor_vault", return_value=("abc", self.lock, self.saved)):
            return r.doctor(ROOT, self.project, self.budget, self.work, self.homes)

    def test_measure_without_writing(self):
        def snapshot():
            return {p: p.stat().st_mtime_ns for p in self.work.rglob("*")}
        before = snapshot()
        data = self.audit()
        self.assertEqual(before, snapshot())
        self.assertFalse(data["errors"])
        m = data["measured"]
        self.assertEqual(m["subtotal/h5/funplay"], 9 + m["core"] + m["scope/h5/funplay"])
        self.assertLess(m["scope/h5/funplay"], m["module/build-release"])

    def test_over_limit_is_advisory(self):
        self.budget["limits"]["projectRules"] = 2
        data = self.audit()
        self.assertIn("projectRules 3>2", data["review"])
        self.assertFalse(data["errors"])

    def test_installation_is_measured_live(self):
        for name, content in self.saved[self.key].items():
            f = self.homes["codex"] / "skills" / self.key / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(content)
        row = self.audit()["skills"][self.key]
        self.assertEqual((row["codex"], row["claude"]), ("match", "missing"))
        f.write_bytes(b"changed")
        self.assertEqual(self.audit()["skills"][self.key]["codex"], "diff")

    def test_extension_base_and_unregistered_changes(self):
        data = self.saved[self.key]
        data["SKILL.md"] += b"\nextra\n"
        self.assertIn(self.key + " drift", self.audit()["errors"])
        self.lock["overrides"][self.key] = dict(sha256=r.sha(data["SKILL.md"]), purpose="test")
        self.assertEqual(self.audit()["skills"][self.key]["source"], "extension")
        self.lock["version"] = "older"
        self.assertEqual(self.audit()["skills"][self.key]["source"], "rebase")
        data["SKILL.md"] += b"unreviewed"
        self.assertIn(self.key + " unreviewed", self.audit()["errors"])

    def test_conflict_and_orphan(self):
        self.lock["private"].append(self.key)
        (self.homes["claude"] / "skills/cp-orphan").mkdir()
        errors = self.audit()["errors"]
        self.assertIn(self.key + " conflict", errors)
        self.assertIn("cp-orphan orphan", errors)

    def test_invalid_reference(self):
        text, version = r.body(ROOT)
        self.manifest["skills"][0]["selectors"][0]["headings"] = ["absent"]
        with self.assertRaisesRegex(ValueError, "Missing subsection"):
            r.validate(text, version, self.manifest)

    def test_missing_project_rules_does_not_pass(self):
        (self.project / "PROJECT_RULES.md").unlink()
        with self.assertRaisesRegex(ValueError, "exactly one"):
            self.audit()


    def test_installer_ownership_is_distinct_from_vault_match(self):
        home = self.homes["codex"]
        files = {}
        for name, content in self.saved[self.key].items():
            rel = self.key + "/" + name
            f = home / "skills" / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(content)
            files[rel] = r.sha(content)
        result = self.audit()
        self.assertEqual(result["skills"][self.key]["codex"], "match")
        self.assertIn(self.key, result["installer"]["codex"]["ownershipConflicts"])
        (home / "crazyplay-skills-installed.json").write_text(json.dumps({"files": files}))
        self.assertEqual(self.audit()["installer"]["codex"]["ownershipConflicts"], [])
