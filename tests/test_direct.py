import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from html_showcase.advisor import changes
from html_showcase.renderer import render_document
from html_showcase.editor_position import position_script


class PositionTests(unittest.TestCase):
    def setUp(self):
        self.offset=dict(selector=".slide-title",index=0,x=20,y=-12)
        self.page=dict(title="内容",id="s1",layout="content")

    def test_static_and_no_editor(self):
        data=dict(title="封面",editable=False,slides=[dict(self.page,block_offsets=[self.offset])],
                  cover_offsets=[dict(self.offset,selector=".cover-title")])
        html=render_document("slide-deck",data)["html"]
        self.assertIn('[1, ".slide-title", 0, 20, -12]',html)
        self.assertIn('[0, ".cover-title", 0, 20, -12]',html)
        self.assertNotIn('hs-draft-v1',html)
        self.assertNotIn('id="hs-text-editor"',html)

    def test_position_validation(self):
        for patch in (dict(selector="script"),dict(x=5000),dict(y=float("inf")),dict(index=-1)):
            with self.assertRaises(ValueError):
                position_script([dict(block_offsets=[dict(self.offset,**patch)])])

    def test_locks(self):
        original=dict(title="封面",slides=[self.page])
        after=dict(original,slides=[dict(self.page,block_offsets=[self.offset])])
        result=changes(original,after,["data","text","page:s1"])
        self.assertEqual(result["violations"],["page:s1"])
