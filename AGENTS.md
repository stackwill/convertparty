# AGENTS.md

This project is an appliance.

Absolute requirement:

- The self-extracting Python SFX must run on any supported Linux machine with no runtime dependencies beyond Linux and Python.
- Full capability must be available from the SFX itself.
- If a format or conversion path is presented as supported, every required tool and runtime dependency for that path must be packaged into the release artifact.

Implications:

- Do not rely on host-installed converters, helper binaries, Python packages, or auxiliary data for supported features.
- A feature is not complete until it works from the built SFX on a machine that does not have the toolchain installed globally.
- Prefer relocatable wrappers and bundled Python modules over assumptions about system paths.
