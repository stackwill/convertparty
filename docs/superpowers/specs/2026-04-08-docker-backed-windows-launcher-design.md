# Convertparty Docker-Backed Windows Launcher Design

**Date:** 2026-04-08

**Status:** Implemented provisionary model

## Goal

Preserve the current Linux self-extracting appliance exactly as it works today, while adding a Windows execution path that uses Docker Desktop to run the same Linux appliance inside a container. The result should let Linux users keep the direct SFX workflow, and let Windows users get equivalent server behavior without a native Windows converter port.

## Product Positioning

`convertparty` is a Linux-first conversion appliance. The project should stop pretending that native Windows execution of the full toolchain is close. Instead:

- Linux users run the SFX directly, unchanged
- Windows users run the same SFX as a launcher
- the Windows launcher requires Docker Desktop and starts a Linux container that serves the same web UI and conversion stack

This is provisionary Windows support. The Windows file is not a fully self-contained native runtime; it is a launcher for a published Linux image.

This keeps the "copy one file and run it" shape for Linux, and creates a realistic cross-platform story for Windows without violating the appliance requirement that all supported conversions must work from the shipped artifact.

## Scope

This spec covers:

- Linux behavior staying identical
- Windows-specific SFX launcher behavior
- Docker image expectations
- state and config persistence
- GHCR publishing and CI requirements
- operator-facing behavior and messaging

This spec does not cover:

- native Windows converter support
- macOS behavior
- auth, reverse proxying, or server hardening changes
- first-boot config gating or LAN-only middleware

Those can be designed separately.

## Requirements

### Linux

On Linux, running `convertparty-sfx.py` must behave exactly as it does now:

- unpack the bundled payload
- stage bundled Linux-native toolchains
- run the local appliance directly
- preserve current CLI flags, startup logs, cleanup behavior, and state handling

No Docker dependency is introduced on Linux.

### Windows

On Windows, running `convertparty-sfx.py` must not attempt to execute bundled Linux binaries directly. Instead it must:

1. detect that the host platform is Windows
2. check for Docker Desktop availability by validating both:
   - Docker CLI presence
   - daemon reachability
3. if Docker Desktop is unavailable or not started:
   - print a short, explicit operator message
   - explain that Windows mode requires Docker Desktop
   - exit with a non-zero status
4. if Docker Desktop is available:
   - ensure the correct Linux container image is present
   - pull a pinned ref from `ghcr.io` by default
   - run it with persistent host mounts
   - publish the configured port
   - print startup information in the same style as the Linux appliance

The Windows experience should be "launcher starts the appliance" rather than "launcher exposes Docker internals."

## Default Image Strategy

The default Windows runtime path should be:

- pull a prebuilt image from `ghcr.io`
- default to a pinned version tag that matches the launcher build, for example `ghcr.io/<owner>/<repo>:v0.1.0`
- derive `<owner>/<repo>` from build metadata so the launcher default matches the repository that published the image
- allow explicit override via `CONVERTPARTY_IMAGE` for preview tags or digest-pinned refs

This is preferred over local image build because:

- the current appliance payload is large
- local image builds would be slow and fragile for average users
- CI can publish a tested image, which is a stronger distribution story

Local image build can exist later as a dev-only or offline fallback, but it is not part of the default or required user workflow for this spec.

## Architecture

### Linux Path

The current SFX bootstrap remains the Linux code path.

- same bootstrap extraction
- same bundled Python libraries
- same bundled converter binaries
- same runtime environment setup
- same state directory behavior

This path should remain the source of truth for the appliance runtime.

### Windows Path

The SFX becomes a dual-mode launcher:

- if `sys.platform` is Linux, follow the existing direct-run path
- if `sys.platform` is Windows, switch to Docker-launch mode

The Windows Docker-launch mode should:

1. resolve host config and state directories
2. determine effective port and server name inputs
3. verify Docker
4. pull `ghcr.io/<owner>/<repo>:<tag-or-digest>` if needed
5. run or replace a named container
6. mount config/state paths into the container
7. print URLs and handoff guidance

The SFX should not reimplement the app server on Windows. It should only orchestrate the container.

### Docker Image

The Docker image is a Linux packaging of the same appliance. It should include:

- the Python app
- all bundled native converters required for advertised routes
- the same runtime wrappers and environment assumptions now used by the Linux SFX
- the staged `build/pylib` support tree required by wrapper-backed tools such as `yq`, `xq`, and `tomlq`

The image should start the same `convertparty.main` entrypoint, with configuration supplied by mounted files and environment variables.

### Persistent Data

Windows Docker mode must preserve host-side data across container recreation.

At minimum:

- config mount
- state mount

The state mount must preserve:

- uploaded inputs needed by pending jobs
- result manifests
- downloadable outputs not yet collected
- job metadata

The container must treat mounted state as authoritative so that re-running the launcher does not destroy incomplete jobs or pending downloads.

## Host Path Design

Linux direct-run continues using the current XDG/state behavior.

Windows launcher mode should use predictable host directories such as:

- config under `%APPDATA%\\convertparty`
- state under `%LOCALAPPDATA%\\convertparty` or `%APPDATA%\\convertparty\\state`

The exact location can be finalized during implementation, but it must be:

- user-writable without admin rights
- stable across runs
- not tied to the temporary extraction directory

## Container Runtime Contract

The Windows launcher should manage a single named container, for example:

- `convertparty`

Recommended behavior:

- replace stale/stopped prior container for the same launcher-managed instance
- reuse mounted host state
- map host port to container port `3923`
- print the effective server URL after startup

The launcher should not require the user to type `docker run` manually.

## Logging and Operator UX

The operator-facing behavior should stay simple.

### Linux

No behavioral change from the current experience.

### Windows without Docker

The launcher should print something equivalent to:

`Convertparty on Windows requires Docker Desktop. Install or start Docker Desktop, then rerun this file.`

It should then exit with failure.

### Windows with Docker

The launcher should print:

- that it detected Windows mode
- that it is using Docker Desktop
- which image/tag it is using
- where config/state are stored on the host
- which port is exposed
- the local URL to open

The messaging should stay short, direct, and appliance-like.

## Release and Distribution Model

The project should have two practical user paths:

- Linux users download and run `convertparty-sfx.py`
- Windows users download and run the same file, but it acts as a Docker launcher

The Docker image is not a separate product. It is part of the delivery mechanism for non-Linux hosts.
Windows support is only complete once CI is publishing the referenced image. Before that, the launcher path should be treated as provisionary.

## CI and GHCR Publishing

### Goal

GitHub Actions should build, test, and publish the Linux appliance image automatically to GitHub Container Registry.

### CI Responsibilities

The repository should gain workflows that:

1. build the Docker image
2. smoke-test the built image
3. publish to `ghcr.io`
4. optionally build and attach the Linux SFX artifact for releases

### Expected Registry Path

Default path:

- `ghcr.io/<owner>/<repo>`

Suggested tags:

- version tags such as `v0.1.0` for launcher defaults
- commit-derived preview tags such as `sha-<commit>`
- optionally `main` for the current branch tip
- optionally `latest` for tagged releases only

The workflow and launcher should share one repository value. CI should set `CONVERTPARTY_IMAGE_REPOSITORY=ghcr.io/${{ github.repository }}` before building artifacts, and publish to that same path.

### GitHub Requirements

For CI publishing to work after pushing this repo to GitHub, the following must be true:

- the GitHub repo exists
- GitHub Actions is enabled
- workflow permissions allow package publishing
- the workflow/job has `packages: write`
- GHCR usage is permitted for the owner or org

No custom secret should be necessary if the workflow uses `GITHUB_TOKEN` correctly and the repository settings permit package publishing.

### Straight-After-Push Expectation

Yes, CI can start immediately after the first push if:

- the remote repository is created
- workflows are committed in the repo
- Actions are enabled
- package write permissions are configured correctly

In that case, a push to the configured branch or tag can automatically build and publish the image.

## Repository Changes Expected

This design will require adding at least:

- Dockerfile for the full appliance image
- container entrypoint logic if needed
- Windows-specific launcher branch in the SFX bootstrap
- GitHub Actions workflow files
- README and operator docs updates

It should all live in this same git repo.

The only thing that cannot be fully completed before the repo exists remotely is the final remote setup and first live push to GitHub.

## Security and Trust Model

This design does not make the service safer by itself. It only changes how Windows users can run it.

The security posture remains:

- Linux appliance runtime is still the real server
- Docker on Windows is a packaging and execution convenience layer
- public internet exposure remains a separate product/security concern

The Windows launcher should not imply that containerization makes the app safe for hostile network exposure.

## Trade-Offs

### Benefits

- preserves current Linux workflow
- avoids native Windows packaging of all converters
- gives Windows users a realistic path to use the app
- reuses the same Linux appliance and support matrix
- CI-published image improves reproducibility and delivery

### Costs

- Docker Desktop becomes a hard Windows dependency
- Windows is still not truly native
- first-run UX on Windows is heavier than Linux
- image size will be large
- state/config mount handling must be designed carefully

## Open Design Decisions

These remain operator and release-management choices, not launcher blockers:

- exact Windows config/state directory paths
- whether the launcher should auto-pull every run or only when missing
- container naming and replacement policy
- whether local build fallback should exist at all in v1
- whether the launcher should attempt to open the browser automatically on Windows

## Acceptance Criteria

This design is satisfied when:

1. Running `convertparty-sfx.py` on Linux behaves the same as today.
2. Running `convertparty-sfx.py` on Windows without Docker Desktop prints the requirement message and exits non-zero.
3. Running `convertparty-sfx.py` on Windows with Docker Desktop starts the same Linux appliance image and entrypoint inside a container and exposes the service on the chosen port.
4. Host-mounted config/state survive container restarts and preserve pending jobs and downloadable outputs.
5. GitHub Actions can build and publish the container image to `ghcr.io`.
6. A newly created GitHub repo with Actions enabled can start publishing after the first push, assuming repository permissions are set correctly.

## Recommendation

This is the right direction for cross-platform support.

It does not pretend `convertparty` is natively portable like `copyparty`, but it does create a practical and honest path:

- native Linux appliance where that makes sense
- Docker-backed Windows launcher where native support would be disproportionately expensive

That keeps the project aligned with its appliance nature while materially improving accessibility for non-Linux users.
