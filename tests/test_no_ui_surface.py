"""Tests verifying FR-009: no user-facing setup surface.

Defensive regression net — ensures a future contributor cannot accidentally
add a config_flow without noticing that FR-009 prohibits it.
"""

import json
import os


def test_manifest_config_flow_absent_or_false():
    """manifest.json must not declare config_flow: true per FR-009."""
    manifest_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "custom_components",
        "todo",
        "manifest.json",
    )
    with open(manifest_path, encoding="utf-8") as fh:
        manifest = json.load(fh)
    config_flow = manifest.get("config_flow", False)
    assert not config_flow, (
        "manifest.json must not declare config_flow: true — "
        "this integration has no user-facing setup surface (FR-009)"
    )


def test_config_flow_file_does_not_exist():
    """custom_components/todo/config_flow.py must not exist per FR-009."""
    config_flow_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "custom_components",
        "todo",
        "config_flow.py",
    )
    assert not os.path.exists(config_flow_path), (
        "config_flow.py must not exist — this integration has no config flow (FR-009)"
    )
