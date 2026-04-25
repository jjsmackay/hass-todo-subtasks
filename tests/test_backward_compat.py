"""Tests for backward compatibility — items without parent_uid are unchanged (FR-007).

Verifies that providers not declaring SET_PARENT_ON_ITEM behave identically
to stock HA: same item fields, parent_uid stays None, features unchanged.
"""

import dataclasses
from unittest.mock import AsyncMock, MagicMock

from custom_components.todo import (
    TodoItem,
    _async_add_todo_item,
    _async_update_todo_item,
)
from custom_components.todo.const import TodoListEntityFeature


def _make_entity_no_parent() -> MagicMock:
    entity = MagicMock()
    entity.supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
        | TodoListEntityFeature.SET_DUE_DATE_ON_ITEM
    )
    entity.todo_items = []
    entity.async_create_todo_item = AsyncMock()
    entity.async_update_todo_item = AsyncMock()
    return entity


def _make_call(data: dict) -> MagicMock:
    call = MagicMock()
    call.data = data
    return call


async def test_add_item_without_parent_uid_roundtrips(hass):
    """Items created without parent_uid have no parent reference."""
    entity = _make_entity_no_parent()
    await _async_add_todo_item(entity, _make_call({"item": "Buy milk"}))
    created = entity.async_create_todo_item.call_args.kwargs["item"]
    assert created.summary == "Buy milk"
    assert created.parent_uid is None


async def test_add_item_no_parent_uid_in_serialised_output(hass):
    """parent_uid is None (not absent) in the dataclass dict when not set."""
    entity = _make_entity_no_parent()
    await _async_add_todo_item(entity, _make_call({"item": "Task"}))
    created = entity.async_create_todo_item.call_args.kwargs["item"]
    as_dict = dataclasses.asdict(created)
    assert as_dict.get("parent_uid") is None


async def test_supported_features_unchanged_for_non_declaring_provider(hass):
    """A provider not declaring SET_PARENT_ON_ITEM keeps its feature set intact."""
    entity = _make_entity_no_parent()
    original = entity.supported_features
    await _async_add_todo_item(entity, _make_call({"item": "Task"}))
    assert entity.supported_features == original
    assert not (entity.supported_features & TodoListEntityFeature.SET_PARENT_ON_ITEM)


async def test_update_item_without_parent_uid_preserves_existing(hass):
    """Update that omits parent_uid preserves whatever value the item already had."""
    entity = _make_entity_no_parent()
    existing = TodoItem(uid="c-1", summary="Child", parent_uid="p-1")
    entity.todo_items = [existing]
    await _async_update_todo_item(entity, _make_call({"item": "c-1", "rename": "Child v2"}))
    updated = entity.async_update_todo_item.call_args.kwargs["item"]
    assert updated.parent_uid == "p-1"
    assert updated.summary == "Child v2"


async def test_items_with_no_parent_uid_identical_to_stock_ha(hass):
    """All standard TodoItem fields survive the add_item round-trip unchanged."""
    entity = _make_entity_no_parent()
    await _async_add_todo_item(entity, _make_call({"item": "Groceries"}))
    created = entity.async_create_todo_item.call_args.kwargs["item"]
    assert isinstance(created, TodoItem)
    # Fields defined in stock HA are all present and correct
    assert created.summary == "Groceries"
    assert created.uid is None  # provider sets uid later
    assert created.due is None
    assert created.description is None
    assert created.parent_uid is None
