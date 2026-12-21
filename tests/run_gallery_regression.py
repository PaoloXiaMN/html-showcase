"""Check the standalone gallery, selection and large preview at two viewport sizes."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src"))
from html_showcase.exporter import _chrome_dump_dom, find_chrome
from html_showcase.studio import preview_designs


PROBE = """
<script>
window.addEventListener('load', () => {
  const assert = value => {if (!value) throw Error('gallery navigation')};
  assert(main.children.length===EXPECTED);
  main.querySelector('.pick').click();
  nav.children[2].click();
  assert(main.querySelector('.pick').getAttribute('aria-pressed')==='true');
  assert(main.querySelector('iframe').srcdoc.includes('nth-child(3)'));
  main.querySelector('.frame').click();
  assert(modal.open && modal.querySelector('iframe').hasAttribute('sandbox'));
  modal.querySelector('button').click();
  assert(!modal.open);
  assert(document.documentElement.scrollWidth<=innerWidth);
  document.body.dataset.studio='passed';
},{once:true});
</script>
"""


if __name__ == "__main__":
    data = json.loads((ROOT/"examples/studio.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp)/"check.html"
        for count in (3, 10):
            preview_designs(data, file, gallery=count==10)
            html = file.read_text()
            if count == 10:
                assert html == (ROOT/"docs/gallery/index.html").read_text(), "Rebuild gallery"
            file.write_text(html.replace("</body>", PROBE.replace("EXPECTED",str(count))+"</body>"))
            for width in (390, 1440):
                output = _chrome_dump_dom(find_chrome(), file.as_uri(), width, 850, str(Path(tmp)/"profile"))
                assert 'data-studio="passed"' in output, (width, count)
                print("PASS studio", width, count)
