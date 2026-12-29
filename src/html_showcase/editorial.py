"""Non-destructive editorial suggestions for visible presentation copy."""
import re
from .decks import cover_offset

BUZZ = re.compile(r"赋能|全面升级|重塑未来|打造.{0,8}新生态|引领.{0,8}新纪元|释放.{0,6}潜能|降本增效|全方位助力|共创未来|开启.{0,6}新篇章")
INTRO = re.compile(r"^(?:在这个.{0,18}时代|随着.{0,15}不断发展|众所周知|毋庸置疑|值得一提的是|让我们一起探索)")
CONTRAST = re.compile(r"不是[^。！？]{1,45}而是|不仅[^。！？]{1,45}更是")
QUOTES = re.compile(r'“[^”]*”|「[^」]*」|《[^》]*》|"[^"]*"')


def copy_fields(page):
    for key in ("title","subtitle","lead","claim","body","desc","callout","caption"):
        value=page.get(key)
        if isinstance(value,str):
            yield key,value
    for key in ("bullets","cards","steps","photos","items"):
        values=page.get(key)
        if not isinstance(values,list):
            continue
        for i,item in enumerate(values,1):
            if isinstance(item,str):
                yield f"{key}[{i}]",item
            elif isinstance(item,dict):
                for field,text in copy_fields(item):
                    yield f"{key}[{i}].{field}",text


def review_copy(deck):
    pages=([deck] if cover_offset(deck) else [])+deck["slides"]
    findings=[]
    from .advisor import business
    professional=business(deck) or deck.get("design") in ("executive-tech","engineering-blueprint","strategic-analytics","product-keynote","ai-intelligence")
    contrasts=[]
    for pg,page in enumerate(pages,1):
        title=str(page.get("title","")).strip().rstrip("。！？")
        for field,raw in copy_fields(page):
            text=QUOTES.sub("",raw.strip())
            if not text:
                continue
            if CONTRAST.search(text) and pg not in contrasts:
                contrasts.append(pg)
            if professional and re.search(r"搞定|一键搞掂|省心省力|妥妥的|超给力|干点重复的活|黑科技|遥遥领先|颠覆行业",text):
                kind,msg="business-tone","写明业务对象、技术机制和适用条件。效果请注明实测依据或验证计划。"
            elif INTRO.search(text):
                kind,msg="preamble","试着删掉开场铺垫，直接从发生的事讲起。"
            elif BUZZ.search(text):
                kind,msg="vague","说明谁做了哪一步、有什么变化。缺少依据时保留问题或计划口吻。"
            elif field in ("lead","subtitle","claim") and len(title)>=4 and text.rstrip("。！？")==title:
                kind,msg="echo","正文重复了标题。可以补一个具体细节，或只留标题。"
            else:
                continue
            findings.append(dict(type=kind,pages=[pg],field=field,msg=f"{field} · {msg}"))
    if len(contrasts)>=2:
        findings.append(dict(type="contrast",pages=contrasts,msg="多页使用同一种转折句。保留关键对比，其余直接说结论。"))
    return dict(status="review" if findings else "pass",findings=findings)
