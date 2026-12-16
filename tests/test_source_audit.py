import runpy, tempfile, unittest
from pathlib import Path

audit = runpy.run_path(str(Path(__file__).resolve().parents[1]/"RuleSkills/cp-localization-audit/scripts/audit.py"))["audit"]

class SourceTests(unittest.TestCase):
    def test_scoped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            a=root/"Assets"
            a.mkdir()
            (a/"UI Shared Data.asset").write_text("%YAML\n  m_TableCollectionName: UI\n  m_TableCollectionNameGuidString: abc\n  m_Entries:\n  - m_Id: 1\n    m_Key: title\n")
            (a/"UI_en.asset").write_text("%YAML\n  m_SharedData: {guid: abc}\n  m_LocaleId: en\n  m_TableData:\n  - m_Id: 1\n    m_Localized: Title\n")
            def run(): return audit(root,False,"UI",["Assets/test.prefab","Assets/choice_copy.csv"])
            csv=a/"choice_copy.csv"
            csv.write_text("textKey\ntitle\n")
            prefab=a/"test.prefab"
            good="%YAML\n--- !u!114 &1\n  m_GameObject: {fileID: 1}\n  m_TableCollectionName: GUID:abc\n  m_TableEntryReference:\n    m_KeyId: 1\n"
            prefab.write_text(good)
            self.assertFalse(run()["issues"]+run()["gaps"])
            for bad in (good.replace("abc","def"),good.replace("KeyId: 1","KeyId: 0\n    m_Key: missing")):
                prefab.write_text(bad)
                self.assertTrue(run()["issues"])
            prefab.write_text(good)
            for bad in ("textKey\nmissing\n","eng\nTitle\n"):
                csv.write_text(bad)
                self.assertTrue(run()["issues"])
            csv.write_text("textKey\ntitle\n")
            prefab.write_text(good+good[good.index("  m_TableCollectionName:"):].replace("abc","def"))
            self.assertTrue(run()["issues"])
            prefab.write_text(good)
            t=a/"Tables"
            t.mkdir()
            for asset in a.glob("*.asset"): asset.rename(t/asset.name)
            limited=audit(root,False,"UI",["Assets/test.prefab"],"Assets/Tables")
            self.assertFalse(limited["issues"]+limited["gaps"])
            csv.unlink()
            self.assertTrue(run()["gaps"])
