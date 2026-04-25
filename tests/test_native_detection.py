"""Tests for FR-010 native-support detection and self-deactivation (US3).

Covers:
(a) _detect_native_support returns False against stock HA source (no parent_uid yet)
(b) _detect_native_support returns True when fed patched source files defining both symbols
(c) True from detector → async_setup returns False + async_create_issue called once
(d) False from detector → async_setup proceeds normally
"""

import os
import textwrap
from unittest.mock import MagicMock, patch

import pytest

from custom_components.todo import (
    _detect_native_support,
    _has_parent_uid_field,
    _has_set_parent_on_item_flag,
    async_setup,
)
import custom_components.todo as todo_module


# ---------------------------------------------------------------------------
# (a) Returns False against real HA source (no parent_uid yet)
# ---------------------------------------------------------------------------

def test_detect_native_support_false_on_stock_ha():
    """_detect_native_support returns False on a stock HA install without parent_uid."""
    # Reset cache so the real detection runs
    todo_module._NATIVE_SUPPORT_CACHE = None
    result = _detect_native_support()
    # On the test substrate (stock HA), neither symbol should be present yet
    assert result is False
    # Restore cache to False so subsequent tests don't re-run real detection
    todo_module._NATIVE_SUPPORT_CACHE = None


# ---------------------------------------------------------------------------
# (b) Returns True when fed patched source files
# ---------------------------------------------------------------------------

_PATCHED_INIT = textwrap.dedent("""\
    import dataclasses

    @dataclasses.dataclass
    class TodoItem:
        summary: str | None = None
        uid: str | None = None
        parent_uid: str | None = None
""")

_PATCHED_CONST = textwrap.dedent("""\
    from enum import IntFlag

    class TodoListEntityFeature(IntFlag):
        CREATE_TODO_ITEM = 1
        SET_PARENT_ON_ITEM = 128
""")


def test_detect_returns_true_for_patched_source(tmp_path):
    """_detect_native_support returns True when both symbols appear in patched files."""
    todo_dir = tmp_path / "components" / "todo"
    todo_dir.mkdir(parents=True)
    (todo_dir / "__init__.py").write_text(_PATCHED_INIT, encoding="utf-8")
    (todo_dir / "const.py").write_text(_PATCHED_CONST, encoding="utf-8")

    todo_module._NATIVE_SUPPORT_CACHE = None
    with patch.object(todo_module, "_ha_pkg") as mock_ha:
        mock_ha.__file__ = str(tmp_path / "__init__.py")
        from custom_components.todo import _check_native_support
        result = _check_native_support()
    assert result is True
    todo_module._NATIVE_SUPPORT_CACHE = None


def test_detect_returns_false_when_only_field_present(tmp_path):
    """Both symbols must be present; only parent_uid field → False."""
    todo_dir = tmp_path / "components" / "todo"
    todo_dir.mkdir(parents=True)
    (todo_dir / "__init__.py").write_text(_PATCHED_INIT, encoding="utf-8")
    (todo_dir / "const.py").write_text(
        "from enum import IntFlag\nclass TodoListEntityFeature(IntFlag):\n    CREATE_TODO_ITEM = 1\n",
        encoding="utf-8",
    )

    todo_module._NATIVE_SUPPORT_CACHE = None
    with patch.object(todo_module, "_ha_pkg") as mock_ha:
        mock_ha.__file__ = str(tmp_path / "__init__.py")
        from custom_components.todo import _check_native_support
        result = _check_native_support()
    assert result is False
    todo_module._NATIVE_SUPPORT_CACHE = None


def test_detect_returns_false_when_only_flag_present(tmp_path):
    """Both symbols must be present; only SET_PARENT_ON_ITEM flag → False."""
    todo_dir = tmp_path / "components" / "todo"
    todo_dir.mkdir(parents=True)
    (todo_dir / "__init__.py").write_text(
        "@dataclasses.dataclass\nclass TodoItem:\n    summary: str | None = None\n",
        encoding="utf-8",
    )
    (todo_dir / "const.py").write_text(_PATCHED_CONST, encoding="utf-8")

    todo_module._NATIVE_SUPPORT_CACHE = None
    with patch.object(todo_module, "_ha_pkg") as mock_ha:
        mock_ha.__file__ = str(tmp_path / "__init__.py")
        from custom_components.todo import _check_native_support
        result = _check_native_support()
    assert result is False
    todo_module._NATIVE_SUPPORT_CACHE = None


def test_detect_returns_false_on_unreadable_file(tmp_path):
    """Fail-open: if source files are missing, returns False."""
    todo_module._NATIVE_SUPPORT_CACHE = None
    with patch.object(todo_module, "_ha_pkg") as mock_ha:
        mock_ha.__file__ = str(tmp_path / "__init__.py")
        # No files created → FileNotFoundError → fail-open
        result = _detect_native_support()
    assert result is False
    todo_module._NATIVE_SUPPORT_CACHE = None


# ---------------------------------------------------------------------------
# (c) True → async_setup returns False and creates a Repairs issue
# ---------------------------------------------------------------------------

async def test_async_setup_refuses_when_native_detected(hass):
    """async_setup returns False and creates issue when native support detected."""
    todo_module._NATIVE_SUPPORT_CACHE = None
    with (
        patch.object(todo_module, "_detect_native_support", return_value=True),
        patch("custom_components.todo.ir.async_create_issue") as mock_issue,
    ):
        result = await async_setup(hass, {})

    assert result is False
    mock_issue.assert_called_once()
    call_kwargs = mock_issue.call_args.kwargs
    assert call_kwargs.get("issue_id") == "native_support_detected"
    todo_module._NATIVE_SUPPORT_CACHE = None


# ---------------------------------------------------------------------------
# (d) False → async_setup proceeds normally
# ---------------------------------------------------------------------------

async def test_async_setup_proceeds_when_native_not_detected(hass):
    """async_setup returns True and registers services when detection returns False."""
    todo_module._NATIVE_SUPPORT_CACHE = None
    with (
        patch.object(todo_module, "_detect_native_support", return_value=False),
        patch("custom_components.todo.ir.async_create_issue") as mock_issue,
    ):
        result = await async_setup(hass, {})

    assert result is True
    mock_issue.assert_not_called()
    todo_module._NATIVE_SUPPORT_CACHE = None
