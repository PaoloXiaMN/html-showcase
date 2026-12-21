# HTML Showcase

[简体中文](README.md) · **English** · [v1.3.0 release notes](docs/v1.3.0.md) · [Apache 2.0](LICENSE)

Turn JSON into offline HTML presentations, proposals, and reports with Python or an AI assistant. Draw on a slide during a talk, then switch the same file to continuous reading. Export a PDF for print or a single slide as a PNG.

![A fictional book swap. Mysteries account for 38 of 100 books, with display ideas for Sunday on the right.](assets/preview.jpg)

*Slide 2 of the [book swap example](examples/quickstart.json). All data is fictional.*

## Make your first deck

Use Python 3 (tested on 3.9.6). Rendering and validating HTML require only the standard library. Install Chrome or Edge locally for layout checks and PDF or PNG export.

Extract a [release archive](https://github.com/PaoloXiaMN/html-showcase/releases) and open a terminal in the project directory, or clone the latest code with Git.

```sh
git clone https://github.com/PaoloXiaMN/html-showcase.git
cd html-showcase
```

```sh
python3 bin/html-showcase render -t slide-deck -d examples/quickstart.json --theme consulting-navy --no-notes --no-date-stamp -o demo_output/books.html
python3 bin/html-showcase validate demo_output/books.html
```

Open `demo_output/books.html` in a browser and advance to slide 2 to see the chart above. Edit the title or the values in `chart.items` and render again. Output filenames normally start with the creation date. The example uses `--no-date-stamp` to keep the path predictable.

**Sharing a deck** — Use `--no-notes` to omit speaker notes from slide HTML. Editable JSON, snapshots, and comparison reports can still include notes or local paths. Review visible content and assets before sharing the final file.

## Present and read

| Action | Key |
| --- | --- |
| Change slides | ← / → |
| Switch between slides and scrolling at the current page | V |
| Search by text or page number | O or G |
| Start or stop drawing | P |
| Undo the last stroke | Ctrl / ⌘ + Z |

Ink stays on each slide until you reload. Set `"start_view": "mobile"` at the JSON root to start in reading mode on narrow screens. Render older decks again to get the new controls.

## Choose a template and export

Start with one of eight templates, then choose from five themes and 20 chart types.

| Use case | Templates and sample inputs |
| --- | --- |
| Presentations and briefings | [slide-deck](examples/quickstart.json) · [executive-brief](examples/executive-brief.json) |
| Proposals and assessments | [client-proposal](examples/client-proposal.json) · [diagnostic-report](examples/diagnostic-report.json) |
| Plans and comparisons | [roadmap-blueprint](examples/roadmap-blueprint.json) · [comparison-matrix](examples/comparison-matrix.json) |
| Dashboards and custom pages | [kpi-dashboard](examples/kpi-dashboard.json) · [freeform](examples/freeform.json) |

```sh
python3 bin/html-showcase doctor
python3 bin/html-showcase export demo_output/books.html -f pdf --no-date-stamp -o demo_output/books.pdf
python3 bin/html-showcase export demo_output/books.html -f png --page 2 --no-date-stamp -o demo_output/books.png
```

Export checks the layout first. Run `python3 bin/html-showcase audit demo_output/books.html` to locate problems. See the [detailed guide in Chinese](docs/guide.zh-CN.md) for planning, editing, and brand customization.

## Connect an AI assistant

```sh
python3 bin/html-showcase init-mcp -o demo_output/mcp_config.json
```

Copy the generated `html-showcase` entry under `mcpServers` into an MCP client that supports local stdio servers. Restart the client. Regenerate the config if you move the project. Try this prompt.

> Use list_templates to inspect the templates. Then use render_html to turn examples/quickstart.json into a slide deck with the consulting-navy theme. Keep the chart and omit speaker notes.

## Contribute

Run `python3 -B -m unittest discover -s tests` to test changes. When [reporting an issue](https://github.com/PaoloXiaMN/html-showcase/issues), include a minimal sanitized JSON sample, the command, and your environment.

Licensed under the [Apache License 2.0](LICENSE).
