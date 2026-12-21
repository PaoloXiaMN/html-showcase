# HTML Showcase 使用指南与版本记录

跨 Agent 通用的**咨询级商务与科技发布会 HTML 演示、20 类自动图表、客户品牌色提取与 Chrome 视觉门禁插件**（零第三方依赖，仅需系统自带 Python 3 + 本机 Chrome/Edge）。

## 1.4 视觉设计工作室

见[完整示例与命令](../README.md)和[十种风格画廊](gallery/README.md)。三方案试排和画廊按代表页重新编号，顶部保留原稿页码。没有封面、数据或观点页时用已有页面补位，最多三页。手动指定 chart_position 会优先于风格的建议图表位置。

review_deck 的 visual_review.pages 逐页列出正文估算宽度、区块数、版式特征。自动生成的封面不参与统计，页码保留封面偏移。全角字符计 2、半角计 1，忽略讲稿和图片地址。封面、章节、收尾、数据大字页阈值为 260，其他页面为 640，或指标、卡片、列表项合计超过 8 项。连续至少三页的布局、图表类型、卡片数等结构相同会合并报告。此检查无法判断语义是否重复，实际字形与溢出以 Chrome 审核为准。

## 1.3 连续阅读与临时批注

- 按 V 切换阅读和放映，保留当前页。滚动阅读时整页展开，顶部目录可以跳页。用加减键把页面放大到适宽的 1–4 倍，点击百分比复位。放大后可横向滚动。
- 源稿根字段 start_view 可选 slides（默认放映）、scroll（连续阅读）、mobile（仅打开时宽度不超过 760 像素自动阅读）。网址参数 ?view=scroll 或 ?view=slides 可覆盖。原有静态导出仍按单页处理。
- 放映时按 P 或点击画笔，选红、蓝、黄三色，用鼠标或触屏标注。点击撤销或按 Ctrl / Cmd + Z 撤销上一笔。清页只移除当前页笔迹。按 P 或 Esc 完成，此时标注仍显示，翻页后每页分别保留。阅读、目录预览、打印和讲者副屏不显示笔迹。批注不会保存到文件或本机存储，刷新后丢弃。
- 参考 [reveal.js 连续阅读](https://revealjs.com/scroll-view/) 与 [Slidev 手绘批注](https://sli.dev/features/drawing)，独立实现，无需联网或引入额外框架。

## 1.2 离线检索与客户版交付

- 按 O、G 或 / 打开目录，也可点底部页码。输入标题或正文，多个词用空格隔开，需同时命中。页码范围内的纯数字优先跳页，输入 #12 可限定页码。支持全角数字。检索内容是页面文字，排除独立讲稿和页脚，不对图片做文字识别。
- 桌面端悬停或按 ↑ ↓ 预览完整页面，按 Enter 或单击跳转，Esc 取消。目录和预览会展示在投屏画面上，包含还未逐步揭示的内容。窄屏使用列表。滑动仅接受明显横向的单指操作，排除自测与输入区域。
- 客户版用命令行 `--no-notes`、render_html 的 `no_notes: true` 或源稿顶层 `include_notes: false`。默认沿用讲者版行为。生成时从 HTML 排除 cover_notes 和页面 notes，业务指标的 note 正常显示。另存的源 JSON、快照、版本对照报告仍可能含讲稿。只将核对过的成品分享给客户。
- 旧 HTML 需重新渲染，原文件不会随插件升级变化。

```bash
./bin/html-showcase render -t slide-deck -d tests/projection-example.json --theme consulting-navy --no-notes -o demo_output/客户版.html
python3 -B tests/run_navigation_regression.py
```

设计参考包括 [reveal.js 搜索](https://revealjs.com/plugins/)、[触屏导航](https://revealjs.com/touch-navigation/)、[Slidev 快速总览](https://sli.dev/guide/ui)、[reveal.js-menu](https://github.com/denehyg/reveal.js-menu) 和 [Marp CLI 的输出选项](https://github.com/marp-team/marp-cli#pdf-output-options)。功能由本插件独立实现，运行时无需联网。

## 1.1 演示排版与审阅

以下规则源于演示排版实践。它们按组件和内容密度生效，不依赖页码。演示稿的文字、数据、演讲备注由作者决定。

| 情况 | 新版处理方式 | 作者可控项 |
| --- | --- | --- |
| 封面副标题重复 | 标题相同或已有至少三个议程标签时提示复核 | 自动封面在根对象、显式封面在该页设置 `show_subtitle: false` 可隐藏副标题，源稿保留 |
| 中文短句断行不齐 | 流程说明和主卡片正文优先在中文分号后换行。四宫格结合相邻卡片和栏宽选取标点，底部结论对齐 | 在 body 或 desc 中用 JSON 换行符 `\n` 指定断点，`wrap: "off"` 关闭自动断句。浏览器仍会折行 |
| 辅助指标口径不一 | data-hero 达到三项时提示复核，只有两项时等宽加大读数 | 手动确认 support 数组，插件不会删除数值或判断其真实性 |
| 流程图留白 | 独立的 2–5 步短流程使用较大卡片。含结论或图题时收紧，混排页保留紧凑布局 | chart.type 为 flow 时可设 icons 为 true。步骤 icon 支持 tool、chat、flow、org，未指定时显示序号。current 用底色，forecast 用虚线 |
| 风险分级 | 主卡片识别 GREEN、AMBER、RED 标签，边框、圆点和页脚随之变色，同时保留文字 | 卡片 signal 可指定 green、amber、red，off 禁用识别。普通卡片不改变业务含义 |
| 自测和投屏 | 调宽自测左栏，长项均衡换行。窄屏保留 16∶9 舞台内列数，深色页提升标注对比 | 在实际投屏尺寸复核，检查所有评分档位 |

`review_deck` 的 `layout_tips` 是基于源稿的提醒，不能代替 Chrome 实际渲染检查。分行按字符宽度估算，特殊字体、长英文和复杂标点需预览。旧版 HTML 为独立文件，升级后从源 JSON 重新渲染即可应用新规则。

```bash
./bin/html-showcase render -t slide-deck -d tests/projection-example.json --theme consulting-navy -o demo_output/投屏排版.html
python3 -B -m unittest discover -s tests
python3 -B tests/run_visual_regression.py
```

## 1.0 从提纲到版本评审

在插件根目录运行。使用 Python 3.9 及以上版本。以下命令用模拟数据生成一份 180 秒演示稿，保存初版后只改一页，并输出可离线打开的并排对比报告。

```bash
./bin/html-showcase deck plan_deck -d tests/studio-example.json -o demo_output/v1.json --no-date-stamp
echo '{"project_dir":"demo_output","label":"初版","data_path":"demo_output/v1.json"}' | ./bin/html-showcase deck save_version -d -
echo '{"data_path":"demo_output/v1.json","id":"choices","patch":{"title":"优先改进验收流程","notes":"讨论验收前置的成本和收益。"}}' | ./bin/html-showcase deck update_slide -d - -o demo_output/v2.json --no-date-stamp
echo '{"data_path":"demo_output/v1.json","other_path":"demo_output/v2.json","report_path":"demo_output/评审.html"}' | ./bin/html-showcase deck compare_versions -d -
./bin/html-showcase brand --accent '#146552' --logo assets/logo.svg -o demo_output/brand.json --no-date-stamp
./bin/html-showcase render -t slide-deck -d demo_output/v2.json --brand-file demo_output/brand.json -o demo_output/复盘.html --auto-fix --save-source --export pdf
```

CLI 操作文件可以用 data_path、other_path 代替对象，路径相对当前工作目录。MCP 直接传 data 和 other 对象。默认日期前缀适用于输出文件。要比较两个版本，请保留同一源稿的页面 ID，独立生成的旧稿可能被识别成新增或删除。

| 操作 | 参数及行为 |
|---|---|
| plan_deck | 可选 audience、goal 和整数 duration_sec。文本提纲支持标题下跟短横线列表。保留手工指定的 time，按版式权重分配剩余时间。 |
| review_deck | data。返回 storyboard、total_sec、needs_evidence、layout_tips 和 warnings。角色与节奏为本地规则建议，缺失证据检测不等于事实核查。 |
| split_slide | data、id、cut。前 cut 项留在原页，续页保留剩余项。仅支持独立列表。 |
| duplicate_slide / delete_slide | data、id。复制支持 patch。操作返回新稿，删除仅影响返回稿。 |
| save_version | project_dir、data，可选 label。每次生成独立快照并返回 version_id。 |
| list_versions | project_dir。按保存时间倒序列出版本。 |
| restore_version | project_dir、version_id，可选 output_path。恢复到新文件，拒绝覆盖已有稿件。 |
| compare_versions | data、other，可选 report_path。报告按 ID 对齐两稿，可筛选变动页面并展开时长、备注。 |
| extract_brand_theme | 可选 logo 本地路径。把返回的 brand_kit 交给 render_html。显式指定的稿件 Logo 优先。 |

历史快照存放在项目的 `.showcase/versions` 目录，仅保存源 JSON。品牌包内嵌 Logo，其他本机图片需保留原文件。源稿、历史快照和对比报告可能包含讲者备注，供内部评审使用。正式分享前请复核导出的文件。

## 基本使用

迁移目录后运行 `./bin/html-showcase init-mcp` 生成本机配置，然后重新加载 MCP 服务。插件版本读取自 `plugin.json`。运行 `templates --schema` 可查询模板字段和实际注册的图表类型。

### 从提纲到交付

在插件根目录运行下面两条命令。这里关闭日期前缀，便于直接复用第一步的输出路径。示例中的数值是模拟数据。

```bash
./bin/html-showcase deck plan_deck -d tests/plan-example.json -o demo_output/plan.json --no-date-stamp
./bin/html-showcase render -t slide-deck -d demo_output/plan.json -o demo_output/review.html --theme tech-keynote --auto-fix --save-source --export pdf
```

- 支持 `keynote`、`consulting`、`storytelling`、`workshop` 和 `executive`。本地规则按提纲顺序和字段分配版式、要点数量、时长与备注。数字和图表未注明来源时会列入 `needs_evidence`，需要人工核实。不会联网查证或自动补充事实。
- `--save-source` 保存带页面 ID、主题和本机素材根路径的 `.source.json`。同名源文件已存在时自动另存。迁移素材后使用 `--base-dir` 指定新目录。源文件含讲者备注和本机路径，按内部材料管理。
- `--auto-fix` 开启 Chrome 检查，最多修复三轮。对独立的要点、卡片或指标列表按原顺序拆页，复杂内容只尝试收紧排版。发生修改后保存源文件和返回 changes 记录。续页沿用标题并标注“续”，原有备注留在首段，时长足够时按条目比例分配，请复核节奏。仍有错误就阻止导出，警告供人工检查。请在自动拆页完成后再按页码导出。
- `render --export` 和独立 `export` 默认都运行检查。显式使用 `--force-export` 可在检查失败时生成预览，退出状态仍为失败。输入不合法、页码越界、无法测量高度等错误不能强制跳过。自动全高 PNG 超过 14,000 CSS 像素时请改用 PDF 或手动拆分。指定 height 为固定截图范围。
- 正式材料需要真实数据。审阅门需要 1–4 个来源、1–5 项内容及最多 2 行结果说明。管理跨度图需要非负整数 count、humans、ai_per_human，节点密集时用精确总数代替。演示请显式使用样例数据。
- 品牌 JSON 和设计说明默认带制作日期，可用 `brand --no-date-stamp` 关闭。使用命令实际返回的路径作为后续输入。

### 编辑与预览

MCP 直接调用下表工具。CLI 使用 `deck 工具名 -d 参数.json`，也可用 `-d -` 读取标准输入。参数中的 data 是完整源 JSON 对象。除预览外可用 `-o` 将结果写入新的 JSON 文件。先保存带 ID 的版本，再基于同一份源文件编辑和比较。旧稿的自动封面不占用源页面 ID，预览会自动计入封面页码。

| 工具 | 参数 |
|---|---|
| plan_deck | title、outline（分行文本或数组）、可选 style |
| update_slide | data、id、patch（按顶层字段合并，嵌套字段整体替换） |
| insert_slide | data、slide、可选 after_id（默认追加） |
| reorder_slides | data、order（完整 ID 数组，显式封面放首位） |
| compare_versions | data、other（返回增删 ID、字段变化和顺序变化） |
| preview_slide | data、id、output_path（PNG），可选 theme、base_dir |

MCP 的 render_html 支持 auto_fix、save_source、force_export。export_asset 支持 force_export。预览仅用于检查单页，正式交付仍请运行导出检查。

### 验证

```bash
python3 -m unittest discover -s tests
python3 tests/run_visual_regression.py
python3 tests/run_delivery_regression.py
python3 tests/run_studio_regression.py
```

## v0.7.1 交付物命名规则（制作日期入文件名）

- **硬规则**：之后所有产出文件名都带制作日期前缀 `YYYY-MM-DD `（如 `2026-12-20 季度经营复盘.html`）。日期取**制作当天**（本机本地时间），**不是**分享/活动/交付日期；胶片 tag、封面日期属于内容，不能替代文件名里的日期。
- **默认生效**：CLI `render -o` / `export -o`（含 `-o` 缺省时按输入名默认导出的 PDF/PNG）与 MCP `render_html` / `export_asset` 都会自动补日期；文件名已含 `YYYY-MM-DD` 或 `YYYYMMDD` 时不重复添加（幂等）。
- **关闭方式**：CLI 加 `--no-date-stamp`；MCP 工具传 `no_date_stamp: true`。仅用于重渲染覆盖既有文件时。
- **同源一致**：HTML 与由它导出的 PDF/PNG 保持同一日期前缀，按制作批次归档；手工命名同样遵守此规则。
- 配套说明见 `skills/html-showcase/SKILL.md` 第五章。

## v0.7.0 科技发布会视觉升级与现场控场三大件

- **新增 `tech-keynote` 科技发布会主题 & 全局暗色材质层**：深空碳黑底 + 24px 精密微点阵坐标网格 + 跟随品牌色（`--accent-rgb`）的动态径向聚光光晕 + `1px` 顶部高光毛玻璃卡片 + `--font-mono` 等宽精密数字/编号字体栈；修复 `.slide-dark` 局部 CSS 变量作用域与深色高亮卡品牌色合成（彻底消除暗色页白卡穿帮与蓝色硬编码撞色）。
- **新增 2 类核心演示版式（`section` 篇章过场页 + `media-split` 设备壳实机截图页）**：
  - `layout: "section"`（别名 `section-divider` / `chapter`）：大号几何序号水印 + 篇章主命题 + 自动串联全场篇章的底部高亮进度轨。
  - `layout: "media-split"`（或在任意页/章节传 `media` 字段）：内置 `browser`（三圆点+地址栏+状态徽章浏览器壳）、`glass`（毛玻璃设备框）、`plain` 三种展示框，支持图文左右分栏或全幅实机展示，本地图片自动内联 base64。
- **现场讲演控场升级**：
  - **可选逐点揭示（`step_reveal: true`）**：按 `→/Space` 逐块亮出卡片、流程节点或指标，制造演讲悬念；静态导出 PDF/PNG 与 Chrome 视觉门禁自动 100% 全展开不丢内容。
  - **`B` / `.` 键一键黑屏控场（兼容主流无线翻页笔黑屏键）** + **`?` / `H` 键快捷键速查浮层**。
  - **演讲者控台双画面预览**：并排展示「当前投屏画面（悬停远程激光、点击远程聚光）」与「下一页画面缩略图」，补齐 `BroadcastChannel` 激光笔跨窗口同步。
- **SVG 图表质感与工程细节**：柱状图/瀑布图/折线图新增同色系微渐变高光，补齐 `donut` 环形图扫掠入场动效；`flywheel` 飞轮图改为智能双行 `<tspan>` 自动断行（告别 12/15 字暴力腰斩）；修正 `--stage-zoom` 对内联 SVG 文本的密度误算与 MCP Schema 字段完整度。

## v0.6.5 现场演示体验与可读性门禁（评审修复）

- **演讲者视图**：计时器改为墙钟计时（窗口切后台不再越走越慢），“本页剩余 / 超时”按本页实际用时计算；讲者窗口内可直接用方向键、PageDown、空格、回车翻页与 `T` 启停计时；新增**本页缩略预览**，悬停即在听众屏显示激光笔、点击触发聚光；窗口放大到 640×880，下一页备注区加高；目录与“下一页”标题对缺标题的 `data-hero` 版式改取 kicker（不再误显“第 N 页 / 已是最后一页”）。
- **演示主窗口**：快捷键忽略 Cmd / Ctrl / Alt 组合键（`Cmd+F` / `Cmd+R` / `Cmd+N` 不再误触发）；浮动工具栏默认隐藏，鼠标移动才出现、静置 2.2 秒淡出；全屏去掉固定 20px 留白，16:9 幕布无黑边。
- **减弱动态效果**：仅关闭动画与过渡，不再把整份稿降级为静态导出，导航、激光笔、聚光与 Tab 切换照常可用。
- **可读性与字号门禁**：10.5–13.5px 的正文、标签、徽章统一上调约 1px；`audit` 新增逐页等效字号检查（按舞台缩放换算，<12.5px 警告、<11px 报错）；slide-deck 正文密度阈值 460→380 字；旋转 90° 的 SVG 轴标签按短边判定字号，不再误报 `svg-text-scale`。

## v0.6.4 演示舞台字号体系与自适应填充

- **字号体系上调**：封面主标题 52px、页标题 33px、导语 16px、页脚 14px、全幅数据页主指标 142px、断言 26px、深色金句 34px，让文字在 1280×720 舞台上真正成体量。
- **按页密度自适应填充（Stage Fill）**：渲染时按内容区文本量自动分档缩放内容（稀疏页最高 1.22×、中等 1.15×、偏密 1.06×、密集页 1.0× 不动），把原本集中在上下与图表内部的留白收掉；内容区改为均匀分布，密集页自动降档以保护视觉门禁不溢出。
- 21 页旗舰与 6 页精选 Demo 回归后均零溢出、零新增告警。

## v0.6.3 三分钟视觉锤精选 Demo 与可配置讲演计时

- **`examples/visual-hammer-reel.json`**：从 21 页旗舰主题演讲抽出 6 页精华（封面 → `17%` 全幅数据 → 人机接力泳道 → ROI 瀑布 → 深色顿挫金句 → 二维码尾页），重编断言与讲者备注，无需前文即可独立开讲。产物 `demo_output/visual-hammer-reel.html` / `.pdf` / `-cover.png`，门禁 100 分、零溢出、6 页 16:9。
- **`duration` 顶层字段**：显式设定全场目标（如 `"3 分钟"`），驱动计时器超时预警与演讲者视图「全场目标」；缺省时自动汇总各页 `time`，再缺省才回退 45 分钟。讲者视图另支持「秒」级建议时长解析。

## v0.6.2 演示节奏层（第一版式）

- **全幅数据页 `data-hero`**：超大主指标 + 断言金句 + 支撑指标条 + 数据口径脚注，深色/浅色两种变体；低对比大号水印数字作视觉锤，KPI 计数动效、16:9 打印分页与视觉门禁照常生效。
- **演讲者视图增强**：独立窗口可直接翻页、控计时、目录快跳；新增本页要点、下一页备注预览、建议时长与实际用时偏差（超时高亮）及全场议程目录。

## v0.6.1 演示专业度与交付零瑕疵

- **封面 Logo 位**：演示胶片与文档封面支持 `logo` / `cover_logo`（本地图片自动内联 base64，深色封面建议用反白版）。
- **独立演讲者视图**：按 `N` 在独立窗口显示本页备注、建议时长、计时器与下一页预览；观众屏保持纯画面，备注不再挤窄舞台或投给听众。
- **静态导出零控件**：`?export=1` / 无头浏览器下自动隐藏浮动导航、激光笔、目录弹层与现场提示文字，外发 PNG 只含内容。
- **离线校验收紧**：外链校验覆盖 `<img>`、`<source>` 与 CSS `url()`，联网能过、断网裂图的漏网之鱼会被拦截。
- **环境自检不再假阳性**：`doctor` 真实启动一次无头 Chrome，受限环境自动启用 `--no-sandbox` 回退并写入结果。

## 核心能力

- **8 套专业商务模板**：
  - `client-proposal`：**对外客户共创方案 / 商业建议书**（呈送客户抬头、核心价值承诺、交互式阶段 Tab、甲乙双方协同分工双栏卡）
  - `slide-deck`：**16:9 商务演示与主题演讲胶片**（1280×720 缩放舞台、封面 Logo 与讲者背书卡、**全幅数据页 `data-hero`**、中场深色顿挫金句页、尾页微信二维码双栏、**可配置时长计时器（`duration`）**、**点击聚光灯**、**`O/G`键目录快跳**、**`L`键激光笔**、**`R`键重播动效**、**`N`键独立演讲者视图**、`F`键全屏，导出 PDF 自动生成原生 16:9 横版矢量胶片）
  - `diagnostic-report`：**客户业务体检 / 卡点诊断评估报告**（综合就绪度评分仪、红/黄/绿严重度卡点与处方清单、雷达图/行业水位对标）
  - `roadmap-blueprint`：**项目实施作战蓝图**（Stage-Gate 阶段门禁条、全宽里程碑甘特排期、风险护栏预案表）
  - `comparison-matrix`：多方案对比 / 决策矩阵（推荐列高亮、Trade-offs 拆解）
  - `kpi-dashboard`：核心经营指标看板
  - `executive-brief`：单页商务汇报 / 决策简报
  - `freeform`：自由 HTML 片段商务壳（兜底）

- **20 类内置矢量图表（12 类客户理解与讲演互动图 + 8 类量化诊断数据图）**：
  - **业务逻辑与讲演互动图**：`span-compare`（管理跨度）、`review-gate`（多源审阅）、`before-after`（改造前后价值跃迁）、`swimlane`（人机接力/跨角色泳道）、`architecture`（分层安全架构）、`flywheel`（数据闭环复利飞轮）、`flow`（阶段路线图）、`quadrant`（2×2 优先级四象限）、`gantt`（项目里程碑甘特图）、`timeline`（战略演进轴）、`review-slip`（人机接力异常审阅单 UI）、`checklist`（现场互动 1–9 键实时计分自测表）
  - **量化数据图**：`waterfall`（财务 ROI 瀑布桥接图）、`radar`（多维对标雷达图）、`bullet-target`（麦肯锡行业水位子弹图）、`bar`、`line`、`donut`、`funnel`、`progress`

- **客户品牌色提取与定制主题（`brand` / `extract_brand_theme`）**：
  - 从客户官网 URL、本地 Logo/PPT 截图或单个主品牌色（如 `--brand-color "#006B54"`）自动合成符合 WCAG AA 对比度的全套主题色阶、深色封面与 `DESIGN.md`，全局样式与 20 类 SVG 图表同步换肤。

- **Chrome 视觉溢出与排版自动门禁（`audit` / `audit_html`）**：
  - 导出前在无头 Chrome 中逐页实测 DOM：自动拦截 16:9 舞台纵向/横向溢出裁切、图片加载失败、标题孤字换行、单页文字密度过载及 SVG 渲染字号异常，给出量化评分与精确页码定位。

- **克制商务动效与静态导出零残影保护（`motion.py`）**：
  - 现场演示：Apple/Stripe 级阻尼缓动（`cubic-bezier(0.22, 1, 0.36, 1)`）、区块交错上浮、KPI 金融数字滚动计数、SVG 柱体生长与折线描绘、焦点呼吸光晕、**Click-to-Spotlight 点击聚光灯高亮**。
  - 静态导出：无头浏览器（`navigator.webdriver` / `?export=1`）与 `@media print` 自动跳过动画直达 100% 终态，交互式 Tab 在打印 PDF 时自动展开全部面板不丢信息。

---

## 快速验证（CLI）

```bash
# 1. 环境自检（真实启动无头 Chrome，受限环境自动回退）
./bin/html-showcase doctor

# 2. 精选 Demo：3 分钟 6 页视觉锤开场（推荐先打开这份）
./bin/html-showcase render \
  -t slide-deck \
  -d examples/visual-hammer-reel.json \
  -o demo_output/visual-hammer-reel.html \
  --theme consulting-navy \
  --audit \
  --export pdf

# 3. 旗舰样例：21 页「数字员工」主题演讲（含独立演讲者视图、全幅数据页、深色金句页、互动自测）
./bin/html-showcase render \
  -t slide-deck \
  -d examples/digital-employee-keynote.json \
  -o demo_output/digital-employee-keynote.html \
  --theme consulting-navy \
  --audit \
  --export pdf

# 4. 渲染对外客户共创方案（含泳道图/瀑布图/飞轮/甘特图/交互Tab）并导出 PDF
./bin/html-showcase render \
  -t client-proposal \
  -d examples/client-full-showcase.json \
  -o demo_output/client-full-showcase.html \
  --export pdf

# 5. 渲染客户业务体检诊断报告（含评分仪/雷达图/行业水位子弹图）
./bin/html-showcase render \
  -t diagnostic-report \
  -d examples/diagnostic-report.json \
  -o demo_output/diagnostic-report.html \
  --theme consulting-navy \
  --export png
```
