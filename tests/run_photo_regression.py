"""Round-trip two different images, including a browser-side drop and crop."""
import base64
import json
from pathlib import Path
import re
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from html_showcase.renderer import render_document
from html_showcase.exporter import _chrome_dump_dom, find_chrome, audit_html
from html_showcase.editor_sync import extract_edited_data

probe="""<script>
window.addEventListener('load',async()=>{
 try {
  const check=(test,m)=>{if(!test)throw Error(m)};
  const q=s=>document.querySelector('#hs-editor').shadowRoot.querySelector(s);
  q('#open').click();
  const pics=document.querySelectorAll('.ph-gallery figure');
  const img=i=>pics[i].querySelector('img').getAttribute('src');
  const first=img(0),second=img(1);
  check(first!==second,'different assets');
  pics[1].querySelector('img').click();
  check(q('#photosPanel').open,'selection');
  const canvas=document.createElement('canvas');
  canvas.width=160;canvas.height=120;const ctx=canvas.getContext('2d');
  ctx.fillStyle='#d69e24';ctx.fillRect(0,0,160,120);
  const src=canvas.toDataURL();
  const bytes=Uint8Array.from(atob(src.split(',')[1]),c=>c.charCodeAt(0));
  const dt=new DataTransfer();
  dt.items.add(new File([bytes],'fixture.png',{type:'image/png'}));
  pics[1].dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:dt}));
  for(let i=0;i<80 && img(1)===second;i++) await new Promise(r=>setTimeout(r,15));
  check(img(1)!==second && img(0)===first,'drop '+q('#photoMsg').textContent);
  const replaced=img(1);
  q('#undo').click();check(img(1)===second,'undo');
  q('#redo').click();check(img(1)===replaced,'redo');
  for(const [k,v] of Object.entries({'ph-x':72,'ph-zoom':1.5,'ph-mask':18,'ph-opacity':80,photoCredit:'测试图',photoType:'illustration',photoCaption:'新图注'})){
    const input=q('#'+k);input.value=String(v);
    input.dispatchEvent(new Event('input'));input.dispatchEvent(new Event('change'));
  }
  let blob;URL.createObjectURL=b=>{blob=b;return 'blob:test'};HTMLAnchorElement.prototype.click=()=>{};
  q('#exportJson').click();
  const deck=JSON.parse(await blob.text());
  const [a,b]=deck.slides[0].photos;
  check(a.src===first && b.src===replaced && b.x===72 && b.zoom===1.5 && b.mask===18 && b.opacity===80 &&
       !b.license && !b.style && b.credit==='测试图' && b.origin==='illustration' && b.caption==='新图注','json');
  q('#save').click();const html=await blob.text();
  check(!html.includes(second),'replaced bytes should not persist');
  document.body.dataset.saved=btoa(unescape(encodeURIComponent(html)));
 } catch(err) {document.body.dataset.failed=String(err);}
});
</script>"""
reopen="""<script>window.addEventListener('load',()=>{
 const b=document.querySelectorAll('.ph-gallery figure')[1];
 if (b.querySelector('img').naturalWidth===160 && b.style.getPropertyValue('--x')==='72%' &&
     b.querySelector('figcaption').textContent.includes('测试图')) document.body.dataset.pass='ok';
});</script>"""
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'presentation.html'
    def run(html,script):
        path.write_text(html.replace('</head>',script+'</head>',1))
        return _chrome_dump_dom(find_chrome(),path.as_uri()+'?edit=1',1280,800,tmp+'/profile',budget_ms=3000)
    deck=json.loads((ROOT/'examples/night-library.json').read_text())
    deck['slides']=[deck['slides'][6]]
    deck['omit_cover']=True
    deck['slides'][0]['photos'][1]['license']='old license'
    source=render_document('slide-deck',deck,base_dir=str(ROOT/'examples'))['html']
    output=run(source,probe)
    saved=re.search('data-saved="([^"]+)"',output)
    assert saved,re.findall('<body[^>]*>',output)[:1]
    html=base64.b64decode(saved[1]).decode().replace(probe,'')
    path.write_text(html)
    data=extract_edited_data(str(path),source_data=deck)['data']
    left,right=data['slides'][0]['photos']
    assert left['src']!=right['src'] and right['src'].startswith('data:image/') and right['x']==72
    assert 'data-pass="ok"' in run(html,reopen)
    assert 'data-pass="ok"' in run(render_document('slide-deck',data)['html'],reopen)
    print("PASS replace, undo, redo, crop, provenance, save, reopen and JSON rerender")
    full=json.loads((ROOT/'examples/night-library.json').read_text())
    render_document('slide-deck',full,base_dir=str(ROOT/'examples'),output_path=str(path))
    audit=audit_html(str(path))
    assert audit['ok'] and audit['pages_audited']==8, audit
    assert audit["metrics"][0]["photos"][0]["contrast_p10"]>3
    assert any(w["type"]=="photo-crop" for w in audit["warnings"])
    print("PASS 8 compositions / image contrast / crop")

    side=probe.replace("const pics=document.querySelectorAll('.ph-gallery figure');","""
  window.deckJump(1);
  check(!q('#sideTools').hidden,'insert menu');
  q('#addSide').click();
  const pics=document.querySelectorAll('.ph-gallery figure');""").replace("pics[1]","pics[0]").replace("const first=img(0),second=img(1);","const first='-',second=img(0);").replace("img(1)","img(0)").replace(" && img(0)===first","").replace("const [a,b]=deck.slides[0].photos;","const b=deck.slides[0].inset_photo;").replace("a.src===first && ","").replace("check(!html.includes(second),'replaced bytes should not persist');","")
    d=dict(title='普通演示',slides=[dict(title='不改原文',bullets=['保留列表'])])
    output=run(render_document('slide-deck',d)['html'],side)
    saved=re.search('data-saved="([^"]+)"',output)
    assert saved,re.findall('<body[^>]*>',output)[:1]
    path.write_text(base64.b64decode(saved[1]).decode().replace(side,''))
    synced=extract_edited_data(str(path))['data']
    assert synced['slides'][0]['inset_photo']['src'].startswith('data:image/')
    assert synced['slides'][0]['bullets']==['保留列表']
    assert 'data-pass="ok"' in run(render_document('slide-deck',synced)['html'],reopen.replace('[1]','[0]'))
    print("PASS add side photo to existing text slide, preserve text and reload")
