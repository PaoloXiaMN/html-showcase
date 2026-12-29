"""Image composition, provenance, delivery boundaries and director integration."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from html_showcase.editor_sync import extract_edited_data
from html_showcase.mcp_server import _call_tool
from html_showcase.renderer import render_document
from html_showcase.workflow import deliver
from html_showcase.photos import COMPOSITIONS

class PhotoTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.photo=dict(src='night/street.jpg',alt='夜色',origin='ai',credit='示例')
        self.data=dict(title='示例',slides=[dict(layout='photo',title='街角',photos=[self.photo])])

    def call(self,op,**args):
        return _call_tool('manage_project',dict(project_dir=str(self.root/'project'),operation=op,**args))

    def render(self,**opts):
        return render_document('slide-deck',dict(self.data,**opts),base_dir=str(ROOT/'examples'))

    def test_compositions(self):
        for mode in COMPOSITIONS:
            s=self.data['slides'][0]
            s.update(composition=mode,metric=dict(value="38"),photos=[self.photo]*(2 if mode in ('storyboard','compare') else 1))
            r=self.render()
            self.assertTrue(r["ok"],r["errors"])
            self.assertIn('ph-'+mode,r['html'])
            self.assertEqual(r['embedded_images'],len(s['photos']))
        s.update(composition="compare",photos=[self.photo])
        with self.assertRaises(ValueError): self.render()

    def test_invalid_inputs(self):
        for key,value in [('zoom',8),('mask',-2),('origin','unverified'),('src','https://example.com/test.png')]:
            with self.subTest(key=key):
                self.data['slides'][0]['photos']=[dict(self.photo,**{key:value})]
                with self.assertRaises(ValueError): self.render()

    def test_client_private_metadata(self):
        self.photo.update(prompt="私人提示词",internal="业务摘录",tags=["内部标签"])
        self.data['slides'][0].update(image_brief="机密说明")
        r=self.render(include_notes=False)
        self.assertTrue(r['ok'])
        for word in ('机密说明','私人提示词','业务摘录','内部标签','night/street.jpg'):
            self.assertNotIn(word,r['html'])
        self.assertIn('AI 概念图',r['html'])
        self.assertEqual(r['html'].count('data:image/jpeg;base64,'),1)

    def test_missing_and_misrepresented(self):
        self.data['slides'][0]['title']='客户案例'
        self.assertEqual(self.render()['preflight']['images']['status'],'review')
        for pics in ([self.photo],[]):
            self.data['slides'][0]['photos']=pics
            out=self.root/'client.html'
            res=deliver(dict(template='slide-deck',data=self.data,base_dir=str(ROOT/'examples'),no_notes=True,
                             no_date_stamp=True,output_path=str(out),export='pdf',force_export=True))
            self.assertTrue(res['export_blocked'])
            self.assertFalse(out.exists())

    def test_saved_client_check(self):
        from html_showcase.workflow import export_checked
        path=self.root/'changed.html'
        path.write_text(self.render(include_notes=False)['html'].replace('街角','客户案例'))
        res=export_checked(dict(html_path=str(path),format='pdf',force_export=True))
        self.assertTrue(res['export_blocked'])
        self.assertTrue(res['preflight']['blocked_images'])

    def test_client_roundtrip(self):
        s=self.data['slides'][0]
        s.update(composition="compare",photos=[self.photo,dict(self.photo,src='night/reader.jpg')])
        path=self.root/'file.html'
        path.write_text(self.render(include_notes=False)['html'])
        merged=extract_edited_data(str(path),self.data)['data']
        a,b=merged['slides'][0]['photos']
        self.assertNotEqual(a['src'],b['src'])
        self.assertTrue(render_document('slide-deck',merged)['ok'])

    def test_director_and_library(self):
        deck=dict(title='活动',slides=[dict(layout='cover',title='城市夜读',id='front'),
             dict(title='窗边阅读',id='story'),dict(title='客户案例',id='real'),dict(title='产品截图',id='product'),
             dict(title='原图表',id='chart',chart=dict(type='bar',items=[dict(value=4,label='A')]))])
        self.call('start_project',mode='quick',data=deck,title='活动')
        folder=self.root/'project'/'assets'
        shutil.copy(ROOT/'examples/night/street.jpg',folder/'street.jpg')
        assets=[dict(file='street.jpg',tags=['夜读'],origin='ai',credit='示例',alt='街角')]
        plan=self.call('visual_director',density=1,assets=assets,art_direction='电影夜景')
        self.assertEqual([r['action'] for r in plan['plan']],['match','generate','request-original','request-original','keep'])
        self.assertIn('电影夜景',plan['plan'][1]['prompt'])
        self.assertNotIn('photos',self.call('resume_project')['data']['slides'][0])
        shutil.copy(ROOT/'examples/night/reader.jpg',folder/'reader.jpg')
        assets.append(dict(file='reader.jpg',slide_id='story',origin='ai',credit='示例',alt='读者'))
        result=self.call('visual_director',assets=assets,apply=True,density=1)
        self.assertTrue(result['applied'])
        self.assertTrue((folder/'visual-library.json').exists())
        saved=self.call('resume_project')['data']
        self.assertEqual(saved['slides'][1]['layout'],'photo')
        self.assertEqual(saved['slides'][4],deck['slides'][4])
        self.assertTrue(render_document('slide-deck',dict(saved,include_notes=False))['ok'])
        self.assertEqual(len(self.call('visual_director')['library']),2)

    def test_page_lock_and_library_boundary(self):
        self.call('start_project',mode='quick',title='稿',data=dict(title='稿',slides=[dict(title='夜读',id='s')]))
        self.call('lock_content',locks=['page:s'])
        self.assertEqual(self.call('visual_director',density=1)['plan'][0]['action'],'keep')
        with self.assertRaises(ValueError):
            self.call('visual_director',assets=[dict(file='../deck.json',origin='ai')])

    def test_copy_review_is_advisory(self):
        from copy import deepcopy
        from html_showcase.preflight import inspect_saved,markdown
        self.data['slides']=[
            dict(title='赋能门店',lead='不是数量，而是时间',notes='赋能'),
            dict(title='八点才下地铁',lead='八点才下地铁。',bullets=['不仅要开门，更是要有人值班','“全面升级”']),
            dict(title='核对参数',cards=[dict(title='选料',desc='众所周知，参数要填全')])]
        before=deepcopy(self.data)
        r=self.render()
        self.assertTrue(r['ok'])
        check=r['preflight']['copy']
        self.assertEqual([(f['type'],f['pages']) for f in check['findings']],
                         [('vague',[2]),('echo',[3]),('preamble',[4]),('contrast',[2,3])])
        self.assertIn('cards[1].desc',markdown({'内部版':r['preflight']}))
        self.assertEqual(check,inspect_saved(r['html'])['copy'])
        self.assertEqual(self.data,before)

    def test_director_prefers_original_and_skips_filler(self):
        deck=dict(title='稿',slides=[dict(title='总结'),dict(title='逛书店'),dict(title='放回书架')])
        self.call('start_project',mode='quick',data=deck,title='稿')
        assets=[]
        for origin in ('ai','real'):
            shutil.copy(ROOT/'examples/night/street.jpg',self.root/'project/assets'/(origin+'.jpg'))
            assets.append(dict(file=origin+'.jpg',tags=['书店'],origin=origin))
        rows=self.call('visual_director',density=1,assets=assets)['plan']
        self.assertEqual(rows[0]['action'],'keep')
        self.assertEqual(rows[1]['file'],'real.jpg')
        self.assertIn('现场原有光线',rows[2]['prompt'])
        custom=self.call('visual_director',density=1,art_direction='手绘版画')['plan']
        self.assertNotIn('日常抓拍',custom[2]['prompt'])

    def test_business_defaults_and_overrides(self):
        from html_showcase.advisor import business_default
        deck=dict(title="工业视觉检测",slides=[dict(title="一键搞定漏检")])
        self.assertEqual(business_default(deck)["design"],"executive-tech")
        self.assertEqual(business_default(dict(deck,title="工业部署架构"))["design"],"engineering-blueprint")
        self.assertEqual(business_default(dict(deck,title="产品发布"))["design"],"product-keynote")
        self.assertEqual(business_default(dict(deck,design="warm-human"))["design"],"warm-human")
        self.assertNotIn("design",business_default(dict(deck,brand_theme={"base":"editorial"})))
        self.assertNotIn("design",deck)
        r=render_document("slide-deck",deck)
        self.assertEqual(r["theme"],"consulting-navy")
        self.assertEqual(r["preflight"]["copy"]["findings"][0]["type"],"business-tone")
        self.assertEqual(render_document("slide-deck",deck,theme="editorial")["theme"],"editorial")
        self.assertEqual(render_document("slide-deck",dict(deck,title="城市夜读"))["theme"],"editorial")

    def test_business_project_photos(self):
        deck=dict(title='工业检测',slides=[dict(title='工位布局'),dict(title='实机截图')])
        self.call('start_project',mode='quick',data=deck,title='工业检测')
        self.assertEqual(self.call('resume_project')['data']['design'],'executive-tech')
        rows=self.call('visual_director',density=1)['plan']
        self.assertIn('企业级科技摄影',rows[0]['prompt'])
        self.assertNotIn('日常抓拍',rows[0]['prompt'])
        self.assertEqual(rows[1]['action'],'request-original')
        custom=self.call('visual_director',density=1,art_direction='铅笔线稿')['plan']
        self.assertIn('铅笔线稿',custom[0]['prompt'])
        self.assertNotIn('企业级科技摄影',custom[0]['prompt'])
