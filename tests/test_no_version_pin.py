"""Tests for FR-011: manifest must not declare a homeassistant minimum version."""

import json
import os


def test_manifest_has_no_homeassistant_key():
    """manifest.json must not contain a 'homeassistant' key per FR-011."""
    manifest_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "custom_components",
        "todo",
        "manifest.json",
    )
    with open(manifest_path, encoding="utf-8") as fh:
        manifest = json.load(fh)
    assert "homeassistant" not in manifest, (
        "manifest.json must not declare a minimum homeassistant version (FR-011)"
    )


def test_manifest_domain_is_todo():
    """Sanity: manifest domain is 'todo'."""
    manifest_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "custom_components",
        "todo",
        "manifest.json",
    )
    with open(manifest_path, encoding="utf-8") as fh:
        manifest = json.load(fh)
    assert manifest["domain"] == "todo"


def test_manifest_has_version():
    """Sanity: manifest has a version field."""
    manifest_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "custom_components",
        "todo",
        "manifest.json",
    )
    with open(manifest_path, encoding="utf-8") as fh:
        manifest = json.load(fh)
    assert "version" in manifest
