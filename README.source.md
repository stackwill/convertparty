<!-- rpp:slice id="hero" -->
<style>
.hero .display { font-size: 104px; letter-spacing: -.055em; }
.hero .display .pp { letter-spacing: -.055em; margin-left: 0; }
@media (max-width: 500px) { .hero .display { font-size: 21vw; } }
</style>
<div class="hero">
<h1 class="display">convert<span class="pp">party</span></h1>
<div class="tag"><p>Drop in loose files. Pick <b>one format</b>.<br>Get them back, <i>converted on your machine</i>.</p><span class="label">a Linux-first bulk<br>conversion appliance</span></div>
</div>

<!-- rpp:live -->
<p>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-1f3a5f?style=for-the-badge&logo=python&logoColor=ffd343">
  <img alt="Linux-first" src="https://img.shields.io/badge/platform-linux--first-2c6e49?style=for-the-badge&logo=linux&logoColor=white">
  <img alt="Self-extracting release" src="https://img.shields.io/badge/release-python%20sfx-e9c46a?style=for-the-badge&logoColor=1f2933">
</p>

## Quick start

Build the self-extracting release, then boot it like an appliance:

```bash
bash scripts/build_release.sh
python dist/convertparty-sfx.py --host 127.0.0.1 --port 3923
```

Open the announced URL, drop files in, pick a target format, download the results. To hack on it from source instead, see [Running from source](#running-from-source).

`convertparty` is a Linux-first bulk file conversion appliance with a plain operational web UI and a self-extracting Python release artifact. It takes heavy inspiration from `copyparty`'s startup experience, terminal ergonomics, utility-first HTML, and appliance-like feel, but it is built from scratch around conversion jobs instead of file sharing.
<!-- /rpp:live -->

<!-- rpp:slice id="numbers" -->
<style>
.numbers .num { font-size: 56px; }
.rule { margin-top: 30px; }
.rule .eq { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 18px; font: 900 58px/.9 "Hubot Sans", sans-serif; font-stretch: 125%; letter-spacing: -.05em; }
.rule .eq .a { color: var(--ink); }
.rule .eq .op { color: var(--muted); font-weight: 300; }
.rule .eq .b { color: var(--proof); }
.rule p { margin: 16px 0 0; max-width: 640px; color: var(--text); font: 500 17px/1.45 "Mona Sans", sans-serif; }
@media (max-width: 500px) {
  .numbers .num { font-size: 46px; }
  .rule .eq { gap: 0 12px; font-size: 12vw; }
}
</style>
<div class="numbers">
<span class="label">With the full bundled toolchain staged</span>
<div class="band" style="margin-top:14px">
<div><span class="num">11</span><span class="label">domains</span></div>
<div><span class="num">195</span><span class="label">input extensions</span></div>
<div><span class="num">75</span><span class="label">output extensions</span></div>
<div><span class="num">2,386</span><span class="label">conversion pairs</span></div>
</div>
<div class="rule">
<span class="label">The core rule</span>
<div class="eq" style="margin-top:14px"><span class="a">supported</span><span class="op">=</span><span class="b">bundled</span></div>
<p>If a conversion path is presented as supported, the release artifact contains every runtime dependency needed to run it. No host-installed converters required. 110 adapter route definitions, all carried in one SFX.</p>
</div>
</div>

<!-- rpp:live -->
## Project status

`convertparty` is currently best described as a usable, tested, intentionally narrow local utility rather than a broad self-hosted platform.

- The current browser flow works: upload loose files, choose a shared output, submit a batch, watch progress, download outputs.
- The Linux SFX build path exists and bundles the converter stack needed for supported routes.
- The codebase is compact and active enough to extend, but the product scope is intentionally conservative.
- The project is not trying to outgrow into a general hosted conversion service or chase every format forever.
- Local test status at the time of writing: `117 passed`.
<!-- /rpp:live -->

<!-- rpp:slice id="why" -->
<style>
.why { display: grid; grid-template-columns: 1fr 1fr; border-top: 1px solid var(--line); }
.why > div { padding: 22px 0 6px; }
.why > div + div { padding-left: 28px; border-left: 1px solid var(--line); }
.why > div:first-child { padding-right: 28px; }
.why h3 { margin: 12px 0 14px; font: 800 30px/1 "Hubot Sans", sans-serif; font-stretch: 115%; letter-spacing: -.03em; color: var(--ink); }
.why h3 span { color: var(--proof); }
.why ul { margin: 0; padding: 0; list-style: none; }
.why li { padding: 9px 0; border-top: 1px dashed var(--line); color: var(--text); font: 500 16px/1.35 "Mona Sans", sans-serif; }
.why .no li { color: var(--muted); }
.why .yes li::before { content: "+ "; color: var(--live); font-weight: 700; }
.why .no li::before { content: "– "; }
.why-foot { margin-top: 18px; color: var(--muted); }
@media (max-width: 500px) {
  .why { grid-template-columns: 1fr; }
  .why > div + div { padding-left: 0; border-left: 0; border-top: 1px solid var(--line); }
  .why > div:first-child { padding-right: 0; }
}
</style>
<span class="label">Why this exists</span>
<div class="why" style="margin-top:14px">
<div class="no"><span class="label">Most conversion tools are</span>
<h3>one-trick or off-box</h3>
<ul><li>single-purpose wrappers around one converter</li><li>developer CLIs that assume you manage the toolchain</li><li>web services that move files off the machine</li></ul></div>
<div class="yes"><span class="label">convertparty is</span>
<h3>an <span>appliance</span></h3>
<ul><li>appliance-style startup, website-only interaction</li><li>batch conversion as the default workflow</li><li>a bundled converter stack</li><li>completed outputs persist until delivered</li><li>minimal operational friction</li></ul></div>
</div>
<p class="note why-foot">copyparty is "bring a browser, get a local file appliance". convertparty points the same instinct at conversion: less "be the biggest converter", more "ship an honest artifact that really contains what it claims to support".</p>

<!-- rpp:live -->
## Highlights

- Self-extracting Python SFX for Linux releases
- Copyparty-inspired UI with server-rendered HTML and minimal JavaScript
- Batch jobs with per-file success and failure states
- Direct download for single-file jobs and zip bundle download for multi-file jobs
- Terminal startup banner with bundled tool visibility and optional QR output
- Runtime that prefers bundled binaries over host-installed ones
- Curated conversion options for selected routes such as bitrate, resolution, quality, and archive compression

## Support at a glance

When the full bundled toolchain is staged, the registry currently exposes support across **11 domains**, **195 input extensions**, **75 output extensions**, **110 adapter route definitions**, and **2,386 direct input to output conversion pairs**.

| Domain | Backing tool | What it covers |
| --- | --- | --- |
| Audio | `ffmpeg` | Common audio transcodes such as `wav -> mp3`, `flac -> opus`, `m4a -> wav` |
| Video | `ffmpeg` | Container and media conversion such as `mp4 -> webm`, `mov -> gif`, `mkv -> mp3` |
| Images | `ImageMagick`, RAW adapter | Raster and image export such as `png -> webp`, `heic -> jpg`, `nef -> tiff` |
| Documents | `pandoc`, `tectonic`, `pdftotext`, `pdftocairo` | Text and document conversion such as `md -> pdf`, `docbook -> epub`, `pdf -> txt`, `pdf -> png` |
| Office docs | `LibreOffice` | Office-oriented routes such as `docx -> pdf`, `xlsx -> csv`, `pptx -> html` |
| Ebooks | `Calibre` | Ebook conversion such as `epub -> azw3`, `mobi -> epub`, `pdf -> fb2` |
| Archives | `7z` | Archive-to-archive repacking such as `zip -> tar.gz`, `rar -> 7z`, `tar.xz -> zip` |
| OCR | `tesseract` | Image-to-text extraction such as `png -> txt`, `tiff -> hocr`, `jpg -> tsv` |
| Structured data | `jq`/`yq`/`xq`/`tomlq` | `json <-> yaml`, `toml -> json`, `xml -> yaml` |
| Tabular data | `DuckDB` | `csv <-> parquet`, `jsonl -> tsv`, `parquet -> json` |

<details>
<summary><b>Representative format families</b></summary>

- Audio inputs include `aac`, `flac`, `m4a`, `mp3`, `ogg`, `opus`, `wav`, `wma`
- Video inputs include `avi`, `gif`, `mkv`, `mov`, `mp4`, `mpeg`, `ts`, `webm`, `wmv`
- Image inputs include `avif`, `bmp`, `gif`, `heic`, `jpeg`, `jpg`, `jp2`, `jxl`, `png`, `svg`, `tiff`, `webp`
- Document inputs include `docx`, `epub`, `html`, `ipynb`, `latex`, `markdown`, `md`, `odt`, `org`, `rst`, `rtf`, `txt`, `typst`
- Office-specific inputs include `doc`, `docx`, `odt`, `xls`, `xlsx`, `ods`, `ppt`, `pptx`, `odp`
- Ebook inputs include `azw3`, `cbz`, `chm`, `djvu`, `epub`, `fb2`, `mobi`, `odt`, `pdf`, `rtf`
- Archive inputs include `7z`, `zip`, `rar`, `tar`, `tar.gz`, `tar.xz`, `tar.bz2`, `tar.zst`, `gz`, `xz`, `bz2`, `zst`
- Structured inputs include `json`, `yaml`, `yml`, `xml`, `toml`
- Tabular inputs include `csv`, `tsv`, `json`, `jsonl`, `parquet`

</details>

The live UI exposes the full route matrix for whatever tool bundle is actually available at runtime.
<!-- /rpp:live -->

<!-- rpp:slice id="flow" -->
<style>
.flow { display: grid; grid-template-columns: repeat(7, 1fr); margin-top: 16px; border-top: 1px solid var(--line); }
.flow > div { position: relative; padding: 16px 12px 4px 0; }
.flow > div + div { padding-left: 12px; border-left: 1px solid var(--line); }
.flow .n { display: block; color: var(--proof); font: 900 40px/.9 "Hubot Sans", sans-serif; font-stretch: 125%; letter-spacing: -.04em; }
.flow .n.done { color: var(--live); }
.flow p { margin: 12px 0 0; color: var(--ink); font: 600 14px/1.3 "Mona Sans", sans-serif; }
h2.flow-title { padding: 0; border: 0; margin: 10px 0 0; font: 800 34px/1.05 "Hubot Sans", sans-serif; font-stretch: 115%; letter-spacing: -.03em; color: var(--ink); }
.flow-title span { color: var(--muted); font-weight: 500; }
@media (max-width: 500px) {
  .flow { grid-template-columns: 1fr; }
  .flow > div { display: flex; align-items: baseline; gap: 16px; padding: 12px 0; }
  .flow > div + div { padding-left: 0; border-left: 0; border-top: 1px solid var(--line); }
  .flow .n { width: 40px; font-size: 30px; }
  .flow p { margin: 0; font-size: 16px; }
  h2.flow-title { font-size: 28px; }
}
</style>
<span class="label">What the UI does</span>
<h2 class="flow-title">A conversion dashboard, <span>not a file browser.</span></h2>
<div class="flow">
<div><span class="n">1</span><p>Drop loose files into the upload tray</p></div>
<div><span class="n">2</span><p>Shared output formats are computed</p></div>
<div><span class="n">3</span><p>Pick one target format</p></div>
<div><span class="n">4</span><p>Optionally set route-specific knobs</p></div>
<div><span class="n">5</span><p>Submit the batch</p></div>
<div><span class="n">6</span><p>Watch progress on the job page</p></div>
<div><span class="n done">7</span><p>Download one-by-one or as a zip bundle</p></div>
</div>

<!-- rpp:live -->
Under the hood, each batch job resolves one direct adapter path per file and runs it on the bundled toolchain. Completed outputs persist on disk until downloaded or manually removed. If the process restarts while work is active, unfinished tasks are marked failed explicitly on restart rather than silently disappearing.

## Copyparty influence

This repository is intentionally close to `copyparty` in spirit:

- the website is server-rendered HTML first
- the terminal boot output is part of the product experience
- QR output is built into startup
- the interface feels like an appliance, not a SaaS landing page
- theming is file-based and lightweight
- one artifact should be enough to get a working local service

The implementation is still its own thing. `convertparty` is not a `copyparty` fork and does not reuse the `copyparty` codebase as its runtime foundation.

## Running from source

Create a local development environment:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e .[dev]
```

Run the test suite:

```bash
python -m pytest
```

Start the local app directly from source:

```bash
scripts/run_dev.sh
```

Useful variations:

```bash
HOST=0.0.0.0 PORT=4010 scripts/run_dev.sh
scripts/run_dev.sh --qr
python -m convertparty.main --host 127.0.0.1 --port 3923 --state-dir ./runtime
```

## Building the appliance

The release build produces a self-extracting Python archive plus the compressed runtime payload:

- `dist/convertparty-sfx.py`
- `dist/payload.tar.gz`

Build them with the project script:

```bash
bash scripts/build_release.sh
```

That build currently does the following:

1. Compiles the Python source as a quick sanity check
2. Stages the native converter toolchain into `build/tools/linux-x86_64`
3. Bundles Python dependencies needed by the appliance into `build/pylib`
4. Produces the SFX and payload artifacts in `dist/`

If you want the manual build path:

```bash
bash scripts/stage_tools.sh
python scripts/build_sfx.py
```

## Releasing

Releases are built locally and uploaded manually. There is intentionally no GitHub Actions release pipeline attached to tags.

Build release artifacts and checksums:

```bash
bash scripts/prepare_release.sh
```

That produces:

- `dist/convertparty-sfx.py`
- `dist/payload.tar.gz`
- `dist/SHA256SUMS.txt`

Then either:

1. Open GitHub's "Draft a new release" page and upload those files manually.
2. Or use the GitHub CLI:

```bash
gh release create v0.1.0 \
  dist/convertparty-sfx.py \
  dist/payload.tar.gz \
  dist/SHA256SUMS.txt \
  --draft \
  --title v0.1.0
```

## Release artifact behavior

Running the built SFX on Linux should feel like an appliance boot:

- the bootstrap picks a writable extraction workspace
- stale extracted bundles from dead processes are cleaned up
- the payload is unpacked
- bundled tools are placed ahead of the host `PATH`
- the main runtime prints a compact tool-status banner
- local and LAN URLs are announced
- an ASCII QR code can be shown in the terminal

After extraction, the app runs `convertparty.main` with the staged bundle injected via `--bundle-dir`.

Default runtime state is kept under:

- Linux source/dev runs: `~/.local/state/convertparty` unless `--state-dir` is supplied
- Linux SFX runs: same app-level state model, with the staged bundle extracted separately by the bootstrap

## Bundled runtime expectations

The appliance currently stages or wraps the following tools for release builds:

- `ffmpeg`
- `magick`
- `pandoc`
- `tectonic`
- `7z`
- `soffice`
- `ebook-convert`
- `pdftotext`
- `duckdb`
- `jq`
- `yq`
- `xq`
- `tomlq`
- `dcraw` or `dcraw_emu`

Some of these need packaging-specific wrappers so the bundle stays relocatable:

- `soffice` is wrapped so LibreOffice can run from the staged bundle
- `ebook-convert` is wrapped with the right Calibre Python/resource paths
- `yq`, `xq`, and `tomlq` are exposed through bundled Python modules in `build/pylib`
- ImageMagick and Tectonic cache/config paths are redirected into the extracted bundle

This is the appliance contract in practice: supported routes should come from bundled capability, not lucky host state.

<details>
<summary><b>Project layout</b></summary>

```text
convertparty/
├── convertparty/
│   ├── main.py               # CLI startup, banner, and QR output
│   ├── app.py                # Runtime wiring
│   ├── web.py                # Routes, forms, downloads, HTML rendering
│   ├── jobs.py               # Job models, queue, restart reconciliation
│   ├── storage.py            # Upload and output persistence
│   ├── convert.py            # Route resolution and adapter execution
│   ├── registry.py           # Format matrix and adapter registry
│   ├── conversion_options.py # Curated per-route option schemas
│   └── adapters/             # Tool-specific conversion backends
├── scripts/
│   ├── stage_tools.sh        # Stage native toolchain into the release bundle
│   ├── build_sfx.py          # Build the self-extracting Python release
│   ├── build_release.sh      # End-to-end release build
│   ├── prepare_release.sh    # Build artifacts, write checksums, print release steps
│   └── run_dev.sh            # Local dev launcher
└── tests/                    # Behavioral coverage for web flow, registry, and SFX
```

</details>

## Current status

`convertparty` is usable today, but it is intentionally scoped:

- the core product loop is present and works
- the release artifact model exists
- the bundled toolchain staging logic is real
- the route matrix is broad enough to be useful
- the UI is intentionally operational rather than polished like a consumer app

The next bar is not "add more extensions forever." It is keeping the shipped artifact honest: every claimed route should keep honoring the appliance contract from the built SFX itself.

## Development notes

- Python requirement: `3.12+`
- Runtime web stack: `Werkzeug` + `Jinja2`
- Tests: `pytest`
- Default listen address: `0.0.0.0:3923`
- Local dev launcher defaults to `127.0.0.1:3923`

If you are working on conversion support, the most important standard in this repository is simple: **do not claim a route is supported unless the release artifact actually carries everything needed to perform it**.
<!-- /rpp:live -->

<!-- rpp:slice id="end" -->
<style>
.end .end__logo { font-size: 72px; letter-spacing: -.05em; }
.end .end__logo span { letter-spacing: -.05em; }
@media (max-width: 500px) { .end .end__logo { font-size: 12vw; } }
</style>
<div class="end">
<p class="end__logo">convert<span>party</span></p>
<div class="end__meta">
<span class="label">one artifact</span>
<span class="label">Linux + Python only</span>
</div>
</div>
