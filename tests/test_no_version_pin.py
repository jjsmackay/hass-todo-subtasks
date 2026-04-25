"""Tests for FR-011: manifest must not declare a homeassistant minimum version."""

import json
import os

import pytest


@pytest.fixture
def manifest() -> dict:
    """Parsed contents of custom_components/todo/manifest.json."""
    path = os.path.join(
        os.path.dirname(__file__), "..", "custom_components", "todo", "manifest.json"
    )
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def test_manifest_has_no_homeassistant_key(manifest):
    """manifest.json must not contain a 'homeassistant' key per FR-011."""
    assert "homeassistant" not in manifest, (
        "manifest.json must not declare a minimum homeassistant version (FR-011)"
    )


def test_manifest_domain_is_todo(manifest):
    """Sanity: manifest domain is 'todo'."""
    assert manifest["domain"] == "todo"


def test_manifest_has_version(manifest):
    """Sanity: manifest has a version field."""
    assert "version" in manifest
