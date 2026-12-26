"""Run offline editor round trips in real Chrome, including the downloaded bytes."""
import base64
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from html_showcase.exporter import _chrome_dump_dom, find_chrome
from html_showcase.editor_sync import extract_edited_data
from html_showcase.renderer import render_document

PROBE = """
<script>
window.addEventListener('load',async () => {
  try {
    const check = (test,msg) => {if (!test) throw Error(msg)};
    const q = s => document.querySelector('#hs-editor').shadowRoot.querySelector(s);
    check(document.querySelector('#hs-editor').getBoundingClientRect().right <= innerWidth,'width');
    const target = document.querySelector('.cover-title, #example strong');
    const before = target.textContent;
    q('#open').click();
    target.click();
    const f = q('textarea');
    check(q('section').getBoundingClientRect().left>=0,'panel');
    check(!f.hidden && f.value === before,'selection');
    const write = value => {f.value=value; f.dispatchEvent(new Event('input'))};
    write('测试 <b> & 中文');
    f.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',composed:true,bubbles:true}));
    check(!document.querySelector('.slide') || target.closest('.slide.active'),'navigation');
    check(target.textContent === f.value && !target.querySelector('b'),'preview');
    q('#undo').click();
    check(target.textContent===before,'undo');
    q('#redo').click();
    check(target.textContent==='测试 <b> & 中文','redo');
    target.click(); write('取消');
    f.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',composed:true,bubbles:true}));
    check(target.textContent==='测试 <b> & 中文','cancel');
    let blob;
    URL.createObjectURL = b => {blob=b;return 'blob:test'};
    HTMLAnchorElement.prototype.click = () => {};
    q('#save').click();
    const html = await blob.text();
    const doc = new DOMParser().parseFromString(html,'text/html');
    check(!doc.querySelector('#hs-editor,[data-hs-picked],[data-hs-editing]'),'transient UI');
    check(doc.querySelector('.cover-title, #example strong').textContent===target.textContent,'saved');
    check(!doc.querySelector('.jump-title') || doc.querySelector('.jump-title').textContent===target.textContent,'index');
    document.body.dataset.result = btoa(unescape(encodeURIComponent(html)));
  } catch(err) { document.body.dataset.failure = err.message; }
});
</script>"""
REOPEN = """
<script>
window.addEventListener('load',()=>{
 const title=document.querySelector('.cover-title, #example strong');
 if(title.textContent!=='测试 <b> & 中文' || !document.querySelector('#hs-editor')) return;
 if(document.querySelector('.slide')){
   window.deckJump(1);
   if(!document.querySelector('.slide[data-index="1"].active')) return;
 } else if(title.parentElement.textContent!=='前测试 <b> & 中文后') return;
 document.body.dataset.reopened='yes';
});
</script>"""

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/"test.html"
        for kind, data in [('slide-deck',dict(title='初稿',slides=[dict(layout='content',title='正文',bullets=['说明'])])),
                           ('freeform',dict(title='页面',html='<p id="example">前<strong>初稿</strong>后</p>'))]:
            html = render_document(kind,data)['html']
            assert 'id="hs-text-editor"' not in render_document(kind,dict(data,editable=False))['html']
            def run(content,probe):
                path.write_text(content.replace('</head>',probe+'</head>',1))
                return _chrome_dump_dom(find_chrome(),path.as_uri()+'?edit=1',width,800,folder+'/profile')
            for width in (390,1280):
                result=run(html,PROBE)
                assert 'data-result=' in result, re.findall('<body[^>]*>',result)[:1]
            match=re.search('data-result="([^"]+)"',result)
            assert match, re.findall('<body[^>]*>',result)[:1]
            saved=base64.b64decode(match[1]).decode()
            saved=saved.replace(PROBE.strip(),'')
            assert 'data-reopened="yes"' in run(saved,REOPEN)
            print("PASS edit, undo, save and reopen",kind)

        # Full layout studio, block cloning, speaker notes, live gate & JSON round-trip
        STUDIO_PROBE = """
<script>
window.addEventListener('load', async () => {
  try {
    const check = (ok, msg) => { if (!ok) throw Error(msg); };
    const q = s => document.querySelector('#hs-editor').shadowRoot.querySelector(s);
    window.deckJump(1);
    q('#open').click();
    check(!q('#gate').hidden && q('#gate').textContent.includes('排版'),'live gate active');
    check(!q('#colsRow').hidden,'cards cols row visible');

    // 1. Clone a card block, edit it, and test undo/redo
    const cardTitle = document.querySelector('.slide.active [data-card-grid] .card-title span');
    cardTitle.click();
    check(!q('#blockBar').hidden,'block bar visible');
    q('#blkAdd').click();
    check(document.querySelectorAll('.slide.active [data-card-grid] > .card').length === 3,'card cloned');
    q('#undo').click();
    check(document.querySelectorAll('.slide.active [data-card-grid] > .card').length === 2,'undo clone');
    q('#redo').click();
    check(document.querySelectorAll('.slide.active [data-card-grid] > .card').length === 3,'redo clone');
    q('#colsBar button[data-cols="2"]').click();
    q('#titleDown').click();
    q('#compactBtn').click();

    // 2. Jump to split slide & tune two-column swap + ratio + speaker note
    window.deckJump(2);
    check(!q('#splitRow').hidden,'split row visible');
    q('#swapBtn').click();
    q('#ratioBar button[data-ratio="58:42"]').click();

    const nf = q('#noteField');
    nf.focus();
    nf.value = '浏览器内更新后的讲稿';
    nf.dispatchEvent(new Event('input'));
    nf.dispatchEvent(new Event('blur'));
    check(window.__hsDeck.getNote(2) === '浏览器内更新后的讲稿','live note bridge');

    // 3. Export JSON & Save HTML
    const blobs = [];
    URL.createObjectURL = b => { blobs.push(b); return 'blob:test'; };
    HTMLAnchorElement.prototype.click = () => {};
    q('#exportJson').click();
    q('#save').click();
    check(blobs.length === 2,'exported json and html');
    const jsonText = await blobs[0].text();
    const htmlText = await blobs[1].text();
    document.body.dataset.exportedJson = btoa(unescape(encodeURIComponent(jsonText)));
    document.body.dataset.savedHtml = btoa(unescape(encodeURIComponent(htmlText)));
  } catch (err) {
    document.body.dataset.studioFailure = err.message;
  }
});
</script>"""
        studio_deck = dict(
            title='排版测试',
            slides=[
                dict(
                    id='s-cards',
                    layout='content',
                    title='卡片网格页',
                    cards=[dict(title='卡一', body='内容一'), dict(title='卡二', body='内容二')],
                    notes='第一页讲稿',
                ),
                dict(
                    id='s-split',
                    layout='media-split',
                    title='双栏图文页',
                    media='data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=',
                    bullets=['右侧要点一', '右侧要点二'],
                    notes='原始讲稿',
                ),
            ],
        )
        studio_out = run(render_document('slide-deck', studio_deck)['html'], STUDIO_PROBE)
        assert 'data-exported-json=' in studio_out, re.findall('<body[^>]*>', studio_out)[:1]
        import json as _json
        exported_json = _json.loads(base64.b64decode(re.search('data-exported-json="([^"]+)"', studio_out)[1]).decode())
        s0, s1 = exported_json['slides']
        assert len(s0['cards']) == 3 and s0['cards_layout'] == '2'
        assert s0['compact'] is True and isinstance(s0['title_px'], int)
        assert s1['swap_cols'] is True and s1['split_ratio'] == '58:42' and s1['notes'] == '浏览器内更新后的讲稿'
        assert render_document('slide-deck', exported_json)['ok']

        saved_html = base64.b64decode(re.search('data-saved-html="([^"]+)"', studio_out)[1]).decode()
        saved_html = saved_html.replace(STUDIO_PROBE.strip(), '')
        saved_path = Path(folder) / 'studio-saved.html'
        saved_path.write_text(saved_html, encoding='utf-8')
        synced_slides = extract_edited_data(str(saved_path))['data']['slides']
        assert len(synced_slides[0]['cards']) == 3 and synced_slides[1]['split_ratio'] == '58:42'
        assert synced_slides[1]['notes'] == '浏览器内更新后的讲稿'
        print("PASS layout studio, block clone, notes, live gate & HTML->JSON sync")

        # v1.9.3: Hotspot pin click-to-place, chart mini-table live redraw, and facts ledger preserving {{bindings}}
        V193_PROBE = """
<script>
window.addEventListener('load', async () => {
  try {
    const check = (ok, msg) => { if (!ok) throw Error(msg); };
    const q = s => document.querySelector('#hs-editor').shadowRoot.querySelector(s);

    // Slide 1 (index 1): Product screenshot walkthrough pins
    window.deckJump(1);
    q('#open').click();
    check(!q('#pinBox').hidden, 'pinBox visible on walkthrough photo');
    const photo = document.querySelector('.slide.active .walk-photo');
    const rect = photo.getBoundingClientRect();
    // Select pin 2 and click at (75%, 25%) of photo
    q('#pinList').children[1].click();
    photo.dispatchEvent(new MouseEvent('click', {
      bubbles: true, cancelable: true,
      clientX: rect.left + rect.width * 0.75,
      clientY: rect.top + rect.height * 0.25
    }));
    const pin2 = photo.querySelectorAll('.walk-pin')[1];
    check(Math.abs(parseFloat(pin2.style.getPropertyValue('--x')) - 75) <= 1, 'pin2 x placed');
    check(Math.abs(parseFloat(pin2.style.getPropertyValue('--y')) - 25) <= 1, 'pin2 y placed');

    // Slide 2 (index 2): Comparison .biz-bars chart mini-table live redraw + facts ledger
    window.deckJump(2);
    check(!q('#chartWrap').hidden, 'chartWrap visible on comparison bars');
    const numInputs = q('#chartRows').querySelectorAll('input[type="number"]');
    check(numInputs.length === 2, 'two bar inputs');
    numInputs[0].value = '20';
    numInputs[0].dispatchEvent(new Event('change'));
    numInputs[1].value = '4';
    numInputs[1].dispatchEvent(new Event('change'));
    check(document.querySelector('.slide.active .biz-num').textContent.trim() === '-80.0%', 'live biz-num change');

    // Facts ledger: update baseline fact without losing {{hours_before}} binding on slide 2 title
    check(!q('#factsWrap').hidden, 'factsWrap visible');
    const factInputs = q('#factsRows').querySelectorAll('.fact-card input');
    factInputs[0].value = '16';
    factInputs[0].dispatchEvent(new Event('change'));

    let exportedBlob;
    URL.createObjectURL = b => { exportedBlob = b; return 'blob:v193'; };
    HTMLAnchorElement.prototype.click = () => {};
    q('#exportJson').click();
    const jsonText = await exportedBlob.text();
    document.body.dataset.v193Json = btoa(unescape(encodeURIComponent(jsonText)));
  } catch (err) {
    document.body.dataset.v193Failure = err.message;
  }
});
</script>"""
        v193_deck = dict(
            title='热点与图表联动测试',
            facts=dict(
                hours_before=dict(value=12, unit='小时', status='measured', source='纪要#1'),
            ),
            slides=[
                dict(
                    id='s-pins',
                    layout='product-focus',
                    title='产品热点页',
                    subtitle='点击打标',
                    walkthrough=True,
                    image='data:image/svg+xml;base64,' + base64.b64encode(b'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="240"><rect width="400" height="240" fill="#102840"/></svg>').decode(),
                    items=[
                        dict(title='步骤一', detail='说明一', x=20, y=30),
                        dict(title='步骤二', detail='说明二', x=40, y=50),
                    ],
                ),
                dict(
                    id='s-bars',
                    layout='comparison',
                    title='基线 {{hours_before}} 对比改善',
                    subtitle='双项对比',
                    calculate='change',
                    unit='小时',
                    items=[
                        dict(title='改造前', value=10),
                        dict(title='改造后', value=5),
                    ],
                    source='实测口径',
                ),
            ],
        )
        v193_out = run(render_document('slide-deck', v193_deck)['html'], V193_PROBE)
        assert 'data-v193-json=' in v193_out, re.findall('<body[^>]*>', v193_out)[:1]
        v193_exported = _json.loads(base64.b64decode(re.search('data-v193-json="([^"]+)"', v193_out)[1]).decode())
        assert abs(v193_exported['slides'][0]['items'][1]['x'] - 75) <= 1
        assert abs(v193_exported['slides'][0]['items'][1]['y'] - 25) <= 1
        assert [x['value'] for x in v193_exported['slides'][1]['items']] == [20, 4]
        assert v193_exported['facts']['hours_before']['value'] == 16
        # Untouched {{hours_before}} binding in slide title survived!
        assert '{{hours_before}}' in v193_exported['slides'][1]['title']
        rerendered = render_document('slide-deck', v193_exported)['html']
        assert '基线 16小时 对比改善' in rerendered
        print("PASS hotspot pin placement, live chart data redraw & facts ledger cascade")

        # v1.9.4: verify the saved file itself, without any intervening Python render.
        ledger_deck = dict(title="报告 {{base}}", cover_notes="口播 {{base}}",
            facts=dict(rate=dict(formula="(after-base)/base", format="+.1%"),
                       base=dict(value=12, unit="小时", source="记录"), after=6,
                       rounded=dict(formula="round(max(abs(-base),after)/2)")),
            slides=[
                dict(layout="data-hero", title="变化 {{rate}}", metric=dict(value="{{rate}}"),
                     claim="基线 {{base}}", notes="变化 {{rate}}"),
                dict(layout="impact", title="ROI", calculate="roi", cost="@after", benefit="@base"),
                dict(layout="comparison",title="基线 {{base}}",calculate="change",
                     items=[dict(title="前",value="@base"),dict(title="后",value="@after")]),
                dict(layout="content",title="固定 12小时",chart=dict(type="bar",unit="h",
                     items=[dict(label="前",value="@base"),dict(label="后",value="@after")]))])
        check_ledger = """
    const q=s=>document.querySelector('#hs-editor').shadowRoot.querySelector(s);
    const check=(ok,msg)=>{if(!ok) throw Error(msg)};
    const edit=n=>{
      const field=q('#factsRows').querySelectorAll('.fact-card')[1].querySelector('input');
      field.value=String(n); field.dispatchEvent(new Event('change'));
    };
    const verify=()=>{
      check(document.title==='报告 16小时','title');
      check(document.querySelector('.dh-value').textContent==='-62.5%','metric');
      check(document.querySelector('.dh-claim').textContent==='基线 16小时','claim');
      check(document.querySelector('.biz-impact .biz-num').textContent==='+166.7%','roi');
      check(document.querySelector('.biz-comparison .biz-num').textContent==='-62.5%','change');
      check(document.querySelector('.biz-bars b').textContent==='16','bars');
      check(document.querySelector('.slide-body svg').textContent.includes('16h'),'svg');
      check(document.querySelectorAll('.jump-title')[3].textContent==='基线 16小时','jump');
      check(document.querySelectorAll('.jump-title')[4].textContent==='固定 12小时','literal');
      check(window.__hsDeck.getNote(1)==='变化 -62.5%','notes');
      check(window.__hsDeck.getNote(0)==='口播 16小时','cover notes');
    };
    q('#open').click();
"""
        def ledger_probe(body):
            return """<script>window.addEventListener('load',async()=>{try{""" + check_ledger + body + """
            }catch(e){document.body.dataset.failure=e.message;}});</script>"""
        save_probe=ledger_probe("""
    edit(0);
    check(q('#gate').textContent.includes('未应用'),'invalid formula');
    edit(16); verify();
    q('#undo').click();
    check(document.title==='报告 12小时','undo');
    q('#redo').click(); verify();
    let blob;
    URL.createObjectURL=b=>{blob=b;return 'blob:test'};
    HTMLAnchorElement.prototype.click=()=>{};
    q('#save').click();
    document.body.dataset.download=btoa(unescape(encodeURIComponent(await blob.text())));
""")
        result=run(render_document("slide-deck",ledger_deck)["html"], save_probe)
        match=re.search('data-download="([^"]+)"',result)
        assert match, re.findall('<body[^>]*>',result)[:1]
        saved=base64.b64decode(match[1]).decode().replace(save_probe,'')
        result=run(saved,ledger_probe("""
    verify();
    const p=JSON.parse(document.querySelector('#hs-source-data').textContent);
    check(p.data.facts.base.needs_review && p.data.facts.base.value===16,'evidence');
    check(p.ledger.find(e=>e.id==='rounded').raw===8,'formula');
    check(p.data.slides[0].metric.value==='{{rate}}','metric binding');
    check(p.data.slides[2].items[0].value==='@base','comparison binding');
    edit(20);
    check(document.querySelector('.dh-value').textContent==='-70.0%','second edit');
    document.body.dataset.verified='yes';
"""))
        assert 'data-verified="yes"' in result, re.findall('<body[^>]*>',result)[:1]
        print("PASS live ledger, protected literals, rollback, undo, save, reopen and edit again")

        free = dict(title="基线 {{x}}", html="<p>本期 <strong>{{x}}</strong>，固定 12</p>", facts={"x":12})
        probe = """<script>window.addEventListener('load',()=>{
          const q=s=>document.querySelector('#hs-editor').shadowRoot.querySelector(s);
          q('#open').click();
          const field=q('#factsRows input'); field.value='21'; field.dispatchEvent(new Event('change'));
          document.body.dataset.ledger=document.querySelector('main strong').textContent;
        });</script>"""
        assert 'data-ledger="21"' in run(render_document("freeform",free)["html"],probe)
        unsupported=dict(title="基线 {{x}}", facts={"x":12}, slides=[
            dict(title="趋势", layout="content", chart=dict(type="line",items=[
                dict(label="A",value="@x"),dict(label="B",value=24)]))])
        probe=probe.replace("document.querySelector('main strong').textContent",
                            "document.title+' '+q('#gate').textContent")
        assert 'data-ledger="基线 12 未应用修改' in run(render_document("slide-deck",unsupported)["html"],probe)
        print("PASS freeform binding and unsupported chart transaction rollback")
