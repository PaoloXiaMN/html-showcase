"""Exercise live and static walkthroughs in Chrome."""
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from html_showcase.exporter import _chrome_dump_dom, find_chrome
from html_showcase.renderer import render_document

PROBE = """
<script>
window.addEventListener('load',()=>{
 const check=(ok,msg)=>{if(!ok) throw Error(msg)};
 const roots=[...document.querySelectorAll('.deck-stage .walk')];
 check(roots.length===4,'4 sections');
 for(const [i,root] of roots.entries()){
   const index=[4,5,7,12][i];
   window.deckJump(index);
   const buttons=[...root.querySelectorAll('[data-node]')], facts=[...root.querySelectorAll('.walk-fact')];
   const click=k=>root.querySelector('[data-walk="'+k+'"]').click();
   if(location.search.includes('export=1')){
     check(facts.every(n=>n.offsetHeight>0)&&!root.querySelector('.walk-controls').offsetHeight,'static');
     continue;
   }
   check(facts[0].offsetHeight>0&&!facts[1].offsetHeight,'initial');
   click('next');check(facts[1].offsetHeight>0,'forward');
   click('prev');check(facts[0].offsetHeight>0,'previous');
   buttons.at(-1).click();check(facts.at(-1).offsetHeight>0,'node');
   buttons.at(-1).dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));
   check(root.closest('.slide').classList.contains('active'),'no accidental jump');
   if(i>=2){
     check(root.querySelector('img').naturalWidth>0,'image loaded');
     click('zoom');check(root.classList.contains('zoomed'),'zoom');
   }
   click('reset');check(!root.classList.contains('zoomed')&&facts[0].offsetHeight>0,'reset');
 }
 document.body.dataset.walkcheck='passed';
});
</script>
"""

if __name__=="__main__":
    deck=json.loads((ROOT/'examples/enterprise-ai.json').read_text())
    deck["slides"].append(dict(layout="workspace",title="热点测试",walkthrough=True,
        image="../assets/preview.jpg",items=[dict(x=x,y=50,title=str(x),detail="说明") for x in (20,75)]))
    html=render_document("slide-deck",deck,base_dir=str(ROOT/"examples"))["html"]
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/'probe.html'
        path.write_text(html.replace("</body>",PROBE+"</body>"))
        for query,width in [("",1280),("",390),("?export=1",1280)]:
            out=_chrome_dump_dom(find_chrome(),path.as_uri()+query,width,780,str(Path(temp)/'profile'))
            assert 'data-walkcheck="passed"' in out,(query,width)
            print("PASS walkthrough",query,width)
