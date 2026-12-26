"""Exercise the actual editor, recover stored bytes across Chrome restarts and rerender offsets."""
import base64
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from html_showcase.exporter import _chrome_dump_dom, find_chrome
from html_showcase.renderer import render_document
from html_showcase.editor_sync import extract_edited_data

SETUP = """
<script>window.addEventListener('load',async()=>{
try {
const q=s=>document.querySelector('#hs-editor').shadowRoot.querySelector(s);
const check=(yes,why)=>{if(!yes) throw Error(why)};
const title=document.querySelector('.slide-title');
const field=q('#textField');
window.deckJump(1);
"""
END = """
document.body.dataset.success='yes';
} catch(err) {document.body.dataset.failure=String(err);}
});</script>"""
EDIT = SETUP + """
title.dispatchEvent(new MouseEvent('dblclick',{bubbles:true}));
check(field.classList.contains('inline') && !field.hidden,'double click');
const r=field.getBoundingClientRect();
check(r.left>=0 && r.right<=innerWidth+1 && r.width>80,'field bounds');
field.value='新的标题 <b>';
field.dispatchEvent(new Event('input'));
field.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',ctrlKey:true,bubbles:true,composed:true}));
check(title.textContent==='新的标题 <b>' && !title.querySelector('b'),'plain text');
q('#dragMode').click();
const point=(type,x,y,altKey=false)=>title.dispatchEvent(new PointerEvent(type,
  {pointerId:2,clientX:x,clientY:y,altKey,bubbles:true,cancelable:true}));
point('pointerdown',100,100);
point('pointermove',102,120);
check(!q('#guideX').hidden,'vertical guide');
point('pointerup',102,120);
check(title.dataset.hsPosition && title.dataset.hsPosition.startsWith('0,'),'snapped');
q('#undo').click();
check(!title.dataset.hsPosition,'undo');
q('#redo').click();
check(title.dataset.hsPosition,'redo');
q('#resetMoves').click();
check(!title.dataset.hsPosition,'reset');
q('#undo').click();
const old=title.dataset.hsPosition;
point('pointerdown',100,100);
point('pointermove',120,140,true);
point('pointercancel',120,140);
check(old===title.dataset.hsPosition,'cancel');
await new Promise(r=>setTimeout(r,800));
check(!q('#recover').hidden,'draft '+q('#draftInfo').textContent);
""" + END
RESTORE = SETUP + """
check(!q('#recover').hidden,'lost draft');
let blob;
URL.createObjectURL=b=>{blob=b;return 'blob:test'};
HTMLAnchorElement.prototype.click=()=>{};
q('#recover').click();
const html=await blob.text();
document.body.dataset.recovered=btoa(unescape(encodeURIComponent(html)));
q('#discard').click();
check(q('#recover').hidden,'discard');
""" + END
REOPEN = SETUP + """
check(title.dataset.hsPosition?.startsWith('0,'),'missing saved offset');
check(title.textContent==='新的标题 <b>','missing saved title');
check(title.style.translate.includes('px'),'missing translation');
""" + END
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'local.html'
    data=dict(title='原稿',slides=[dict(layout='content',title='标题',bullets=['正文对齐目标'])])
    original=render_document('slide-deck',data)['html']
    for width in (1280,390):
        def run(html,probe):
            path.write_text(html.replace('</head>',probe+'</head>',1))
            output=_chrome_dump_dom(find_chrome(),path.as_uri()+'?edit=1',width,800,tmp+'/profile')
            assert 'data-success="yes"' in output,re.findall('<body[^>]*>',output)[:1]
            return output
        run(original,EDIT)
        out=run(original,RESTORE)
        saved=base64.b64decode(re.search('data-recovered="([^"]+)"',out)[1]).decode().replace(EDIT,'')
        path.write_text(saved)
        recovered=extract_edited_data(str(path))['data']
        assert recovered["slides"][0]["block_offsets"][0]["y"]>0
        run(saved,REOPEN)
        run(render_document('slide-deck',recovered)['html'],REOPEN)
        print('PASS direct edit, snap, undo, cancel, draft across restarts, HTML + JSON',width)
