# Convertparty Conversion Expansion Plan

**Date:** 2026-04-08

**Goal:** Expand `convertparty` to support a broader set of core and semi-niche formats by:
- widening existing `ffmpeg`, `ImageMagick`, and `pandoc` coverage
- adding dedicated RAW photo handling
- implementing real archive-to-archive conversion
- adding headless `LibreOffice` support for office document conversion
- adding `Calibre` support for broader ebook conversion

**Constraint:** Packaging must include only what is required for conversion. Do not bundle GUI apps, viewers, editors, servers, help trees, desktop integration, or localization unless conversion requires them.

## Summary

This plan is intentionally phased. The architecture should not jump straight to "add more extensions to the registry". Several of the requested features require a pipeline change:

- archive conversion must become extract-and-repack, not "archive this source path"
- RAW support should use a dedicated adapter instead of depending on generic `magick`
- `LibreOffice` and `Calibre` require dedicated staging logic so the SFX does not bloat unnecessarily

The clean implementation order is:

1. expand current route coverage with existing tools
2. add a real archive conversion pipeline
3. add a dedicated RAW adapter
4. add headless `LibreOffice` document conversion
5. add `Calibre` ebook conversion
6. prune packaging aggressively and validate staged runtime correctness

## Size Estimates

These estimates are based on the currently installed packages on this machine.

### Current Baseline

- current staged tools directory: about `558M`
- current payload: about `154M`
- current SFX: about `205M`

### Installed Package Layout

- `LibreOffice`
  - `/usr/lib/libreoffice`: about `447M`
  - major subtrees:
    - `program`: about `230M`
    - `share`: about `151M`
    - `help`: about `63M`

- `Calibre`
  - `/usr/lib/calibre`: about `94M`
  - `/usr/share/calibre`: about `39M`
  - major subtrees:
    - `calibre` Python/runtime package: about `91M`
    - `localization`: about `16M`
    - `content-server`: about `4.2M`
    - `viewer` assets and supporting resources: several additional MiB

- `Poppler`
  - installed size: about `6.4M`
  - actual CLI/libs needed for conversion-adjacent tasks: about `5M` to `6M`

### Packaging-Only Conversion Subset Estimate

These are the working estimates for a clean staged subset:

- `LibreOffice` conversion subset:
  - include `program`, `share`, `presets`
  - exclude `help`, SDK, docs, readmes, desktop integration
  - expected staged size: about `381M`
  - expected compressed payload increase: about `105M`

- `Calibre` conversion subset:
  - include `ebook-convert`, `/usr/lib/calibre`, and a pruned `/usr/share/calibre`
  - exclude localization, viewer/editor/server assets where possible
  - expected staged size: about `105M` to `120M`
  - expected compressed payload increase: about `29M` to `33M`

- `Poppler`:
  - include only if specific conversion paths require it
  - expected staged size: about `5M` to `6M`
  - expected compressed payload increase: about `1.5M` to `2M`

### Combined Estimate

If `LibreOffice`, `Calibre`, and `Poppler` are packaged cleanly for conversion-only use:

- expected added staged size: about `491M` to `507M`
- expected added compressed payload size: about `135M` to `140M`
- expected new payload size: about `289M` to `294M`
- expected new SFX size: about `340M` to `345M`

These numbers are large enough to justify dedicated pruning work, but still small enough to be plausible if the expanded format coverage matters.

## Target Capability Expansion

## Phase 1: Existing Tool Expansion

No new bundled tools are required for this phase.

### Audio/Video via `ffmpeg`

Add more input formats that local `ffmpeg` already advertises and that are low-risk for the current generic adapter:

- audio/container inputs:
  - `3gp`
  - `3g2`
  - `ape`
  - `asf`
  - `dsf`
  - `dts`
  - `eac3`
  - `adts`

- video/container inputs:
  - broader support for formats already demuxable through current `ffmpeg`
  - prioritize container additions over exotic codec-specific exports

Potential new outputs, with more caution:

- `adts`
- `oga`
- `webm`
- `mov`

These should not be exposed until they pass real file-based smoke tests.

### Images via `ImageMagick`

Low-risk new inputs/outputs based on local `magick -list format`:

- inputs:
  - `dds`
  - `hdr`
  - `cur`

- possible outputs:
  - `jxl`
  - `jp2`
  - `heic`
  - `heif`

### Documents via `pandoc`

Add more low-risk text/document formats:

- new inputs:
  - `commonmark`
  - `commonmark_x`
  - `creole`
  - `djot`
  - `dokuwiki`
  - `fb2`
  - `gfm`
  - `ipynb`
  - `jats`
  - `jira`
  - `latex`
  - `man`
  - `mediawiki`
  - `muse`
  - `textile`
  - `typst`
  - `vimwiki`

- new outputs:
  - `asciidoc`
  - `docbook`
  - `fb2`
  - `jira`
  - `man`
  - `mediawiki`
  - `pptx`
  - `typst`

## Phase 2: Real Archive Conversion

This is required before exposing archive routes as true conversions.

### Current Limitation

Current archive conversion in `convertparty/adapters/archive.py` is not a conversion pipeline. It only archives the source path using:

```python
["7z", "a", str(dest), str(source)]
```

That is not equivalent to:

- `zip -> 7z`
- `7z -> tar.gz`
- `rar -> zip`

### Required Design

Implement a two-stage archive pipeline:

1. extract source archive into a temporary workspace
2. repack extracted contents into the requested output archive
3. preserve directory shape intentionally
4. clean up the temporary workspace

### Input Formats

Support these archive inputs with high confidence using `7z`:

- `7z`
- `zip`
- `rar`
- `tar`
- `gz`
- `xz`
- `bz2`
- `zst`
- `tgz`
- `txz`
- `tbz2`

### Output Formats

Safest archive outputs:

- `7z`
- `zip`
- `tar`
- `tar.gz`
- `tar.xz`
- `tar.bz2`
- `tar.zst`

### Important Constraint

Treat `rar` as **input-only** unless a separate `rar` creation tool is intentionally added and licensed appropriately. Do not promise `rar` output with only the current `7z` toolchain.

### Required New Behaviors

- temp extraction workspace management
- archive path normalization
- protection against path traversal during extract
- overwrite policy for collisions
- cleanup on failure
- better error messages for corrupt/passworded archives

## Phase 3: RAW Photo Support

### Design Decision

Do not rely on generic `magick` alone for RAW camera formats.

Add a dedicated RAW adapter using a `libraw` or `dcraw`-class CLI. The adapter should:

1. read RAW input
2. produce an intermediate `tiff` or `png`
3. optionally hand off to `ImageMagick` for final output conversion

### Initial RAW Input Set

Target the common formats first:

- `cr2`
- `cr3`
- `nef`
- `nrw`
- `arw`
- `sr2`
- `dng`
- `orf`
- `rw2`
- `raf`
- `pef`
- `x3f`

### Initial RAW Output Set

Keep outputs narrow at first:

- `tiff`
- `png`
- `jpg`
- optionally `webp`

### Why This Approach

- smaller than bundling a full desktop RAW pipeline
- more predictable than relying on `magick` delegates
- easier to reason about in tests
- easier to prune when packaging

## Phase 4: `LibreOffice` Conversion Support

### Purpose

Add stronger office-document conversion, especially:

- Office imports that `pandoc` does not handle well
- Office-to-PDF conversion
- legacy or binary office formats if validated

### Scope

Start narrow:

- input candidates:
  - `doc`
  - `docx`
  - `odt`
  - `rtf`
  - `xls`
  - `xlsx`
  - `ods`
  - `ppt`
  - `pptx`
  - `odp`

- initial outputs:
  - `pdf`
  - possibly `docx`, `odt`, `rtf`, `txt`, `html` if clean and reliable

### Packaging Rules

Only stage:

- `/usr/bin/soffice`
- `/usr/lib/libreoffice/program`
- `/usr/lib/libreoffice/share`
- `/usr/lib/libreoffice/presets`
- linked shared libraries required by `soffice` and `oosplash`

Do not stage:

- `/usr/lib/libreoffice/help`
- SDK
- manpages
- desktop files
- icon themes unrelated to conversion
- readmes and docs

### Implementation Notes

- prefer `soffice --headless --convert-to`
- use dedicated adapter instead of shoving these routes into `pandoc`
- define route priority rules so office-like extensions resolve consistently
- validate that generated filenames are predictable

## Phase 5: `Calibre` Ebook Support

### Purpose

Add broader ebook conversion, especially:

- `epub`
- `mobi`
- `azw3`
- `fb2`
- `htmlz`
- other ebook-centric formats that `pandoc` does not cover cleanly

### Initial Route Strategy

Use `Calibre` primarily for ebook-specific formats and keep `pandoc` for general text/document workflows.

Suggested inputs:

- `epub`
- `mobi`
- `azw3`
- `fb2`
- `html`
- `txt`
- `rtf`
- `docx`
- `odt`

Suggested outputs:

- `epub`
- `mobi`
- `azw3`
- `fb2`
- `txt`
- `html`
- `rtf`

### Packaging Rules

Stage only what `ebook-convert` needs:

- `/usr/bin/ebook-convert`
- `/usr/lib/calibre`
- minimal required files from `/usr/share/calibre`

Keep:

- `ebook-convert-complete.calibre_msgpack`
- images and conversion resources required at runtime
- dictionaries and hyphenation if conversion actually requires them
- small template/resource files required by `ebook-convert`

Exclude unless proven required:

- localization
- content-server
- viewer assets
- editor assets
- shell completions
- desktop entries
- metainfo
- manpages

### Poppler

Only stage `poppler` if an implemented conversion route truly needs:

- `pdftotext`
- `pdfinfo`
- `pdftohtml`
- core `libpoppler` libraries

Do not bundle it preemptively just because it is installed.

## Routing And Adapter Model Changes

## Registry Work

Refactor `convertparty/registry.py` so route declarations are easier to extend by adapter and capability family.

Suggested improvements:

- separate input and output lists by adapter
- keep archive and RAW routes isolated from generic image/document routes
- add explicit route priority where multiple adapters can handle the same extension

## Adapter Model

Current single-step conversion works for:

- `ffmpeg`
- `ImageMagick`
- `pandoc`

It is not enough for:

- archives
- RAW pipelines
- some office workflows

The converter orchestration layer should support either:

- one-step adapters
- or small multi-step pipelines

Suggested abstraction:

- route resolves to an adapter plan
- adapter plan can be:
  - direct command
  - staged command chain

That keeps archive and RAW support clean without polluting the simpler adapters.

## Packaging Changes

## `scripts/stage_tools.sh`

Refactor the packaging script into capability-based staging functions:

- `stage_ffmpeg`
- `stage_magick`
- `stage_pandoc`
- `stage_7z`
- `stage_raw`
- `stage_libreoffice`
- `stage_calibre`
- `stage_poppler`

Each function should:

- copy only the required entrypoints
- gather direct shared library dependencies
- copy runtime trees only where necessary
- skip docs, help, localization, GUI extras, desktop files, and manpages by default

## Packaging Manifest

Add a manifest or declarative copy list so staged subsets are reviewable.

Suggested file:

- `scripts/tool_manifest.py` or `scripts/tool_manifest.sh`

This should define:

- required binaries
- required runtime directories
- allowed shared directories
- explicit exclusions

## Validation For Staged Runtime

Do not assume host-installed packages imply the staged copy will work.

For every staged tool family, add a post-stage smoke test:

- `ffmpeg`: one audio conversion
- `magick`: one image conversion
- `pandoc`: one markdown-to-pdf and markdown-to-epub conversion
- `archive`: one extract-and-repack archive conversion
- `RAW`: one RAW-to-jpg conversion
- `LibreOffice`: one `docx -> pdf`
- `Calibre`: one `epub -> txt` and one `mobi -> epub` if supported
- `Poppler`: one `pdf -> text` only if packaged

## Tests

## Unit Tests

Add tests for:

- route resolution precedence
- archive temp workspace handling
- RAW intermediate output naming
- `LibreOffice` command generation
- `Calibre` command generation
- packaging exclusion logic

## Integration Tests

Use small fixtures where licensing allows:

- a tiny `docx`
- a tiny `xlsx`
- a tiny `pptx`
- a tiny `epub`
- a tiny `mobi` or `azw3` sample if legally and technically practical
- a tiny RAW sample if storage cost is acceptable
- small archives for `zip`, `7z`, `tar.gz`

## Release Gate

Before shipping any new routes:

1. staged tool bundle must build successfully
2. conversion smoke tests must pass against the staged bundle, not just host tools
3. payload and SFX size deltas must be recorded
4. unsupported or low-confidence routes must stay hidden from the UI

## Recommended Execution Order

- [ ] Expand low-risk routes for current bundled tools
- [ ] Refactor converter orchestration to support multi-step adapter plans
- [ ] Replace archive adapter with extract-and-repack implementation
- [ ] Add input-only `rar` archive support
- [ ] Add dedicated RAW adapter with intermediate image generation
- [ ] Add `LibreOffice` staging and `docx/odt -> pdf` routes first
- [ ] Add broader office input coverage only after headless staging is stable
- [ ] Add `Calibre` staging and `epub -> txt/html` routes first
- [ ] Expand ebook routes after conversion-only pruning is validated
- [ ] Add `Poppler` only if implemented routes require it
- [ ] Record actual payload/SFX size changes after each packaging milestone

## Acceptance Criteria

This plan is complete when:

- the repo can stage conversion-only subsets of `LibreOffice` and `Calibre`
- payload growth is measured, not guessed
- archive conversion is real archive-to-archive conversion
- RAW formats are handled by a dedicated adapter
- newly exposed routes have passing staged-runtime smoke tests
- UI route listings reflect only tested and supported conversions
