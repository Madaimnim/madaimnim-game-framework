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
