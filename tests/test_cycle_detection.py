"""Tests for cycle detection in update_item (US2, FR-004).

Covers: self-parent; two- and three-step cycles; safety-bound hit;
deep-but-non-cyclic chain is permitted.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from homeassistant.exceptions import HomeAssistantError

from custom_components.todo import (
    TodoItem,
    _async_update_todo_item,
    _would_introduce_cycle,
)
from custom_components.todo.const import TodoListEntityFeature


def _make_entity(items: list[TodoItem]) -> MagicMock:
    entity = MagicMock()
    entity.supported_features = (
        TodoListEntityFeature.UPDATE_TODO_ITEM | TodoListEntityFeature.SET_PARENT_ON_ITEM
    )
    entity.todo_items = items
    entity.async_update_todo_item = AsyncMock()
    return entity


def _make_call(data: dict) -> MagicMock:
    call = MagicMock()
    call.data = data
    return call


# ---------------------------------------------------------------------------
# Self-parent
# ---------------------------------------------------------------------------

async def test_self_parent_raises_cycle_detected(hass):
    """An item cannot be its own parent."""
    entity = _make_entity([TodoItem(uid="a", summary="A")])
    with pytest.raises(HomeAssistantError) as exc_info:
        await _async_update_todo_item(entity, _make_call({"item": "a", "parent_uid": "a"}))
    assert exc_info.value.translation_key == "cycle_detected"
    entity.async_update_todo_item.assert_not_called()


# ---------------------------------------------------------------------------
# Two-step cycle: A → B, then try B → A
# ---------------------------------------------------------------------------

async def test_two_step_cycle_raises(hass):
    """A → B then B → A would create a cycle; update_item must reject."""
    a = TodoItem(uid="a", summary="A")
    b = TodoItem(uid="b", summary="B", parent_uid="a")  # B is child of A
    entity = _make_entity([a, b])
    with pytest.raises(HomeAssistantError) as exc_info:
        # Trying to make A a child of B → cycle
        await _async_update_todo_item(entity, _make_call({"item": "a", "parent_uid": "b"}))
    assert exc_info.value.translation_key == "cycle_detected"


# ---------------------------------------------------------------------------
# Three-step cycle: chain reads A → B → C (A's parent is B, B's parent is C,
# C is root). Setting C's parent to A would close: A → B → C → A.
# ---------------------------------------------------------------------------

async def test_three_step_cycle_raises(hass):
    """Setting C's parent to A in the chain A → B → C creates a cycle."""
    a = TodoItem(uid="a", summary="A", parent_uid="b")
    b = TodoItem(uid="b", summary="B", parent_uid="c")
    c = TodoItem(uid="c", summary="C")
    entity = _make_entity([a, b, c])
    with pytest.raises(HomeAssistantError) as exc_info:
        await _async_update_todo_item(entity, _make_call({"item": "c", "parent_uid": "a"}))
    assert exc_info.value.translation_key == "cycle_detected"


# ---------------------------------------------------------------------------
# Safety bound
# ---------------------------------------------------------------------------

async def test_safety_bound_rejects_malformed_cycle(hass):
    """Malformed in-memory data forming a pre-existing cycle hits the safety bound."""
    # Manually construct a cycle in existing data (provider violated invariant)
    a = TodoItem(uid="a", summary="A", parent_uid="b")
    b = TodoItem(uid="b", summary="B", parent_uid="a")
    c = TodoItem(uid="c", summary="C")
    items = [a, b, c]
    # Trying to set c's parent to a (which is in a pre-existing a↔b cycle)
    # _would_introduce_cycle will exhaust the bound
    result = _would_introduce_cycle(items, "c", "a")
    assert result is True  # safety bound triggered → treated as cycle


# ---------------------------------------------------------------------------
# Deep-but-non-cyclic chain is permitted
# ---------------------------------------------------------------------------

async def test_deep_non_cyclic_chain_is_accepted(hass):
    """A chain of depth 10 with no cycle is accepted by the platform."""
    # Build a chain: item_0 ← item_1 ← … ← item_9
    items = [TodoItem(uid="item_0", summary="Root")]
    for i in range(1, 10):
        items.append(TodoItem(uid=f"item_{i}", summary=f"Level {i}", parent_uid=f"item_{i-1}"))
    entity = _make_entity(items)
    # Add item_10 as child of item_9 — deep but not cyclic
    new_item = TodoItem(uid="item_10", summary="Level 10")
    entity.todo_items = [*items, new_item]
    await _async_update_todo_item(
        entity, _make_call({"item": "item_10", "parent_uid": "item_9"})
    )
    entity.async_update_todo_item.assert_called_once()
    updated = entity.async_update_todo_item.call_args.kwargs["item"]
    assert updated.parent_uid == "item_9"


# ---------------------------------------------------------------------------
# Unit tests for _would_introduce_cycle directly
# ---------------------------------------------------------------------------

def test_cycle_helper_no_cycle():
    """Helper returns False when no cycle exists."""
    items = [
        TodoItem(uid="root", summary="Root"),
        TodoItem(uid="child", summary="Child", parent_uid="root"),
    ]
    assert _would_introduce_cycle(items, "new", "child") is False


def test_cycle_helper_detects_simple_cycle():
    """Helper returns True when candidate would create a cycle."""
    items = [
        TodoItem(uid="target", summary="Target"),
        TodoItem(uid="mid", summary="Mid", parent_uid="target"),
    ]
    # Setting target's parent to mid would close: target → mid → target
    assert _would_introduce_cycle(items, "target", "mid") is True


def test_cycle_helper_rejects_self_parent_directly():
    """Helper returns True when candidate_parent_uid equals target_uid."""
    items = [TodoItem(uid="x", summary="X")]
    assert _would_introduce_cycle(items, "x", "x") is True
