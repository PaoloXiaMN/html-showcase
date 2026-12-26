import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from html_showcase.mcp_server import _call_tool
from html_showcase.profiles import apply_settings, load_profile, inspect_reference
from html_showcase.projects import project
from html_showcase.library import read_json


class Profiles(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        env=patch.dict(os.environ,HTML_SHOWCASE_HOME=str(self.root/"prefs"))
        env.start()
        self.addCleanup(env.stop)
        self.deck=read_json(ROOT/"examples/studio.json")
        self.deck["cover_notes"]="INTERNAL-NOTES"
        self.deck["client"]="CLIENT-123"
        self.example=str(ROOT/"examples/night-library-profile.json")
        self.args=dict(project_dir=str(self.root/"work"),title="CONFIDENTIAL",data=self.deck,mode="quick")

    def call(self,action,**args):
        return _call_tool("design_profile",dict(action=action,**args))

    def test_private_styles_only_match_embedded_logo(self):
        import hashlib
        from html_showcase.renderer import render_document
        logo = "data:image/png;base64,AAAA"
        folder = self.root / "prefs" / "brand-styles"
        folder.mkdir(parents=True)
        css = ".slide{--local-style:1}"
        (folder / (hashlib.sha256(logo.encode()).hexdigest()+".css")).write_text(css)
        for value in (logo, logo+"AAAA", ""):
            result = render_document("slide-deck", dict(self.deck, logo=value))
            self.assertEqual(css in result["html"], value == logo)

    def test_named_revisions(self):
        self.call("save",name="夜读",source=self.example)
        self.call("save",name="夜读",inherit="夜读",settings={"title_px":31})
        self.assertEqual(self.call("list")["profiles"],["夜读"])
        self.assertEqual(load_profile("夜读")["settings"]["title_px"],31)
        self.assertEqual(self.call("restore",name="夜读",version=1)["version"],3)
        self.assertEqual(load_profile("夜读")["settings"]["title_px"],36)
        self.assertEqual(load_profile("夜读",2)["settings"]["title_px"],31)

    def test_portable(self):
        self.call("save",name="test",source=self.example,logo=str(ROOT/"assets/logo.svg"))
        out=self.root/"brand"
        self.call("export",name="test",output_dir=str(out))
        self.call("save",name="copy",source=str(out/"profile.json"))
        self.assertEqual(load_profile("test")["settings"],load_profile("copy")["settings"])
        self.assertTrue((out/"DESIGN.md").exists())
        self.assertIn("data:image/svg+xml;base64",(out/"preview.html").read_text())
        settings=inspect_reference(out/"preview.html")
        for key in ("design","design_map","margin","radius","theme","title_px","cover_px","font"):
            self.assertEqual(settings[key],read_json(Path(self.example))["settings"][key])
        with self.assertRaises(ValueError):
            self.call("export",name="copy",output_dir=str(out))

    def test_pptx(self):
        file=self.root/"theme.pptx"
        with zipfile.ZipFile(file,"w") as z:
            z.writestr("ppt/theme/theme1.xml",'''<a:theme xmlns:a="urn:example"><a:clrScheme>
            <a:accent1><a:srgbClr val="123ABC"/></a:accent1></a:clrScheme>
            <a:majorFont><a:ea typeface="宋体"/></a:majorFont></a:theme>''')
            z.writestr("ppt/slides/slide1.xml","PRIVATE")
        self.assertEqual(self.call("inspect",source=str(file))["settings"],{"accent":"#123ABC","font":"宋体"})
        self.assertFalse((self.root/"prefs").exists())

    def test_freeze_and_lock(self):
        self.call("save",name="p",source=self.example)
        project("start_project",dict(self.args,profile="p",brief={"visual":"专业克制"}))
        self.call("save",name="p",settings={"accent":"#099999"})
        args=dict(project_dir=self.args["project_dir"])
        state=project("resume_project",args)
        self.assertEqual(state["data"]["brand_theme"]["accent"],"#126454")
        self.assertEqual(state["brief"]["visual"],"专业克制")
        selected=project("propose_design",args)
        self.assertEqual(selected["proposal"]["design"],"editorial-magazine")
        self.assertEqual(selected["proposal"]["design_map"]["cover"],"chinese-modern")
        project("lock_content",dict(args,locks=["brand"]))
        with self.assertRaises(ValueError):
            project("apply_profile",dict(args,profile="p"))
        self.assertEqual(project("resume_project",args)["profile"]["version"],1)
        project("lock_content",dict(args,locks=["text","notes","data","order"]))
        project("apply_profile",dict(args,profile="p"))
        self.assertEqual(project("resume_project",args)["profile"]["version"],2)

    def test_privacy_and_learning(self):
        dirs=[]
        for i,name in enumerate(["swiss-grid","swiss-grid","ai-future"]):
            d=str(self.root/str(i))
            project("start_project",dict(self.args,project_dir=d,data=dict(self.deck,design=name)))
            dirs.append(d)
        result=self.call("learn",projects=dirs)
        self.assertFalse(result["saved"])
        self.assertEqual(result["settings"],{"design":"swiss-grid"})
        self.assertFalse((self.root/"prefs").exists())
        self.call("save",project_dir=dirs[0],name="p")
        self.assertEqual(load_profile("p")["settings"],{"design":"swiss-grid"})
        with self.assertRaises(ValueError):
            self.call("learn",projects=dirs[:1]*2)

    def test_invalid(self):
        for settings in ({"title":"secret"},{"margin":500},{"font":"Foo; color:red"},{"accent":"red"},{"design":"oops"}):
            with self.assertRaises(ValueError):
                self.call("save",name="p",settings=settings)
        with self.assertRaises(ValueError):
            self.call("save",name="../name",settings={"radius":10})

    def test_isolation(self):
        old=dict(self.deck,logo="old.png",brand_theme={"accent":"#000000"})
        result=apply_settings(old,{"accent":"#112233"})
        self.assertNotIn("logo",result)
        self.assertEqual(old["logo"],"old.png")
        self.assertEqual(result["cover_notes"],"INTERNAL-NOTES")

    def test_mcp_render(self):
        self.call("save",name="p",source=self.example)
        result=_call_tool("render_html",dict(profile="p",template="slide-deck",data=self.deck,
                          output_path=str(self.root/"out.html"),no_notes=True))
        self.assertTrue(result["ok"])
        html=Path(result["output_path"]).read_text()
        self.assertIn("padding-inline:62px",html)
        self.assertNotIn("INTERNAL-NOTES",html)
        self.assertNotIn("typography",self.deck)

    def test_profile_review(self):
        self.call("save",name="p",source=self.example)
        project("start_project",dict(self.args,profile="p"))
        args={"project_dir":self.args["project_dir"]}
        project("propose_design",dict(args,design="swiss-grid"))
        differences=project("review_project",args)["review"]["profile_differences"]
        self.assertEqual(differences,[dict(key="design",expected="editorial-magazine",actual="swiss-grid")])
