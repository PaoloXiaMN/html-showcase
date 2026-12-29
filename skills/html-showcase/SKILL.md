---
name: html-showcase
description: 科技商务提案、动态架构和截图热点演示。参考稿分析、命名偏好与品牌包。演示制作、问答式需求访谈、分镜策划、设计提案、内容锁定和分版交付。将客户共创方案、16:9 演示胶片、业务体检诊断、实施作战蓝图、决策对比与经营看板渲染为带克制商务动效与现场讲演聚光灯的离线单文件 HTML（内置 20 类矢量图表、客户品牌色定制主题与 Chrome 视觉排版自动门禁），并复用本机 Chrome 导出印刷级 PDF 或高清 PNG。
---

# HTML Showcase — 咨询级商务演示、20 类自动图表与讲演动效规范

## v1.9.9 演示配图与离线换图

### 商务演示默认标准

- 客户提案、投融资和管理层汇报默认 executive-tech，工程部署用 engineering-blueprint，发布会用 product-keynote。保留指定品牌与风格。深蓝、石墨灰、冷白为主，品牌色标记关键数据。对齐标题和图表基线，留出阅读空间。
- 每页围绕一个业务判断。讲清现有流程、技术机制、接口与权限、可验证的业务影响及决策条件。保留专业术语与必要限定，区分基线、试点目标和实测结果。例如“选型参数缺失时，系统暂停推荐，转交工程师核验”。避免过度口语化、泛化承诺和空泛修辞。
- 选用授权工业现场、设备细节、产品实机。架构和数据优先使用可编辑的 stack、process、comparison 等版式，按业务顺序展开。用真实截图标操作热点，缺图时注明待补。禁止把概念图当作交付证据。参见 examples/inspection.json。

### 写稿和选图习惯

- 新写稿先找到听众关心的事，用讲者自己的词。写清谁在什么情况下做了什么，必要时说明依据和限制。读一遍，去掉删了也不影响理解的开场、口号和重复结论。相邻页面避免反复用三段排比、反问和“不是……而是……”。
- 比如原稿明确写了“缺参数时工程师确认”，就写“参数缺了，工程师先核对”，无需再加“智能赋能，全面提效”。不要编造对白、现场细节、亲历或成效。保留已确认文案、引语、事实绑定、专业术语和内容锁。只改排版时不要动字。
- 每幅图先说清它帮观众看懂什么。优先选择贴题且已授权的原图，概念图用 image_brief 写一个具体动作或物件。看过成图再写图注，核对手势、书页、反射、场景连续性和裁切。避免连续使用相同机位、电影调色和摆拍合影。没有合适内容就留白。用户明确指定画风时沿用。
- 复读 preflight.copy 的页码和字段，逐条判断，按需改写可编辑草稿并复核。提示不代表作者身份，也不要求删除所有命中词。检查真实截图，保留 AI 概念图标记。

- 需要增加图片时，先看现有素材与页面用途。按需使用 photo 版式和 photos 数组，参见 examples/night-library.json。保留原文、账本、图表与锁定页。封面、场景、产品实机、证据和过渡页分别选图。按 E 可插图、换图和调焦。
- 项目中先调用 manage_project(operation="visual_director", genre="keynote", apply=false)，结合稿件调整 genre、density、art_direction。按标签或 slide_id 匹配项目 assets 内素材。需要自动配图时，逐条处理 generate，先移除敏感信息，再用宿主内置生图工具按 prompt 生成概念图并保存到项目 assets。不得上传客户原图、内部文案或密钥。工具不可用时保留原页，列明缺图。
- 汇总原有和新增素材，使用相同参数再次调用，传 assets=[{"file":"street.jpg","slide_id":"front","origin":"ai","credit":"ImageGen","alt":"雨夜书店","style":"雨夜暖光"}] 与 apply=true。request-original 仅使用经授权的实拍 real 或产品截图 product。缺失时保留原稿并列出待补素材。生成图标注 AI 概念图。
- 交付前核对图片来源与使用许可，检查实际渲染截图中的主体裁切、文字对比度、连续重复与风格。另存副本后再检查客户版。

## v1.9.6 原位编辑、拖拽对齐与本机草稿

在新生成的可编辑 HTML 中双击文字原位修改，按 Esc 取消，Ctrl / ⌘ + 回车确认。演示稿按 E 打开“拖拽对齐”，按住 Alt 临时关闭吸附。用“复位本页”清除模块偏移。离线文件默认在当前浏览器自动保存本机草稿。再次打开相同原文件，点“下载草稿”恢复副本。对外交付先另存 HTML 并运行交付检查。

## v1.9.5 交付检查与跨页版式核对

在 `render_html` 结果中查看 `preflight.evidence`，启用 `audit=true` 后查看 `preflight.visual`。交付前逐页核对差异和证据。客户版隐私检查失败时先修正原稿，不能强制导出。`deliver_project` 返回内部报告 `preflight_path`，仅发送客户版压缩包。

## v1.9.4 账本回写和交付一致性

- `update_facts` 默认合并条目字段。核对变更后的数字和证据，只有已核实才清除 `needs_review`。页面锁会检查解析后的值。客户版同步出现 `binding_conflicts` 时先核对差异，保留主稿。
- 在新生成的 HTML 按 I 修改账本并另存。正文、讲稿、ROI、对比条和标准柱形图可离线联动。复杂图表或特殊格式提示无法重算时，用插件更新项目并重新渲染。旧 HTML 需从源稿重新生成。

## v1.9.3 证据账本单点联动、图表/热点编辑与聚合 MCP 工具

- **可溯源证据账本（`facts`）**：严肃商业提案优先把基线、目标、公式与来源写入顶层 `facts`（如 `{"hours_before": {"value": 12, "unit": "小时", "status": "measured", "source": "纪要#L42", "quote": "..."}}`，衍生项用 `"formula": "(hours_after - hours_before) / hours_before", "format": "+.0%"`）。正文/标题/备注用 `{{key}}` 或 `{{key.source}}`，图表与 ROI 数值字段用 `"@key"` 单点联动。项目流通过 `manage_project` 的 `operation="update_facts"` 更新并自动生成 `FACTS.md`；待核实项标 `status="pending"`，禁止编造数字；`--no-notes` 客户版自动剥离内部账本与摘录。
- **浏览器内图表改数与截图热点打标**：按 `E`（或 `I` 直达证据账本）可在「📊 图表数据微调」迷你表直接改数值并即时重绘柱宽与变化率；在 `walkthrough: true` 的产品截图页选定热点编号后直接点击图片即可打标 `(x%, y%)` 坐标。未手工改动的 `{{key}}` 绑定在导出 JSON 或 `sync_edited_html` 回写时自动保留。
- **聚合 MCP 工具调用**：MCP 工具已收敛为 12 项——项目全流程统一调 `manage_project`（传 `operation`: `start_project | interview_brief | update_brief | suggest_narrative | create_storyboard | propose_design | approve_stage | lock_content | update_facts | verify_changes | review_project | director_review | optimize_project | quality_cycle | resume_project | deliver_project | apply_profile`），单稿与快照操作统一调 `deck_studio`（传 `operation`: `plan_deck | review_deck | insert_slide | update_slide | duplicate_slide | delete_slide | split_slide | reorder_slides | preview_slide | save_version | list_versions | restore_version | compare_versions`）；历史旧工具名仍保持兼容。

## v1.9.2 离线编辑、排版微调与 JSON 回写

- 新生成的演示和网页默认内置「编辑与排版」面板（右上角按钮或按 `E`）：支持文字与 SVG 图表标签修改（回车可精确断行）、列表/卡片/指标/表格行的复制新增与上下移位删除、当页讲者备注同步修改，以及单页内容缩放（`zoom`）、标题字号（`title_px`）、紧凑留白（`compact`）、双栏互换（`swap_cols`）与比例（`split_ratio`）、卡片列数（`cards_layout`）和深浅底色微调，内置实时溢出与标题孤字门禁提示。
- 浏览器内可直接「另存 HTML」（`Ctrl / Cmd + S`）或「导出 JSON」。当用户在浏览器中手工改完 HTML 后，调用 MCP `sync_edited_html`（或 CLI `sync-html`）传 `html_path` 与 `project_dir`（或 `source_path` / `output_path`）将文字、积木和版式修改无损回写至 `deck.json`，自动遵守项目 `locks` 锁定项并备份历史版本；`--no-notes` 脱敏 HTML 回写时自动保留主稿原有讲者备注。需要隐藏编辑入口时传 `data.editable=false`。

## v1.9.1 多轮复评

- 商业演示默认在定稿前走 quality_cycle，用户只要求渲染或跳过时遵循用户要求。先 start，默认 target=90、max_rounds=3。用 status 恢复。检查每一张 screens、稿件、任务书和原始证据。无法看图时保留待审状态。
- 按下方七维标准用 score 传 cycle_id、review_id、ratings、answers 和 auto=false。逐页列证据与建议，独立评分，不凑目标分。ready 时按 priorities 从 best_data 提出 next 的 scope 和 patches，保护必要信息、来源、事实和客户边界。不使用无依据数字，不用改写掩盖证据缺口。缺材料或不能安全提升时用 stop 并写 stop_reason。
- 每次 awaiting_review 继续读图和打分，直到达到目标、达到上限或停止。展示 report、best_preview 和缺失材料。仅用户明确同意后用 apply 传 cycle_id 和 review_id=best_id。报告仅供内部使用。

## v1.9.0 商业演示设计总监

- 商业提案进入审阅时调用 director_review。先用 review_project 检查常规项目。阅读稿件与任务书，并实际查看 screens 每一张 PNG，评估标题、远距离可读性、图表重点、留白、科技视觉、节奏与品牌。不具备读图条件时保持待审阅。不得将 Chrome 分数当作商业分。
- 对照 score.weights 给出七项整数分，各项用 {points,notes:[{page,reason,fix}]} 列具体依据和建议，视觉专业度覆盖每一页。通过 director_review 回传 review_id 与 ratings，按角色和提案内容写 answers，键为 1–10 的字符串编号。未知事实标待确认，不编造财务、合规或客户数据。
- 用 optimize_project 的 scope 选择 light、visual、business 或 full。商业改写先根据审阅意见生成 patches，例如 {"3":{"title":"新的结论"}}。遵守已有锁定，提供 comparison 供用户审阅，只有用户确认后才传 candidate_id 与 apply=true。改动后重新审阅。评审截图、模拟答辩和含讲稿的对比页只供内部使用。

## v1.8.0 动态架构与产品演示

- 需要分步讲流程、架构或展示产品时，使用 stack、process、value-chain、workspace 或 product-focus，设 walkthrough=true。每页 2–5 个 items，每项 title、desc、detail。箭头按数组顺序连接。涉及部署请确认 boundary。要点在静态版会全部展开，detail 不得含内部讲稿或私密信息。
- 产品页可给 image 与 alt，各项用 x、y 指定从左上角开始的百分比位置。先确认截图可以对外展示。没有截图时用文字行，不能冒充实机截图。参考 examples/enterprise-ai.json 与 docs/v1.8.0.md。渲染时给 base_dir 指向素材目录，交付前确认图片已嵌入，复核浏览器和 PDF。

## v1.7.0 科技商务演示

客户提案优先 executive-tech。发布会、智能科技、工程评审、投研分别选 product-keynote、ai-intelligence、engineering-blueprint、strategic-analytics。访谈每轮最多三问，确认决策、基线、实测依据、异议和可用素材。缺失数据标为待补充，预测与实测分开。按 [12 页案例](../../examples/enterprise-ai.json) 组织分镜，用 [构图指南](../../docs/v1.7.0.md) 选择 layout。

## 1.6 品牌与偏好

- 用户指定参考稿时调用 design_profile，action=inspect，source 为本地文件。PPTX 读取主题，HTML 识别样式，图片和 PDF 首页只估算配色。说明哪些来自原稿、哪些是建议。不要承诺完整复刻。
- 用户指定多个项目时才用 learn，projects 传目录列表。只把多数共同偏好作为建议。用户要求保存后用 save，name 为配置名，settings 传确认的参数。用 inherit 继承旧版，project_dir 提取单项目的设计设置。仅按明确要求附带 logo。不要将正文、客户和讲稿写入偏好。
- list、show 查看配置与版本。restore 用 version 恢复为一个新版本。export 指定空的 output_dir，预览使用虚构示例。交给其他人前核对 Logo 权限和配置内容。
- 新项目、三方向试排和直接渲染通过 profile 选择名称。已有项目用 apply_profile，保留旧稿快照，遇到锁定先报告。审阅时检查 profile_differences。仅按用户选择应用品牌，不能跨客户默认复用。

## 1.5 演示设计顾问

用户要制作演示时优先用项目流程，已有明确的直接渲染、导出或局部修改指令可沿用原工具。用用户的语言自然对话，工具参数由助手填写。不要让用户写 JSON。

1. 从对话和已授权材料提取已知信息。已有项目用 resume_project，新项目用 start_project，传独立空目录 project_dir、title、brief 和可选 data、base_dir。brief 字段包括 goal、audience、minutes、editing、materials、boundary、visual、outputs。评估文件里已有的结论、来源、缺口和保密边界，不编造事实。用户只要美化时用 design，赶时间用 quick，明确全权委托时用 autonomous，其他用 consultant。
2. 用 interview_brief 取得问题，与上下文比对，已知项直接 update_brief。每轮最多问三个，给出选项、推荐及简短理由。允许直接回答、跳过或返回。update_brief 的 brief 保存答案，skip 为跳过的字段名数组，defaults 为 true 接受余下推荐。用户说全程由你决定时用 mode=autonomous，不再重复提问。只接受当前推荐不代表确认后续阶段。
3. 用 suggest_narrative 选择叙事。根据资料起草逐页论点、素材、来源、版式理由 rationale、讲稿 notes、过渡 transition 和时长，用 create_storyboard 的 outline 或 data 保存。顾问模式展示任务书和分镜，等用户确认后调用 approve_stage，stage 为 outline。不要代替用户确认。
4. 用 propose_design 提供三个不同的 designs，解释各自适用场景，展示 options.html。用户选择后再调用同一工具，传 design 和可选 design_map（如 cover、section、content、data-hero、closing），展示 design.html。顾问与设计模式确认后记录 design。设计模式保持文字和数字不变。
5. 修改前用 lock_content 保留用户指定的完整锁列表。verify_changes 先预检候选 data，说明变化与冲突，不能自行解锁。未违反要求时用 apply=true 保存，再检查确认状态。只修改请求涉及的部分。
6. 以内容编辑、视觉设计、数据审核、演讲教练四个视角审阅。核对原始材料、数字、逻辑、投屏排版和演讲节奏。review_project 用 comments 记录真实意见和未核实项，audit=true 检查浏览器排版。给出完整预览和待办，顾问及设计模式确认后记录 final。
7. deliver_project 生成分开的客户包和内部包。核对保密边界，区分收件人，不代发。快速模式沿用原资料，跳过强制确认；自主模式主动策划、选风格并完成审阅。交付路径按工具实际返回值报告。

## 1.4 视觉方案与总览

- 用 list_templates 查看 designs。用 preview_designs 传入 data 和 output_path 生成三个设计方向的 HTML，designs 可指定三个不同标识。gallery 为 true 时展示十种。无须为了试排补造数据。预览只取代表页，不写入讲稿，正文仍需核对。
- 将选中的 design 传给 render_html。用户已指定品牌或主题时保留其配色。未指定风格的旧稿保持原样。design 管视觉版式，style 管叙事。
- 检查 review_deck 的 visual_review.issues，按原稿页码复核重复结构与高密度页。不要自动删减原文。导出前运行实际排版检查。按 T 浏览和搜索全稿缩略图，按 Esc 退出。

## 1.3 阅读与临时批注

- 现场演讲推荐 start_view 为 slides。另存客户版可设置 start_view 为 mobile 和 include_notes 为 false，窄屏直接连续阅读。V 切换模式，点击百分比还原适宽。
- 演讲者可按 P 开关画笔、按 Ctrl 或 Cmd + Z 撤销。刷新会清空笔迹。批注仅在放映画面显示，不随导出保存。
- 复核阅读和放映模式的页码切换、放大阅读、互动题、首页数字与打印效果。

## 1.2 现场检索与客户分享

- 对外发送的演示 HTML 建议用 no_notes 为 true 或 --no-notes，核对 notes_included，演讲者稿单独保留。不要把含备注的源稿、对照报告当客户成品。
- 告知演讲者按 O、G 或 / 搜索正文或输入 #页码，用 ↑ ↓ 预览，Enter 跳转，Esc 取消。主屏目录也会展示给观众，预览包含完整页面。需要私下看稿时使用 N 打开演讲者视图。
- 交付前测试搜索、中文输入确认、手机列表、横滑及自测数字键，确认没有误翻页。

## 1.1 投屏排版审阅

- 先看 review_deck 返回的 layout_tips。封面只保留能补充主标题的信息。已提供的文字与数值不擅删，按用户要求决定是否隐藏副标题（show_subtitle）或精简辅助数据（support）。
- 以完整语义为断行单位。并列卡片的标题、说明与交付物对齐。优先让分号后另起一行，检查末行孤字、拆开的数字单位和英文。必要时在 body、desc 用 JSON 换行符指定断点，wrap 为 off 可关闭自动断句。
- 独立短流程可开 icons，按实际含义选 tool、chat、flow、org，current 与 forecast 必须有原文依据。风险明确时用 signal 的 green、amber、red，保留文字标签。不要仅凭顺序推断风险。
- 用 Chrome 预览，检查窄屏列数、深色页对比度、单列自测长句及不同得分。原稿要求保留文字时，去除新增换行后比对原文、数字、备注。示例在 tests/projection-example.json。

## 1.0 版本工作流

- 用 plan_deck 的 audience、goal、duration_sec 指定受众、目标、时长。用 review_deck 检查逐页时间、节奏和待核实依据。
- 需要保留历史时用 save_version 保存 project_dir、data、label，记下 version_id。list_versions 查询，restore_version 只另存到新文件。快照保留引用路径，原素材应随项目保存。
- split_slide 按 cut 拆独立列表，duplicate_slide 复制，delete_slide 从新稿移除。保持页面 ID，向 compare_versions 传 report_path 生成并排对照 HTML。报告含备注，供内部审阅。
- 提取品牌时可给 extract_brand_theme 传 logo，render_html 可复用返回的 brand_kit。

## 一、8 套专业商务模板选型

| 模板名 | 适用场景 | 核心专属模块 |
| :--- | :--- | :--- |
| **`client-proposal`** | **对外客户方案 / 商业建议书** | 呈送客户抬头、核心价值承诺、交互式阶段 Tab、20 类图表、**甲乙双方分工双栏卡** |
| **`slide-deck`** | **16:9 现场演示 PPT / 科技发布会与高层演讲胶片** | `1280×720` 舞台、**`tech-keynote` 微网格光晕科技主题**、**篇章过场页（`layout: "section"`）**、**全幅数据页（`layout: "data-hero"`）**、**带浏览器/毛玻璃壳的实机截图页（`layout: "media-split"` / `media`）**、**逐点揭示（`step_reveal: true`）**、**`B/.` 键黑屏控场**、**`?` 键速查浮层**、**`N` 键双画面预览演讲者控台**、导出原生 16:9 矢量 PDF |
| **`diagnostic-report`** | **售前业务体检 / 卡点诊断评估报告** | **综合就绪度评分仪**、红/黄/绿严重度卡点与处方清单、雷达图/行业水位对标 |
| **`roadmap-blueprint`** | **项目立项 / 交付实施作战蓝图** | **Stage-Gate 阶段门禁条**、全宽里程碑甘特图（`gantt`）、风险预案与护栏表 |
| **`comparison-matrix`** | 多方案选型、供应商评估、路线取舍 | 推荐列高亮对比矩阵、可选雷达对标、各方案收益与核心代价（Trade-offs）卡片 |
| **`kpi-dashboard`** | 经营月报、现金流与毛利监控看板 | 顶部色彩编码 KPI 卡、多维 SVG 图表网格、数值右对齐明细表、管理层洞察 |
| **`executive-brief`** | 单页高管简报、项目周报、投资备忘 | 密级角标、TL;DR 核心结论、KPI 条、支持 Tab 与 20 类图表、责任矩阵 |
| **`freeform`** | 特殊版式自定义 HTML 片段兜底 | 自动继承商务主题、动效聚光灯、打印保护与零外链校验 |

### 5 套商务与科技视觉主题（`theme`）
- **`tech-keynote`（科技发布会 · 强科技感首选）**：深空碳黑底 + 精密微点阵坐标网格 + 品牌色动态径向聚光光晕 + `1px` 顶部高光毛玻璃卡片 + `--font-mono` 精密数字栈。适合产品发布、AI/数字员工路演、客户高管科技共创。
- **`consulting-navy`（投行深蓝）**：麦肯锡/投研冷灰白底 + 深蓝微光页眉封面，适合正式商业方案与管理层主题分享。
- **`editorial`（咨询纸感 · 默认）**：暖白纸感 + 深海青绿强调色，适合深度战略简报与长文档阅读。
- **`executive-dark`（深海暗色）**：大屏监控与晚间会场投屏看板。
- **`clean-light`（极简打印白）**：零阴影高反差黑白打印公文风。

---

## 二、演示策划与 20 类可视化组件

- 原始提纲可交给 `plan_deck`。选择 keynote（简洁）、consulting（密集）、storytelling（叙事）、workshop（逐点讨论）或 executive（决策摘要）。保留原意，补证据清单须交由人工核实。根据表达需要选择图表、短句或列表。
- 在 `render_html` 传 `save_source: true` 保存可编辑源稿。按稳定 ID 用 update_slide、insert_slide、reorder_slides 编辑，compare_versions 比较，preview_slide 预览。参数详见 README。
- 正式材料禁用未经确认的示例数据。不要改写业务数字来适配版式。审阅门最多 4 个来源、5 项内容、2 行结果说明。超出请先拆页。
- 可选 `auto_fix: true` 仅适用于演示稿，修改后复核 changes 和续页备注。导出默认检查，ok 为 false 时不能当作交付成功。超过 14,000 像素的长文档优先导出 PDF。

### A. 客户秒懂的 12 类业务逻辑与讲演互动组件（讲价值、讲分工、讲治理、做互动）
1. **`before-after`（改造前后价值跃迁图）**：支持双卡对照（`before` / `after` / `badge`）或逐维度桥接（`rows: [{dimension, before, gain, after}]`）。
2. **`swimlane`（人机接力 / 跨部门协同泳道图）**：讲清“上了 AI 后业务员、AI、专家各自干什么、谁拍板”。传 `stages: [...]` + `lanes: [{role, sub, is_ai, cells: [[{title, desc, gate: true}]]}]`。
3. **`architecture`（分层架构 + 贯通安全护栏图）**：传 `guardrail`（右侧竖向安全柱）+ `layers: [{name, sub, highlight, items}]`。
4. **`flywheel`（业务数据闭环复利飞轮图）**：讲清“为什么越用越准”。传 `center_title` + `nodes: [{title, desc, highlight}]`。
5. **`flow`（分阶段流程 / 交付路线图）**：传 `steps: [{phase, title, duration, desc, deliverable}]`（或直接传 `"阶段一（第1周）：标题 — 说明"` 格式的 `bullets` 由引擎自动升级）。
6. **`quadrant`（2×2 场景切入优先级四象限）**：右上角“速赢首选区”自动高亮 + 焦点呼吸光晕。传 `x_label`, `y_label`, `points: [{label, x, y, note, highlight}]`。
7. **`gantt`（项目里程碑排期甘特图）**：传 `periods: ["W1".."W6"]` + `tasks: [{label, start, end, owner, milestone, highlight}]`。
8. **`timeline`（战略演进与里程碑时间轴）**：传 `events: [{time, title, status, desc, highlight}]`。
9. **`review-slip`（人机接力异常审阅单 UI）**：具象展示 PASS/REJECT/ESCALATE 三态分流、前后数值差异、制度依据引用与批注回流沉淀（`counts`, `item_title`, `before_value`, `after_value`, `evidence`, `rule_backprop`）。
10. **`checklist`（现场互动 1–9 键实时计分自测表）**：左栏可点击/按键 `1–9` 勾选（`0` 重置），右栏实时计算就绪度得分（带微弹跳反馈）与分档诊断处方（`items: [{title, desc}]`）。
11. **`span-compare`（管理跨度 / 人机混合编队对比树）**：左右对照传统管理树（如 1→8 人）与 AI 时代混合编队（如 1→5 骨干 + 30 AI 助手），传 `left: {title, count}`、`right: {title, humans, ai_per_human}`。
12. **`review-gate`（多源汇流「变更审阅门」流程图）**：左侧 2–4 个业务/AI 单元虚线汇流 → 中间标准审阅单（异常高亮行自带左到右扫掠动效）→ 轻推脉动箭头指向右侧正式执行与规则回流闭环，传 `sources`、`gate_title`、`items: [{text, highlight}]`、`outcome_title`、`outcome_lines`。

### B. 量化说服的 8 类财务与诊断数据图（讲 ROI、讲差距、讲趋势）
13. **`waterfall`（财务 ROI / 成本拆解瀑布图）**：给老板算净收益账最直观！传 `unit: "万"`, `items: [{label: "原年成本", value: 320, kind: "total"}, {label: "审单节省", value: -85, tone: "success"}, ..., {label: "净成本", value: 0, kind: "total"}]`。
14. **`radar`（多维能力成熟度 / 竞品对标雷达图）**：支持 1–3 条序列叠印对比。传 `axes: [...]`, `series: [{name: "现状基线", values: [...], muted: true}, {name: "方案目标", values: [...]}]`。
15. **`bullet-target`（麦肯锡子弹图 / 行业基准水位图）**：展示当前指标对比行业水位与承诺目标线。传 `items: [{label, value, target, max}]`。
16. **`bar`（克制单色阶焦点柱状图）**：极值/重点项自动主色高亮并附占比，支持 `target` 目标虚线（只传含数字列的 `table` 时引擎也会自动补画）。
17. **`line`（趋势折线图）**：带路径描绘动效、末端呼吸焦点与目标虚线。
18. **`donut`（结构占比环形图）**：同色系商务色阶 + 虚线对齐图例。
19. **`funnel`（筛查 / 转化漏斗图）**：自动标注每层环比转化率与累计留存率。
20. **`progress`（目标达成进度条）**：紧凑里程碑达成度展示。

---

## 三、专业商务动效与现场讲演规范（引擎已自动注入，严禁手写花哨特效）

1. **克制阻尼准则**：全站统一使用 `cubic-bezier(0.22, 1, 0.36, 1)`（`280ms–620ms`），包含区块交错上浮、KPI 金融数字滚动计数、SVG 柱体生长、折线路径描绘与流向虚线。**严禁在 `freeform` 或 `extra_css` 中编写旋转、弹跳、闪烁等廉价动画。**
   - **舞台字号与自适应填充**：演示胶片已内置上调后的字号体系（封面 52px / 页标题 33px / 全幅数据主指标 142px / 深色金句 34px），并按每页内容密度自动分档放大内容区（最高 1.22×），避免文字在 16:9 舞台上显得小而空；密集页自动降档保护门禁。**不要再用 `extra_css` 手动放大字号或改 `--stage-zoom`，会自动破坏分档与溢出保护。**
2. **现场讲演交互能力（可提示用户使用）**：
   - **点击聚光灯（Click-to-Spotlight）**：演示时点击任意卡片、流程节点、泳道块或架构层，该模块自动高亮微抬、其余模块柔和降暗，引导客户视线；按 `Esc` 或再点一次恢复。
   - **交互式阶段切换（`tabs`）**：在章节中传入 `tabs: [{label: "一期速赢", diagram: ...}, {label: "二期扩展", diagram: ...}]`，现场点击平滑切换，打印 PDF 时自动展开全部标签页不丢内容。
   - **胶片快捷键**：`←/→/Space` 推进步骤与翻页（自动触发当页图表动效）、`N` **独立双预览演讲者控台**、`O/G` 幻灯片目录快跳、`B` 或翻页笔 `.` **一键黑屏控场**、`L` 红色激光笔、`R` 重播当页动效、`F` 全屏、`?` 快捷键速查浮层、`1–9` 互动自测勾选（`0` 重置）、点击计时器暂停/双击归零。
   - **逐点揭示（`step_reveal: true`）**：在顶层或单页设 `step_reveal: true`（可选 `step_initial: 1`），现场按 `→/Space` 逐块亮出卡片、流程节点或支撑数据，保持演讲悬念；静态导出 PDF/PNG 与门禁巡检时自动 100% 展开绝不漏打。
   - **篇章过场页（`layout: "section"`）**：长场演讲切换篇章时使用，传 `section_num: "01"`、`eyebrow`、`title`、`subtitle`；引擎自动生成大号几何序号水印，并自动串联全场所有 `section` 页生成底部篇章高亮进度条。
   - **产品实机截图/架构展示框（`layout: "media-split"` 或 `media` 字段）**：传 `media: {src, caption, frame: "browser" | "glass" | "plain", url_bar: "GrapHub · Enterprise Workspace", badge: "数据不出域"}`，可配 `cards` / `bullets` 自动组左右分栏（`media_position: "right" | "left"`），也可单独全幅展示；本地图片自动转 base64。
   - **独立演讲者控台（Presenter View）**：按 `N` 在单独窗口打开，并排显示**当前页投屏画面**（悬停远程指激光、点击远程聚光）与**下一页画面缩略预览**，含逐点揭示步骤角标、要点、备注、建议时长与实际用时偏差、墙钟计时器、黑屏控场按钮与全场议程快跳（`postMessage` + `BroadcastChannel` 双通道同步）。
   - **全幅数据页（`layout: "data-hero"`）**：一场演讲里至少安排一页作为视觉锤——只讲一个数字。传 `metric: {value, unit, label, delta, tone}` + `claim`（断言金句）+ `support: [{value, label, note}]` + `source`（数据口径），可选 `kicker`（引导句）、`light: true`（浅色变体，白天会场/印刷）、`watermark`。引擎自动生成低对比大号水印数字、超大 KPI 计数动效、支撑指标条与页脚口径；别名 `full-data` / `hero-metric`。**严禁在此页堆图表或长段落**，一页一个数字。
   - **可配置讲演计时（顶层 `duration`）**：传 `"3 分钟"` / `"45 分钟"` 等设定全场目标，计时器超时预警与演讲者视图「全场目标」同步生效；缺省自动汇总各页 `time`。各页 `time` 支持「秒 / 分钟 / 小时」，讲者视图按本页建议时长计算超时偏差。
3. **3 分钟视觉锤精选 Demo（`examples/visual-hammer-reel.json`）**：做开场 / 试讲 / 能力展示时优先复用这份样例——从 21 页旗舰主题演讲抽出 6 页（封面 → `17%` 全幅数据 → 人机接力泳道 → ROI 瀑布 → 深色顿挫金句 → 二维码尾页），每页重写断言与讲者备注，无需前文即可独立开讲。编排纪律：**一页一个视觉锤，张弛交替，别把长场内容压缩进短场**。
4. **静态导出零残影、零控件保护**：通过 `export_asset` 导出 PDF / PNG 时，引擎自动识别无头模式与 `?export=1`，跳过动画直达 100% 终态，并隐藏浮动导航条、激光笔、目录弹层与现场提示文字，确保外发图片与 PDF 只有交付内容。

---

## 四、客户品牌色定制、封面 Logo 与 Chrome 视觉排版自动门禁

1. **客户品牌色一键提取（`extract_brand_theme` / CLI `brand`）**：
   - 支持直接传入客户 Logo / PPT 截图（PNG/JPG/SVG）、客户官网 URL 或单个主品牌色（如 `#006B54`），自动合成满足 WCAG AA 对比度的全套 20 项 CSS Token、深色封面背景、专属 6 色图表色阶与 `DESIGN.md` 规范。
   - 在 `render_html` 的 `brand_theme` 参数、JSON 顶层 `brand_theme` 字段，或 CLI `--brand-color` / `--brand-file` 中传入即可生效。
2. **封面 Logo 位**：演示胶片传 `logo` / `cover_logo`，文档模板传 `logo` / `client_logo`；本地图片路径在渲染时自动内联为 base64（深色封面建议用反白版），不破坏离线单文件。数据口径脚注用 `source` 字段。
3. **Chrome 视觉溢出与排版自动门禁（`audit_html` / CLI `audit`）**：
   - 交付外发 PDF 前务必运行 `audit_html`（或 `render --audit`）。引擎在 Chrome Headless 中逐页实测 DOM：自动拦截 16:9 纵向/横向溢出裁切、裂图、标题孤字换行（1–2 字尾行）、单页字数过载（>380 字）、逐页等效字号偏小（<12.5px 警告、<11px 报错）及 SVG 文字渲染字号异常，并给出 0–100 质量评分。
4. **环境自检与离线校验**：`doctor` 会真实启动一次无头 Chrome（受限环境自动 `--no-sandbox` 回退），只报"浏览器存在"不算通过；零外链校验已覆盖 `<img>`、`<source>` 与 CSS `url()`，外链图片会被拦截。

---

## 五、交付物命名规则（硬规则 · v0.7.1 起）

1. **一律带制作日期**：之后所有产出文件名都加 `YYYY-MM-DD ` 前缀，例如 `2026-12-20 当团队里来了数字员工-上海客户专题分享.html`、同源 `.pdf` / `.png`、内容源 JSON、品牌主题 JSON 与 `DESIGN.md`。日期取**制作当天**（本机本地时间），**不是**分享 / 活动 / 交付日期。
2. **内容里的日期不算数**：封面 tag、页脚、章节日期属于内容口径，不能替代文件名日期。
3. **默认自动生效**：CLI `render -o` / `export -o`（含 `-o` 缺省时按输入名默认导出的 PDF/PNG）与 MCP `render_html` / `export_asset` 默认补日期；文件名已含 `YYYY-MM-DD` 或 `YYYYMMDD` 时不重复添加（幂等）。仅需重渲染覆盖既有文件时用 CLI `--no-date-stamp` 或 MCP `no_date_stamp: true`。
4. **同源一致**：HTML 与其 PDF/PNG、内容源 JSON 用同一日期前缀，按制作批次归档与回溯版本；手工命名同样遵守此规则。
