from __future__ import annotations

from pathlib import Path

import pytest

from scripts.build_sfx import BOOTSTRAP_TEMPLATE, detect_default_image_repository, write_build_meta


def test_bootstrap_template_has_windows_branch():
    assert 'if sys.platform == "win32":' in BOOTSTRAP_TEMPLATE
    assert 'runpy.run_module("convertparty.main", run_name="__main__")' in BOOTSTRAP_TEMPLATE


def test_windows_branch_precedes_linux_tool_configuration():
    windows_branch = BOOTSTRAP_TEMPLATE.index('if sys.platform == "win32":')
    linux_tool_setup = BOOTSTRAP_TEMPLATE.index('_emit_sfx("step", "configuring bundled tool environment")')

    assert windows_branch < linux_tool_setup


def test_bootstrap_cleanup_skips_unmarked_workdirs():
    cleanup_block = BOOTSTRAP_TEMPLATE[
        BOOTSTRAP_TEMPLATE.index("def _cleanup_stale_workdirs") : BOOTSTRAP_TEMPLATE.index("def _stash_post_startup_notes")
    ]

    assert "if not marker.exists():" in cleanup_block
    assert "continue" in cleanup_block


def test_detect_default_image_repository_prefers_environment_override(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("CONVERTPARTY_IMAGE_REPOSITORY", "ghcr.io/acme/convertparty")

    assert detect_default_image_repository(tmp_path) == "ghcr.io/acme/convertparty"


def test_write_build_meta_persists_resolved_repository(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("CONVERTPARTY_IMAGE_REPOSITORY", "ghcr.io/acme/convertparty")

    target = write_build_meta(tmp_path)

    assert target == tmp_path / "build" / "generated" / "convertparty" / "_build_meta.py"
    assert target.read_text() == 'DEFAULT_IMAGE_REPOSITORY = "ghcr.io/acme/convertparty"\n'
