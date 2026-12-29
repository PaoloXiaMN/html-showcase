# HTML Showcase

[简体中文](README.md) · **English** · [v1.9.9 release notes](docs/v1.9.9.md) · [Apache 2.0](LICENSE)

Turn JSON into offline HTML presentations, proposals, and reports with Python or an AI assistant. Draw on a slide during a talk, then switch the same file to continuous reading. Export a PDF for print or a single slide as a PNG.

![A fictional book swap. Mysteries account for 38 of 100 books, with display ideas for Sunday on the right.](assets/preview.jpg)

*Slide 2 of the [book swap example](examples/quickstart.json). All data is fictional.*

## v1.9.9 Photo layouts and offline editing

Explore eight layouts in [Night Library](examples/night-library.json). Press E to replace images, adjust framing and edit credits. Plan images from local assets and flag missing originals separately from concept art. [Guide](docs/v1.9.9.md)

## v1.9.6 Direct editing, snapping and local draft recovery

[Guide](docs/v1.9.6.md)

## v1.9.5 Evidence consistency, measured layout and client privacy checks

[Guide](docs/v1.9.5.md)

## v1.9.4 Ledger editing and delivery consistency

[Release guide](docs/v1.9.4.md) · Offline edits update text, speaker notes, ROI and standard bars. Client sync preserves bindings and stops on conflicts. Partial updates retain evidence and flag changes for review. Locks cover computed values. Regenerate older HTML to use the new editor.

## v1.9.3 Evidence ledger, chart/hotspot studio & fast CDP capture

[Release guide](docs/v1.9.3.md) · Define traceable metrics, safe AST formulas, and source quotes once in `facts`, bind text via `{{key}}` and chart/ROI numbers via `"@key"` across the deck (`--no-notes` strips internal quotes), edit chart datasets and click-to-place `(x%, y%)` product screenshot pins directly in the browser, capture multi-slide PNGs ~5–10x faster via single-session Chrome CDP, and use a compact 12-tool MCP surface (`deck_studio`, `manage_project`) with full backward compatibility.

## v1.9.2 Offline editing & layout tuning

[Release guide](docs/v1.9.2.md) · Newly generated decks and documents include an offline editing and layout panel by default. Open the HTML in a browser and click **编辑与排版** or press `E` to edit text (including SVG chart labels and manual line breaks), clone/reorder/delete repeatable blocks (bullets, cards, KPI strips, table rows), edit speaker notes, and tune per-slide zoom, title size, compact spacing, two-column split ratio/order, and card grid columns with live overflow and orphan-character checks. Save an editable HTML copy (`Ctrl / Cmd + S`), export structured JSON directly in the browser, or sync an edited HTML back into a source file or project via `python3 bin/html-showcase sync-html edited.html --project ./my-project` (MCP: `sync_edited_html`). Pass `data.editable=false` to omit the editor.

## v1.9.1 Iterative review

[Review guide](docs/v1.9.1.md) · Aim for 90 points with up to three revisions. Compare each round and preserve the highest-rated eligible draft. A human or vision-capable host reviews the screenshots.

## v1.9.0 Presentation director

[Review guide](docs/v1.9.0.md) · Check claims, inspect screenshots, plan timing and rehearse ten questions across six stakeholder roles. Preview changes before applying them. Seven-dimensional ratings come from a reviewer or host model, separate from browser checks.

## v1.8.0 Interactive architecture and product demos

Follow the [walkthrough guide](docs/v1.8.0.md) for the [fictional proposal](examples/enterprise-ai.json). Select workflow steps on slide 5, trace the architecture on slide 6 and zoom into hotspots on slide 8. Static exports show every explanation.

## v1.7.0 Business presentations

Try the [12-slide fictional proposal](examples/enterprise-ai.json) and [layout reference](docs/v1.7.0.md). Five new designs cover executive, launch, AI, engineering and analytics presentations. Interviews ask about evidence and constraints. Keep estimates separate from observed results.

## v1.6.0 Local preferences and brand kits

[Guide in Chinese](docs/v1.6.0.md) · [Fictional profile](examples/night-library-profile.json)

Compare preferences across selected projects, read theme colors and fonts from PPTX, inspect HTML styles, or sample a palette from an image or the first page of a PDF. Save named versions locally and export portable kits. Existing projects keep their snapshot. Use `profile learn --projects project-a project-b` for suggestions without saving. The library defaults to `~/.html-showcase/profiles`.

```sh
python3 bin/html-showcase profile save night --source examples/night-library-profile.json
python3 bin/html-showcase profile export night -o demo_output/night-kit
python3 bin/html-showcase render -t slide-deck -d examples/studio.json --profile night -o demo_output/night.html
```

## v1.5.0 Presentation Design Copilot

Start a guided project with the fictional sample. Run the same command again to resume.

```sh
python3 bin/html-showcase guide ./night-project --deck examples/studio.json
```

The terminal interview is in Chinese. Host assistants can interview in your language. Choose consultant, design, quick or autonomous mode. Review the storyboard, compare up to five representative slides across three designs, lock fields and export separate speaker and audience archives. The local checks flag missing evidence but do not verify external facts. [Project guide in Chinese](docs/v1.5.0.md) · [Previous release](docs/v1.4.0.md)

## Visual Design Studio in v1.4.0

[Browse 15 designs and 45 slides](docs/gallery/README.md) · [Download the interactive gallery](https://github.com/PaoloXiaMN/html-showcase/releases/download/v1.4.0/HTML-Showcase-Gallery.html) · [Sample input](examples/studio.json)

Try a few layouts with the same content before rendering the entire deck. From the project root, run these commands.

```sh
python3 bin/html-showcase preview -d examples/studio.json -o preview.html --no-date-stamp
python3 bin/html-showcase render -t slide-deck -d examples/studio.json --design swiss-grid -o talk.html --no-date-stamp
python3 bin/html-showcase review -d examples/studio.json
python3 bin/html-showcase gallery -d examples/studio.json -o gallery.html --no-date-stamp
```

1. Open `preview.html` to compare three directions. Click to enlarge, then copy the selected `--design` flag into the render command. Choose your own set with `--designs swiss-grid warm-human ai-future`.
2. Open `talk.html` and press **T** for a searchable thumbnail grid. Click a slide to jump or press Esc to return. The audience can see the grid, including unrevealed steps.
3. Use `review` to spot runs of three or more similar layouts and pages with high content density. These are structural estimates. Use `audit` to check rendered overflow.
4. Open `gallery.html` to compare all 15 designs. Previews sample up to three pages, favoring a cover, evidence and an argument. Notes are excluded. Keep any sensitive visible content private.

`--design` sets the composition. Override the suggested palette with `--theme`. The JSON field `design` is independent of the narrative `style` field. Existing decks keep their layout by default. Regenerate and merge your MCP config with `init-mcp` to use `preview_designs`, `render_html` and `review_deck`.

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
