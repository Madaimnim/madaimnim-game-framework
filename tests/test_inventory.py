import json,tempfile,unittest
from pathlib import Path
from RulesSkills import temporary_inventory

class Inventory(unittest.TestCase):
 def test_source_and_scope(self):
  with tempfile.TemporaryDirectory() as root:
   project=Path(root).resolve()/"Game";project.mkdir()
   ai=project.parent/"AIWorkspace";temp=ai/"Temporary"
   author=temp/"H5"/"Project";author.mkdir(parents=True)
   (author/"data").write_bytes(b"123")
   cfg=ai/"H5Source.json"
   with self.assertRaises(FileNotFoundError):temporary_inventory(project)
   cfg.write_text("{}",encoding="utf-8")
   with self.assertRaises(ValueError):temporary_inventory(project)
   for key in ("sourceRoot","projectPath"):
    cfg.write_text(json.dumps({key:str(author)}),encoding="utf-8")
    self.assertEqual(temporary_inventory(project)[0]["status"],"protected")
    row=temporary_inventory(project,"H5")[0]
    self.assertEqual((row["status"],row["bytes"]),("protected",3))
   with self.assertRaises(ValueError):temporary_inventory(project,"..")
   (temp/"UnityLockfile").touch()
   self.assertEqual(temporary_inventory(project)[1]["status"],"protected")
   self.assertEqual((author/"data").read_bytes(),b"123")
   try:(temp/"alias").symlink_to(author,target_is_directory=True)
   except OSError:return
   alias=next(x for x in temporary_inventory(project) if x["name"]=="alias")
   self.assertEqual((alias["status"],alias["bytes"]),("incomplete",0))
 def test_target_and_pages(self):
  from RulesSkills import check_target,rule_page
  with self.assertRaises(ValueError):check_target(Path("Other/Other_Project"),"Game")
  text="規則"*3500
  self.assertEqual("".join(rule_page(text,i).split("\n",1)[1] for i in range(1,4)),text)
  with self.assertRaises(ValueError):rule_page(text,0)
 def test_library(self):
  with tempfile.TemporaryDirectory() as root:
   project=Path(root).resolve()/"Game";project.mkdir()
   ai=project.parent/"AIWorkspace";ai.mkdir()
   (ai/"H5Source.json").write_text(json.dumps({"sourceRoot":str(project/"Assets")}))
   (project/"Assets").mkdir()
   (project/"Library/H5Build/Current").mkdir(parents=True)
   nested=project/"Library/Test/Project/ProjectSettings";nested.mkdir(parents=True)
   (nested/"ProjectVersion.txt").touch()
   rows=temporary_inventory(project,area="library")
   self.assertEqual(next(x for x in rows if x["name"]=="H5Build")["status"],"protected")
   self.assertTrue(next(x for x in rows if x["name"]=="Test")["unityProjects"])
   (project/"Temp").mkdir();(project/"Temp/UnityLockfile").touch()
   self.assertTrue(all(x["status"]=="protected" for x in temporary_inventory(project,area="library")))
