from __future__ import annotations

from scripts.build_sfx import BOOTSTRAP_TEMPLATE


def test_bootstrap_template_runs_convertparty_main():
    assert 'runpy.run_module("convertparty.main", run_name="__main__")' in BOOTSTRAP_TEMPLATE


def test_bootstrap_template_configures_linux_tool_environment():
    assert '_emit_sfx("step", "configuring bundled tool environment")' in BOOTSTRAP_TEMPLATE
    assert '_emit_sfx("step", "handing off to convertparty runtime")' in BOOTSTRAP_TEMPLATE


def test_bootstrap_cleanup_skips_unmarked_workdirs():
    cleanup_block = BOOTSTRAP_TEMPLATE[
        BOOTSTRAP_TEMPLATE.index("def _cleanup_stale_workdirs") : BOOTSTRAP_TEMPLATE.index("def _stash_post_startup_notes")
    ]

    assert "if not marker.exists():" in cleanup_block
    assert "continue" in cleanup_block
