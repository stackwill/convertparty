from __future__ import annotations

from scripts.build_sfx import BOOTSTRAP_TEMPLATE


def test_bootstrap_template_has_windows_branch():
    assert 'if sys.platform == "win32":' in BOOTSTRAP_TEMPLATE
    assert 'runpy.run_module("convertparty.main", run_name="__main__")' in BOOTSTRAP_TEMPLATE


def test_windows_branch_precedes_linux_tool_configuration():
    windows_branch = BOOTSTRAP_TEMPLATE.index('if sys.platform == "win32":')
    linux_tool_setup = BOOTSTRAP_TEMPLATE.index('_emit_sfx("step", "configuring bundled tool environment")')

    assert windows_branch < linux_tool_setup
