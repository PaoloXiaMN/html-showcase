# HTML Showcase

**简体中文** · [English](README.en.md) · [v1.9.9 更新说明](docs/v1.9.9.md) · [Apache 2.0](LICENSE)

用 Python 或 AI 助手把 JSON 生成可离线打开的 HTML 演示文稿、提案和报告。演讲时在幻灯片上画重点，结束后把同一份文件切换到连续阅读模式。需要打印或插图时，可另存为 PDF 或 PNG。

![虚构的社区换书活动示例。100 本书中有 38 本推理小说，右侧列出次日陈列建议。](assets/preview.jpg)

*由[换书活动示例](examples/quickstart.json)生成的第 2 页。数据为虚构，可自行修改。*

## v1.9.9 演示配图与离线换图

用[城市夜读计划](examples/night-library.json)体验八种图文版式。按 E 编辑图片，调整焦点、缩放与遮罩。项目可按页匹配本地素材，并列出需要补拍或生成的图片。[使用说明](docs/v1.9.9.md)

## v1.9.6 原位编辑、拖拽对齐与本机草稿

[Guide](docs/v1.9.6.md)

## v1.9.5 交付检查与跨页版式核对

[Guide](docs/v1.9.5.md)

## v1.9.4 账本编辑与交付一致性

[操作指南](docs/v1.9.4.md) · 浏览器修改账本后，文字、讲稿、ROI 和常用柱形图同步更新。客户版回传保留未修改的绑定，遇到数据冲突停止写入。局部改数保留证据并提醒复核。页面锁检查公式计算结果。旧 HTML 需从源稿重新生成。

## v1.9.3 证据账本联动、图表/热点编辑与 CDP 提速

[操作指南](docs/v1.9.3.md) · 在顶层 `facts` 集中定义基线、目标、公式与出处摘录，全稿文字用 `{{key}}`、图表与 ROI 数值用 `"@key"` 单点联动（客户脱敏版自动剥离内部账本与摘录）。浏览器编辑面板新增 **📊 图表迷你表改数重绘**、**📍 产品截图点击打 `(x%, y%)` 热点** 与 **📑 证据账本检视（`I` 键）**。MCP 工具面收敛为 12 个正交工具（100% 兼容旧工具名调用），`all_slides` 逐页截图升级为单实例 Chrome CDP 连拍（提速 5–10 倍）。

## v1.9.2 离线编辑与排版微调

[操作指南](docs/v1.9.2.md) · 新生成的演示和网页默认内置离线编辑与排版工作台。用浏览器打开 HTML，点击右上角「编辑与排版」或按 `E`：

- **文字与积木编辑**：点选标题、正文、卡片、表格或 SVG 图表标签直接改字（回车可精确手工断行）；选中列表项、卡片、指标或表格行时，可一键**复制新增、上下移动或删除**。演示稿开启讲稿时支持同面板修改当页讲者备注。
- **本页可视化排版与实时门禁**：当场调节内容缩放（`80%–125%`）、标题字号（`A- / A+` 消除孤字）、紧凑留白、深浅底色、双栏左右互换与宽度比（`50:50` / `58:42` / `65:35` / `42:58`）及卡片列数（`2 / 3 / 4 列`）。面板顶部实时提示纵向/横向溢出与标题孤字预警。
- **双格式保存与回写项目**：按 `Ctrl / ⌘ + S`「另存 HTML」下载可继续编辑的纯净副本，或点「导出 JSON」下载结构化源稿；也可用 `python3 bin/html-showcase sync-html 已编辑.html --project ./项目目录`（或 MCP `sync_edited_html`）校验锁定项并无损回写 `deck.json`。对外交付需隐藏编辑入口时传 `data.editable=false`；`--no-notes` 脱敏稿回写项目时自动保留原内部讲稿。

## v1.9.1 多轮复评

[操作指南](docs/v1.9.1.md) · 默认目标 90 分，原稿外最多优化三轮。保留技术排版通过且综合分最高的版本，提供逐轮对比和失分清单。需要宿主模型或人工看图评分。

## v1.9.0 商业演示设计总监

[使用指南](docs/v1.9.0.md) · 商业逻辑检查、逐页截图、七维评审、节奏规划、六类决策者模拟答辩、四种优化范围。先看修改对比，确认后应用。综合分由宿主模型或人工提供，独立于 Chrome 排版检查。

## v1.8.0 动态架构与产品演示

[操作指南](docs/v1.8.0.md) · [虚构合同审核提案](examples/enterprise-ai.json)。第 5 页讲流程，第 6 页讲内网架构，第 8 页点击产品热点并放大。PDF 会展开所有步骤。

```sh
python3 bin/html-showcase render -t slide-deck -d examples/enterprise-ai.json -o demo.html --no-date-stamp
```

## v1.7.0 科技商务演示

客户提案优先 executive-tech。发布会、智能科技、工程评审、投研分别选 product-keynote、ai-intelligence、engineering-blueprint、strategic-analytics。访谈每轮最多三问，确认决策、基线、实测依据、异议和可用素材。缺失数据标为待补充，预测与实测分开。按 [12 页案例](examples/enterprise-ai.json) 组织分镜，用 [构图指南](docs/v1.7.0.md) 选择 layout。

## v1.6.0 个人偏好与企业品牌库

[查看完整操作指南](docs/v1.6.0.md) · [虚构品牌示例](examples/night-library-profile.json)

从选定的本地项目统计共同偏好，或从 PPTX、HTML、PDF 和图片提取设计线索。确认后按名称保存，导出可携带的品牌包。新项目固定所选版本，旧项目保持原样。

```sh
python3 bin/html-showcase profile save night --source examples/night-library-profile.json
python3 bin/html-showcase profile export night -o demo_output/night-kit
python3 bin/html-showcase render -t slide-deck -d examples/studio.json --profile night -o demo_output/night.html
```

## v1.5.0 演示设计顾问

[问答与项目流程指南](docs/v1.5.0.md) · [上一版说明](docs/v1.4.0.md)

在助手里说「用顾问模式帮我做一场客户演讲，先问清需求，再确认大纲、设计和成品」。或在项目根目录运行以下命令，按提示试做，退出后可用同一目录继续。

```sh
python3 bin/html-showcase guide ./night-project --deck examples/studio.json
```

支持快速、顾问、设计和自主模式。保留原稿时可锁定文字、数据、顺序和讲稿。客户包和内部包分开保存。

## v1.4.0 视觉设计工作室

[在线浏览十五种风格与 45 张实拍图](docs/gallery/README.md) · [下载交互画廊](https://github.com/PaoloXiaMN/html-showcase/releases/download/v1.4.0/HTML-Showcase-Gallery.html) · [示例源稿](examples/studio.json)

先用自己的内容试排，再决定整套演示的风格。下载项目后在根目录运行以下命令。

```sh
python3 bin/html-showcase preview -d examples/studio.json -o preview.html --no-date-stamp
python3 bin/html-showcase render -t slide-deck -d examples/studio.json --design swiss-grid -o talk.html --no-date-stamp
python3 bin/html-showcase review -d examples/studio.json
python3 bin/html-showcase gallery -d examples/studio.json -o gallery.html --no-date-stamp
```

1. 打开 `preview.html`，默认对比战略咨询、产品发布、现代东方。点击页面放大，选择后复制 `--design` 参数，替换第二条命令中的选项。可用 `--designs swiss-grid warm-human ai-future` 自选三个不同风格。
2. 打开 `talk.html`，按 **T** 浏览全稿缩略图。输入关键词或页码筛选，点击跳页，按 Esc 返回。总览会投到主屏，可能显示尚未揭示的内容。
3. `review` 按原稿页码报告连续三页以上的重复结构与高密度页面。结果只作提示，实际溢出另用 `audit` 检查。
4. 打开 `gallery.html`，用相同文稿预览全部十款风格。样稿最多三页，优先选封面、数据和观点页，不写入讲稿。源文件与客户素材请妥善保管。

`--design` 控制构图，`--theme` 可覆盖默认配色。JSON 根字段 `design` 与提纲叙事字段 `style` 独立。未指定设计时沿用旧版排版。MCP 客户端可重新运行 `init-mcp` 并合并配置，使用 `preview_designs`、`render_html` 和 `review_deck`。

## 生成第一份演示

需要 Python 3（已在 3.9.6 测试），无需安装第三方 Python 包。生成和验证 HTML 无需 Chrome。排版检查以及 PDF、PNG 导出需要本机安装 Chrome 或 Edge。

下载 [Release 源码包](https://github.com/PaoloXiaMN/html-showcase/releases) 并解压，进入项目根目录。也可用 Git 获取最新版。

```sh
git clone https://github.com/PaoloXiaMN/html-showcase.git
cd html-showcase
```

```sh
python3 bin/html-showcase render -t slide-deck -d examples/quickstart.json --theme consulting-navy --no-notes --no-date-stamp -o demo_output/books.html
python3 bin/html-showcase validate demo_output/books.html
```

用浏览器打开 `demo_output/books.html`，翻到第 2 页即可看到上图。试着修改 JSON 中的 `title` 或 `chart.items`，再运行渲染命令。默认文件名带制作日期，示例用 `--no-date-stamp` 固定路径。

**对外分享**时，`--no-notes` 会从幻灯片 HTML 移除讲稿。源 JSON、快照和对照报告仍可能保留讲稿及本机路径。请单独检查正文与素材，只分享核对过的文件。

## 在浏览器里演示

| 操作 | 快捷键 |
| --- | --- |
| 翻页 | ← / → |
| 在放映和连续阅读间切换并保留当前页 | V |
| 打开目录，输入关键词或页码 | O 或 G |
| 进入或退出手绘批注 | P |
| 撤销上一笔 | Ctrl / ⌘ + Z |

批注随页保留，刷新后消失。希望手机默认连续阅读时，在 JSON 根对象添加 `"start_view": "mobile"`。旧版 HTML 需重新生成才能使用新控件。

## 选择模板和导出格式

提供 8 种模板、5 套主题和 20 类图表。先选一个接近目标的示例，替换内容后再调整品牌色。

| 用途 | 模板与示例 |
| --- | --- |
| 演讲与汇报 | [slide-deck](examples/quickstart.json) · [executive-brief](examples/executive-brief.json) |
| 方案与诊断 | [client-proposal](examples/client-proposal.json) · [diagnostic-report](examples/diagnostic-report.json) |
| 规划与对比 | [roadmap-blueprint](examples/roadmap-blueprint.json) · [comparison-matrix](examples/comparison-matrix.json) |
| 指标与自定义页面 | [kpi-dashboard](examples/kpi-dashboard.json) · [freeform](examples/freeform.json) |

```sh
python3 bin/html-showcase doctor
python3 bin/html-showcase export demo_output/books.html -f pdf --no-date-stamp -o demo_output/books.pdf
python3 bin/html-showcase export demo_output/books.html -f png --page 2 --no-date-stamp -o demo_output/books.png
```

导出前自动检查排版。检查失败时可运行 `python3 bin/html-showcase audit demo_output/books.html` 定位问题页。更多示例见[使用指南与版本记录](docs/guide.zh-CN.md)。

## 接入 AI 助手

```sh
python3 bin/html-showcase init-mcp -o demo_output/mcp_config.json
```

把生成文件中 `mcpServers` 下的 `html-showcase` 条目合并到支持本地 stdio 的 MCP 客户端配置，重启客户端。移动项目后请重新生成配置。可试着对助手说：

> 用 list_templates 查看模板，再用 render_html 把 examples/quickstart.json 生成不含讲稿的演示文稿。保留图表，主题选 consulting-navy。

## 参与开发

运行 `python3 -B -m unittest discover -s tests` 执行测试。提交[问题反馈](https://github.com/PaoloXiaMN/html-showcase/issues)时请附最小脱敏 JSON、复现命令和运行环境。

本项目采用 [Apache License 2.0](LICENSE)。
