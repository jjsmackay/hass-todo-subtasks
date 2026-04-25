"""Tests for parent_uid existence validation (US2, FR-004).

Covers: add_item / update_item with a non-existent parent_uid raises
HomeAssistantError; the error is user-readable and names the bad uid.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from homeassistant.exceptions import HomeAssistantError

from custom_components.todo import (
    TodoItem,
    _async_add_todo_item,
    _async_update_todo_item,
)
from custom_components.todo.const import TodoListEntityFeature


def _make_entity(items: list[TodoItem]) -> MagicMock:
    entity = MagicMock()
    entity.supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.SET_PARENT_ON_ITEM
    )
    entity.todo_items = items
    entity.async_create_todo_item = AsyncMock()
    entity.async_update_todo_item = AsyncMock()
    return entity


def _make_call(data: dict) -> MagicMock:
    call = MagicMock()
    call.data = data
    return call


async def test_add_item_nonexistent_parent_raises(hass):
    """add_item with a parent_uid not in the list raises HomeAssistantError."""
    entity = _make_entity([TodoItem(uid="real-item", summary="Real")])
    with pytest.raises(HomeAssistantError) as exc_info:
        await _async_add_todo_item(
            entity, _make_call({"item": "Child", "parent_uid": "ghost-uid"})
        )
    entity.async_create_todo_item.assert_not_called()
    assert exc_info.value.translation_key == "parent_not_found"


async def test_add_item_existing_parent_succeeds(hass):
    """add_item with a valid parent_uid succeeds and creates the item."""
    entity = _make_entity([TodoItem(uid="parent-1", summary="Parent")])
    await _async_add_todo_item(
        entity, _make_call({"item": "Child", "parent_uid": "parent-1"})
    )
    entity.async_create_todo_item.assert_called_once()
    created = entity.async_create_todo_item.call_args.kwargs["item"]
    assert created.parent_uid == "parent-1"


async def test_update_item_nonexistent_parent_raises(hass):
    """update_item with a parent_uid not in the list raises HomeAssistantError."""
    entity = _make_entity([TodoItem(uid="item-1", summary="Task")])
    with pytest.raises(HomeAssistantError) as exc_info:
        await _async_update_todo_item(
            entity, _make_call({"item": "item-1", "parent_uid": "ghost-uid"})
        )
    entity.async_update_todo_item.assert_not_called()
    assert exc_info.value.translation_key == "parent_not_found"


async def test_update_item_existing_parent_succeeds(hass):
    """update_item with a valid parent_uid succeeds."""
    entity = _make_entity(
        [TodoItem(uid="parent-1", summary="Parent"), TodoItem(uid="child-1", summary="Child")]
    )
    await _async_update_todo_item(
        entity, _make_call({"item": "child-1", "parent_uid": "parent-1"})
    )
    entity.async_update_todo_item.assert_called_once()
    updated = entity.async_update_todo_item.call_args.kwargs["item"]
    assert updated.parent_uid == "parent-1"


async def test_update_item_clear_parent_does_not_check_existence(hass):
    """Clearing parent_uid (setting to None) does not trigger existence check."""
    entity = _make_entity([TodoItem(uid="child-1", summary="Child", parent_uid="gone")])
    # parent "gone" no longer in the list — clearing should still succeed
    await _async_update_todo_item(
        entity, _make_call({"item": "child-1", "parent_uid": None})
    )
    entity.async_update_todo_item.assert_called_once()
    updated = entity.async_update_todo_item.call_args.kwargs["item"]
    assert updated.parent_uid is None
