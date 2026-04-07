# Convertparty V1 Design

Date: 2026-04-07
Project: `convertparty`
Status: Draft approved in conversation, awaiting final user review

## Summary

`convertparty` v1 is a self-contained Linux-first conversion appliance distributed as a Python `sfx`, inspired by the startup feel and operational simplicity of `copyparty` but built from scratch around bulk file conversion.

The product is accessed only through a website. Users upload one or more loose files, choose a single output format, submit the batch, watch per-file progress, and download completed results. The system is designed to feel like an appliance: easy startup, visible local URL, optional terminal QR code, minimal frontend complexity, and bundled conversion tools so runtime behavior does not depend on host-installed binaries.

The codebase stays compact, but not monolithic in the wrong way. The app is one process with a small number of large, well-bounded modules. It is not a microservice architecture and it is not a single giant file full of format-specific conditionals.

Long term, the portability target is similar in spirit to `copyparty`: the app should aim to run anywhere Python can realistically be installed and supported, with bundled tool payloads filling the gap where conversion functionality would otherwise depend on the host system. V1 does not fully deliver that ambition yet, but it is intended as the first step toward it.

## Product Goals

1. Build a website-only conversion appliance with a `copyparty`-like operational feel.
2. Support broad practical conversion coverage in v1 across media and documents.
3. Keep runtime self-contained by bundling required toolchains inside the `sfx`.
4. Keep the source tree small and modular enough to debug and extend cleanly.
5. Make batch conversion a first-class workflow from the start.
6. Preserve a long-term path toward “runs almost anywhere Python runs,” even though v1 only officially ships one bundled runtime target.

## Non-Goals For V1

1. No reuse of the `copyparty` codebase as the implementation foundation.
2. No microservices or separate worker daemon architecture.
3. No local-folder ingest, remote import, or protocol surface beyond the website.
4. No presets or profile system in v1.
5. No archive expansion and reconsolidation in v1.
6. No multi-user or tenant model in v1.
7. No cross-platform bundled runtime promise in v1 beyond one official Linux-first target.

## Product Shape

The main page is a conversion dashboard. It is not a storage browser and not a file manager.

Primary flow:

1. Open `convertparty`
2. Drag in one or more loose files, or use a file picker
3. Choose one output format
4. Submit the batch
5. Watch progress on a job page
6. Download completed outputs individually or as a zip bundle for multi-file jobs

The website is the only user-facing surface. Runtime disk usage exists only to support uploads, temporary workspaces, and persisted completed outputs waiting to be downloaded.

## UX Direction

The UI intentionally stays close to the `copyparty` feel:

1. Server-rendered HTML first
2. Minimal JavaScript with progressive enhancement
3. Plain operational layout instead of a SPA
4. Simple themeable CSS
5. Startup output that prints local URLs and can show a QR code in the terminal
6. A terminal experience that feels like a real self-contained appliance rather than a bare Python script

Concrete visual and structural references from the local `copyparty` tree:

1. [splash.html](/home/will/code/convertparty/copyparty/copyparty/web/splash.html) for the appliance-style landing page structure
2. [splash.css](/home/will/code/convertparty/copyparty/copyparty/web/splash.css) for the dashboard typography, spacing, buttons, tables, and light/dark presentation
3. [ui.css](/home/will/code/convertparty/copyparty/copyparty/web/ui.css) for shared theme variables, fonts, notifications, and utility styling
4. [browser.css](/home/will/code/convertparty/copyparty/copyparty/web/browser.css) as a secondary reference for broader page theming conventions
5. [bsod.css](/home/will/code/convertparty/copyparty/contrib/themes/bsod.css) as proof that theme overrides can remain file-based and lightweight

The homepage contains:

1. Upload dropzone and file picker
2. Output format selector
3. Active jobs
4. Recent completed jobs
5. Clear per-file success, unsupported, and failed states

The visuals are intentionally similar in spirit to `copyparty`: appliance-like, direct, and utility-first rather than app-marketing-heavy.

For v1, `convertparty` should deliberately clone this theming approach:

1. A small shared CSS layer for fonts, variables, and reusable UI primitives
2. A page-specific appliance/dashboard stylesheet for the main conversion view
3. File-based themes or theme overrides rather than a heavy design-token build pipeline
4. HTML structure that stays close to the operational layout style of `copyparty`, adapted for conversion jobs instead of file sharing

The terminal startup experience should also intentionally emulate the feel of `copyparty`'s `sfx`, without copying its output verbatim. The important qualities are:

1. Self-extractor diagnostics before the app boots
2. A visible summary of archive path, Python path, Python version, and extraction directory
3. A compact runtime banner once the Python app starts
4. Interface discovery with one `available @ http://.../` line per useful endpoint
5. A dependency or tool summary that makes bundled runtime status obvious
6. Appliance-style timestamped log lines after startup
7. Optional QR output that appears as part of startup, not as an afterthought

The exact wording can evolve, but the final `sfx` should feel much closer to the sample `copyparty` terminal experience than to a minimal `print("serving on ...")` script.

## Supported Conversion Scope For V1

V1 targets a broad practical set:

1. Images
2. Audio
3. Video
4. Documents
5. Ebooks
6. Archives as direct file-format conversions only where supported by a bundled tool, without archive content expansion

V1 starts with bundled adapters for:

1. `ffmpeg`
2. `ImageMagick`
3. `pandoc`
4. `LibreOffice`
5. `7z`

These tools are not exposed directly to the user. They are wrapped behind internal adapters with curated defaults.

## Conversion Model

The user-facing model is domain and format based. The implementation model is tool-adapter based.

Example:

1. Domain: `audio`
2. Input: `mp3`
3. Output: `flac`
4. Selected adapter: `ffmpeg`

Another example:

1. Domain: `document`
2. Input: `docx`
3. Output: `pdf`
4. Selected adapter: `LibreOffice`

V1 does not attempt a fully generic multi-hop conversion graph. Each file is routed through one direct adapter path chosen from a registry. This keeps behavior explicit and supportable while leaving room for a richer route planner later.

## Runtime Model

The system is a modular monolith:

1. One Python process
2. One startup path
3. One runtime hub
4. A few clear long-lived subsystems
5. Conversion work executed through subprocess adapters

This mirrors the high-level appliance shape of `copyparty` without copying its internal implementation.

## Module Boundaries

The source tree stays compact and organized around responsibilities, not around one file per format pair.

Planned modules:

1. `main.py`
   Startup, `sfx` boot, runtime dir selection, CLI flags, terminal startup output, QR behavior
2. `app.py`
   Central runtime hub, startup/shutdown, subsystem wiring, lifecycle orchestration
3. `web.py`
   Routes, form handling, job pages, downloads, HTML rendering
4. `jobs.py`
   Batch and task models, queue management, worker scheduling, restart reconciliation
5. `storage.py`
   Scratch workspace management, persisted completed outputs, cleanup after successful delivery
6. `convert.py`
   Task orchestration: inspect input, resolve route, execute adapter, finalize result
7. `registry.py`
   Domain-facing support matrix and adapter route selection
8. `adapters/common.py`
   Shared subprocess helpers, timeouts, temp file conventions, error mapping
9. `adapters/ffmpeg.py`
10. `adapters/imagemagick.py`
11. `adapters/pandoc.py`
12. `adapters/libreoffice.py`
13. `adapters/archive.py`
14. `ui/`
   Templates and static assets for the appliance UI, intentionally modeled after the structure and theming split seen in `copyparty`

This keeps the file count low while preserving real boundaries.

## Batch and Job Semantics

Every submission is a batch job containing one or more independent file tasks.

Behavior:

1. Multiple file upload is supported from day one.
2. Each file in the batch is converted independently.
3. A failed file does not fail the whole batch.
4. Unsupported conversions fail explicitly.
5. Fast conversions may feel immediate, but the internal execution model is still queue-based.

The queue is ephemeral for active work. Completed outputs are persistent until delivery is complete.

## Persistence and Restart Semantics

V1 persistence rules:

1. Active jobs do not survive restart.
2. If the process restarts during conversion, active tasks become failed or cancelled with a clear user-visible error.
3. Completed outputs persist on disk across restart.
4. Completed outputs remain visible after restart until fully downloaded by the client.

The restart model assumes that mid-job restart is exceptional, not a normal control flow.

## Result Delivery Behavior

Default result handling:

1. Single-file batch: expose the converted file directly for download
2. Multi-file batch: expose per-file downloads and a zip bundle
3. Outputs are not auto-deleted on a timer by default
4. Outputs may be deleted after a verified full client download

Future configuration may allow retain-all behavior, but that is not required for v1.

## Advanced Options Policy

V1 does not include presets and does not expose a broad advanced conversion UI.

Users choose:

1. Input files
2. One output format

Future versions may add a small advanced drawer with narrow, safe knobs such as:

1. Image resize
2. Metadata retention or stripping
3. Audio bitrate or quality target
4. Video resolution target
5. Document-specific flags such as OCR or archival PDF modes

These are intentionally deferred to keep v1 clean.

## Packaging Strategy

`convertparty` v1 ships as a Python `sfx` with bundled toolchains inside the extracted payload.

Packaging requirements:

1. The app must prefer bundled binaries over host-installed binaries.
2. The app does not require users to install `ffmpeg`, `LibreOffice`, `pandoc`, `ImageMagick`, or `7z` globally.
3. The extraction and boot model follows the same overall philosophy as `copyparty`’s `sfx`: download one artifact, run it, get a working appliance.
4. The extraction launcher should emit structured, human-readable `sfx` startup diagnostics before handing off to the main app.
5. The main app should emit a compact runtime banner, interface listing, bundled-tool status summary, and QR output in a style clearly inspired by `copyparty`.

Official support target for v1:

1. Linux first, with one official bundled runtime target

The Python app itself remains portable, and the long-term direction is a `copyparty`-style “runs almost anywhere Python runs” experience. In v1, that ambition is narrowed to “runs anywhere practical that can run Linux and Python,” with one officially supported bundled runtime and toolchain combination leading the way.

## Failure Model

Failure handling must be explicit and per-task:

1. Unsupported route: fail early with a clear message
2. Tool crash: mark the file task failed and preserve other file tasks
3. Timeout: mark the file task failed
4. Invalid or hostile input: contain the failure to the affected task
5. Restart during active work: mark those tasks failed or cancelled on reconciliation

The system prefers deterministic, auditable adapter behavior over magical fallback chains.

## Testing Strategy

V1 testing stays focused and high-value:

1. Route selection tests
2. Adapter command construction tests
3. Workspace lifecycle and cleanup tests
4. Restart reconciliation tests
5. End-to-end golden conversions for a representative set of formats per adapter

The goal is not exhaustive coverage of every format pair in the first release. The goal is confidence in the architecture and the curated supported routes.

## Future Expansion

Likely follow-on areas after v1:

1. Broader cross-platform bundled runtimes
2. More tool adapters
3. A richer route planner with controlled multi-hop conversions
4. A small advanced settings drawer
5. Optional retain-all result policy
6. Optional local-folder automation if the product direction changes
7. Broader portability work toward Python-first support across more environments in the same spirit as `copyparty`

## Final Recommendation

Build `convertparty` v1 as a Linux-first Python `sfx` appliance with a `copyparty`-style startup and web experience, but with a fresh implementation centered on a modular monolith and bundled tool adapters.

Keep the first version intentionally strict:

1. Website only
2. Loose-file batch uploads
3. One chosen output format per batch
4. No presets
5. No archive expansion
6. Completed outputs persist until successful client download
7. Small file surface with strong module boundaries

This gives the project a believable first release while preserving a path toward very broad conversion compatibility over time.
