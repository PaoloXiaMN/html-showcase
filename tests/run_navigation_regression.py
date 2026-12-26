"""Exercise the real stage handlers in local Chrome, without external packages."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from html_showcase.exporter import _chrome_dump_dom, find_chrome
from html_showcase.renderer import render_document

PROBE = """
<script>
window.addEventListener('load', () => {
  const query = document.getElementById('jumpQuery');
  const key = (key, isComposing=false) => document.activeElement.dispatchEvent(
    new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,isComposing}));
  const search = value => {query.value = value; query.dispatchEvent(new Event('input'));};
  function check(ok, msg) {if (!ok) throw new Error(msg);}
  const mode = document.querySelector('.float-nav .color-switch');
  check(mode && document.querySelector('.slide').dataset.colorMode === 'dark','initial dark mode');
  mode.click();
  check([...document.querySelectorAll('.slide')].every(s => s.dataset.colorMode === 'light'),'switch all');
  key('t');
  check(document.querySelectorAll('.thumb').length===6,'thumbnail count');
  const thumb = document.querySelector('.thumb');
  check(thumb.shadowRoot.querySelector('.slide.active'),'miniature');
  search('#3');
  check(document.querySelectorAll('.jump-card:not([hidden])').length===1,'filter grid');
  document.getElementById('jumpMode').click();
  check(!document.querySelector('.thumb'),'cleanup');
  document.getElementById('jumpMode').click();
  key('Enter');
  check(location.hash==='#3','grid selection');
  key('t');
  key('Escape');
  check(!document.querySelector('.thumb'),'grid release');
  window.deckJump(0);
  key('/');
  search('异常 主管');
  check(query.getAttribute('aria-activedescendant') === 'jumpResult3','body match');
  check(location.hash === '#1','preview changed stage');
  key('Enter', true);
  check(location.hash === '#1','IME confirmation');
  key('Enter');
  check(location.hash === '#4','result');
  key('o');
  check(query === document.activeElement,'reopen focus');
  search('hidden-note-probe');
  check(!query.hasAttribute('aria-activedescendant'),'notes matched');
  key('Escape');
  key('g');
  search('＃６');
  key('Enter');
  check(location.hash === '#6','fullwidth');
  key('1');
  key('/');
  key('0');
  check(document.querySelector('.exec-chk-row.is-checked'),'checklist conflict');
  key('ArrowDown');
  key('Enter');
  check(location.hash === '#1','wrap');
  key('v');
  check(document.body.classList.contains('reading'),'reader');
  const active = document.querySelector('.slide.active');
  document.querySelector('.reader-tools .color-switch').click();
  check(active.dataset.colorMode === 'dark' && active.matches('.active'),'reader mode retains page');
  document.getElementById('readMore').click();
  check(document.getElementById('readReset').textContent === '150%','reader zoom');
  window.deckJump(3);
  check(Math.abs(document.querySelector('.slide.active').getBoundingClientRect().top-62)<3,'reader alignment');
  key('Escape');
  check(location.hash === '#4','reader location');
  key('p');
  check(document.body.classList.contains('inking'),'pen mode');
  key('Escape');
  check(!document.body.classList.contains('inking'),'pen closed');
  document.body.dataset.navResult = 'passed';
});
</script>
"""

if __name__ == "__main__":
    data = json.loads((ROOT / "tests/projection-example.json").read_text())
    data["extra_css"] = ":root{--deck-mode:dark}"
    data["include_notes"] = True
    data["slides"][2]["notes"] = "hidden-note-probe"
    html = render_document("slide-deck", data)["html"]
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "navigation.html"
        target.write_text(html.replace("</body>", PROBE + "</body>"))
        for width in (1280, 390):
            result = _chrome_dump_dom(find_chrome(), target.as_uri(), width, 844, str(Path(folder)/"profile"))
            assert 'data-nav-result="passed"' in result, width
            print("PASS navigation", width)
