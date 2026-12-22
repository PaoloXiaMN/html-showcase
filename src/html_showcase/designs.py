"""Opt-in slide compositions. Narrative style and brand tokens remain independent."""

# Display name, recommended theme, suggested use.
DESIGNS = {
    "executive-minimal": ("极简决策", "clean-light", "CEO 演讲"),
    "strategy-consulting": ("战略咨询", "consulting-navy", "经营复盘"),
    "product-launch": ("产品发布", "tech-keynote", "新品发布"),
    "swiss-grid": ("瑞士网格", "clean-light", "品牌展示"),
    "editorial-magazine": ("杂志专栏", "editorial", "研究分享"),
    "data-story": ("数据叙事", "consulting-navy", "数据分析"),
    "premium-black": ("黑金剧场", "executive-dark", "高端路演"),
    "warm-human": ("温暖人文", "editorial", "组织培训"),
    "chinese-modern": ("现代东方", "clean-light", "文化与商务"),
    "ai-future": ("智能未来", "tech-keynote", "技术架构"),
    "executive-tech": ("高管科技商务","consulting-navy","客户提案"),
    "product-keynote": ("科技发布会","tech-keynote","产品首发"),
    "ai-intelligence": ("智能科技","tech-keynote","AI 创新"),
    "engineering-blueprint": ("技术蓝图","tech-keynote","工程评审"),
    "strategic-analytics": ("战略洞察","clean-light","投研分析"),
}

# Rules are loaded per deck, including inside the presenter's and navigator's shadow roots.
_RULES = {
    "executive-tech": """
.slide:has(.cover-center){background:linear-gradient(120deg,#071933 65%,#143853 65% 78%,#175871 78%)}
.slide .cover-center{width:74%;margin:auto 0}
.slide .slide-head,.slide .biz-head{border-left:6px solid var(--accent);padding-left:24px}
.slide .dh-main{border-bottom:4px solid var(--accent)}
""",
    "product-keynote": """
.slide:has(.cover-center),.slide.data-hero,.slide.biz-hero{background:radial-gradient(ellipse at 50% 130%,#358fe4,#102453 38%,#030713 68%)}
.slide .cover-center,.slide .slide-head,.slide .biz-head,.slide .dh-body{text-align:center;align-items:center}
.slide .cover-center{margin:auto}
.slide .cover-sub{margin-inline:auto}
.slide .dh-main,.slide .deck-pills{justify-content:center}
""",
    "ai-intelligence": """
.slide:has(.cover-center),.slide.data-hero,.slide.biz-hero{background:radial-gradient(circle at 84% 30%,#156968,transparent 40%),radial-gradient(circle at 55% 100%,#25397e,transparent 50%),#061323}
.slide .cover-center,.slide .dh-body{margin:auto 0;width:78%}
.slide .cover-title,.slide .biz-title,.slide .slide-title{letter-spacing:-.035em;font-weight:550}
.slide .slide-head,.slide .biz-head{border-bottom:2px solid #42d4bf;padding-bottom:16px}
""",
    "engineering-blueprint": """
.slide.slide{background-image:linear-gradient(#579ec316 1px,transparent 1px),linear-gradient(90deg,#579ec316 1px,transparent 1px);background-size:36px 36px}
.slide:has(.cover-center){background-color:#092340}
.slide .cover-center,.slide .dh-body{border:1px solid #509ed4;padding:32px;margin:auto 0}
.slide .slide-head,.slide .biz-head{display:flex;gap:25px;align-items:baseline;border-top:1px solid var(--accent);padding-top:16px}
.slide .slide-eyebrow{flex:none}
""",
    "strategic-analytics": """
.slide:has(.cover-center){background:linear-gradient(90deg,#102133 0 4%,#198888 4% 5%,#102133 5%)}
.slide .cover-center,.slide .dh-body{padding-left:64px}
.slide .biz-head,.slide .slide-head{border-top:5px solid var(--ink);padding-top:12px}
.slide .biz-title,.slide .slide-title,.slide .cover-title{font-family:Georgia,"Songti SC",serif}
.slide .dh-body{align-items:flex-end}
""",
    "executive-minimal": """
.slide:has(.cover-center){background:#121d26}
.slide .cover-center{margin:auto 0 72px}
.slide .cover-title{font-size:68px;font-weight:550;letter-spacing:-.04em}
.slide .slide-head{border:0;display:flex;flex-wrap:wrap;align-items:baseline;gap:8px 26px}
.slide .slide-lead{flex-basis:100%}
.slide .dh-body,.slide .sec-div-body{justify-content:flex-end;padding-bottom:60px}
.slide .slide-body :is(.card,.kpi-card){box-shadow:none;border-width:0 0 1px}
""",
    "strategy-consulting": """
.slide:has(.cover-center){background:linear-gradient(112deg,#102945 72%,#1e4667 72% 82%,#205e79 82%)}
.slide .cover-center,.slide .sec-div-body{border-left:7px solid #69c9db;padding-left:36px}
.slide .cover-title{max-width:780px!important}
.slide .slide-head{border-bottom:3px solid var(--accent);display:grid;grid-template-columns:1fr 28%;gap:5px 28px;align-items:end}
.slide .slide-eyebrow{grid-column:1/-1}
.slide .slide-title:only-child,.slide .slide-title:last-child{grid-column:1/-1}
.slide .slide-lead{border-left:1px solid var(--border-strong);padding-left:18px}
.slide .dh-main{border-bottom:2px solid var(--accent);padding-bottom:10px}
""",
    "product-launch": """
.slide:has(.cover-center),.slide.data-hero:not(.data-hero-light),.slide.slide-section:not(.slide-section-light){
 background:radial-gradient(ellipse 76% 77% at 50% 125%,#090b25 70%,#cbc6ff 71%,#705be8 72%,#281865 79%,#080919 95%)}
.slide .cover-center,.slide .sec-div-body,.slide .dh-body,.slide .slide-head{text-align:center;align-items:center}
.slide .cover-center{margin:auto auto 200px}
.slide .cover-title{font-size:66px;letter-spacing:-.04em}
.slide .cover-center>div:first-child:empty{display:none}
.slide .cover-sub,.slide .dh-claim{margin-inline:auto}
.slide .slide-head{border:0}
.slide .deck-pills,.slide .dh-main,.slide .sec-div-kicker{justify-content:center}
""",
    "swiss-grid": """
.slide:has(.cover-center){background:linear-gradient(90deg,#171819 0 68%,#e34127 68%)}
.slide .cover-center{margin:56px 0 auto;width:64%}
.slide .cover-title{font-size:64px;font-weight:900;letter-spacing:-.045em}
.slide .slide-head{display:grid;grid-template-columns:20% 1fr;border-top:6px solid #e34127;padding-top:14px}
.slide .slide-title,.slide .slide-lead{grid-column:2}
.slide .dh-body,.slide .sec-div-body{padding-left:20%;border-left:12px solid #e34127}
.slide .slide-body :is(.card,.kpi-card){border-radius:0;box-shadow:none}
""",
    "editorial-magazine": """
.slide:has(.cover-center){background:linear-gradient(90deg,#272d30 49.9%,#a79977 50%,#272d30 50.1%)}
.slide .cover-center{display:grid;grid-template-columns:1fr 1fr;align-items:center;column-gap:96px}
.slide .cover-center>div:first-child:empty{display:none}
.slide .cover-center>div{grid-column:1/-1}
.slide .cover-sub{font-size:26px;font-style:italic}
.slide :is(.cover-title,.slide-title,.sec-div-title,.dh-claim){font-family:Georgia,"Songti SC",serif;font-weight:600}
.slide .slide-head{border-block:3px double currentColor;padding:12px 0}
.slide .slide-eyebrow{float:right;margin:6px 0 0 22px}
.slide .dh-body:not(:has(.dh-support,.dh-kicker)){display:grid;grid-template-columns:45% 1fr;align-content:center;align-items:center}
.slide .dh-body:not(:has(.dh-support,.dh-kicker)) .dh-claim{grid-column:2;grid-row:1 / span 2}
.slide .dh-claim,.slide .sec-div-sub{border-left:2px solid currentColor;padding-left:24px}
""",
    "data-story": """
.slide:has(.cover-center){background:repeating-linear-gradient(90deg,transparent 0 46px,#ffffff0b 46px 47px),#0c2941}
.slide:has(.cover-center)::after{content:"";position:absolute;right:56px;bottom:100px;width:300px;height:430px;
 background:linear-gradient(#4ae1d5,#176ea1);clip-path:polygon(0 78%,20% 78%,20% 100%,26% 100%,26% 51%,46% 51%,46% 100%,52% 100%,52% 64%,72% 64%,72% 100%,78% 100%,78% 12%,98% 12%,98% 100%,0 100%)}
.slide .cover-center{width:68%}
.slide .slide-head{border-left:9px solid var(--accent);padding:0 0 0 22px;border-bottom:0}
.slide .dh-body,.slide .sec-div-body{align-items:flex-end;text-align:right}
.slide .dh-main{justify-content:flex-end}
.slide .dh-support{width:100%}
""",
    "premium-black": """
.slide:has(.cover-center),.slide.data-hero:not(.data-hero-light),.slide.slide-section:not(.slide-section-light){
 background:radial-gradient(ellipse at top,#332b20,#0f0e0d 62%);box-shadow:inset 0 0 0 15px #100f0e,inset 0 0 0 16px #997d48}
.slide .cover-center{margin:auto;text-align:center;padding:42px 32px;border-block:1px solid #9c814d}
.slide .cover-center>div:first-child:empty{margin-inline:auto;background:#e3c18b!important}
.slide .deck-pills{justify-content:center}
.slide .cover-title,.slide-section:not(.slide-section-light) .sec-div-title,.data-hero:not(.data-hero-light) .dh-value{font-family:Georgia,"Songti SC",serif;color:#efcf93;letter-spacing:.04em}
.slide .slide-head{text-align:center;border-bottom:1px solid #ba9a63}
.slide .slide-eyebrow{color:var(--accent-ink);letter-spacing:.2em}
.slide .slide-foot{padding-inline:22px}
""",
    "warm-human": """
.slide:has(.cover-center){background:radial-gradient(circle at 85% 60%,#f3bb78 0 115px,transparent 116px),radial-gradient(circle at 95% 65%,#bd6147 0 300px,transparent 301px),#493230}
.slide .cover-center{width:66%;margin:auto 0 auto 30px}
.slide .cover-title,.slide .sec-div-title{font-family:"Avenir Next",sans-serif;font-weight:600}
.slide .slide-head{background:rgba(212,116,68,.12);padding:14px 28px;border-radius:24px 24px 24px 0;border:0}
.slide .slide-body :is(.card,.kpi-card){border-radius:22px}
.slide .dh-main,.slide .sec-div-kicker{padding-left:26px;border-left:10px solid #ed9e68}
""",
    "chinese-modern": """
.slide:has(.cover-center){background:radial-gradient(circle at 19% 38%,#b53b32 0 88px,transparent 89px),linear-gradient(152deg,#172e2b 58%,#20423b 58% 70%,#183631 70%)}
.slide .cover-center{width:64%;margin:auto 0 auto auto;text-align:right}
.slide .cover-center>div:first-child:empty{margin-left:auto;background:#dc6450!important}
.slide .deck-pills{justify-content:flex-end}
.slide :is(.cover-title,.slide-title,.sec-div-title,.dh-claim){font-family:"Songti SC","Noto Serif CJK SC",serif;letter-spacing:.055em}
.slide .slide-head{border:0;border-right:5px solid #b43a32;padding-right:25px;text-align:right}
.slide .slide-eyebrow{float:left;margin-top:8px}
.slide .dh-body,.slide .sec-div-body{padding-left:10%;border-left:1px solid #b43a32}
""",
    "ai-future": """
.slide:has(.cover-center),.slide.data-hero:not(.data-hero-light),.slide.slide-section:not(.slide-section-light){
 background:repeating-radial-gradient(ellipse 310px 340px at 89% 45%,transparent 0 25px,#1ac8be66 26px 27px,transparent 28px 40px),#031922}
.slide .cover-center{width:70%;background:#031922e8;border:1px solid #34d6c7;padding:40px;clip-path:polygon(0 0,96% 0,100% 32px,100% 100%,0 100%)}
.slide .slide-head{display:grid;grid-template-columns:1fr auto;gap:4px 20px;border-bottom:1px dashed var(--accent)}
.slide .slide-eyebrow{grid-column:2;grid-row:1;align-self:center;font-family:monospace;padding:6px 14px;border:1px solid currentColor}
.slide .slide-lead{grid-column:1/-1}
.slide.data-hero:not(.data-hero-light) .dh-body,.slide.slide-section:not(.slide-section-light) .sec-div-body{background:#031922c9;padding-left:32px}
"""
}


# Chart share, gutter and reading direction for mixed chart/commentary pages.
_PAIRS = {
    "executive-tech": (63,32,False), "product-keynote": (66,24,True),
    "ai-intelligence": (55,28,False), "engineering-blueprint": (60,12,True),
    "strategic-analytics": (68,20,False),
    "executive-minimal": (60, 42, False), "strategy-consulting": (56, 22, False),
    "product-launch": (57, 36, True), "swiss-grid": (62, 14, True),
    "editorial-magazine": (50, 40, True), "data-story": (64, 24, False),
    "premium-black": (51, 36, False), "warm-human": (53, 30, True),
    "chinese-modern": (58, 44, True), "ai-future": (60, 18, False),
}


def design_css(name):
    if not name:
        return ""
    if name not in DESIGNS:
        raise ValueError(f"Unknown visual design: {name}")
    chart, gap, reverse = _PAIRS[name]
    a, b = (100 - chart, chart) if reverse else (chart, 100 - chart)
    pair = f".studio-pair{{grid-template-columns:{a}fr {b}fr!important;gap:{gap}px!important}}"
    if reverse:
        pair += ".studio-pair>:first-child{order:1}"
    return (pair + ".slide:has(.cover-center)::before{display:none}\n"
            ".slide .cover-title{overflow-wrap:anywhere}\n" + _RULES[name])


def mixed_css(data):
    """Scope the built-in selectors to a single composition per slide."""
    import re
    names = list(data["design_map"].values()) + [data.get("design")]
    styles = []
    for name in dict.fromkeys(names):
        if not name:
            continue
        css = design_css(name)
        scope = f'[data-design="{name}"]'
        css = re.sub(r'(?m)(^|,)(\.(?:slide|data-hero|slide-section)(?![\w-]))',
                     lambda m: m[1]+m[2]+scope, css)
        css = css.replace(".studio-pair", scope+" .studio-pair")
        styles.append(css)
    return "\n".join(styles)
