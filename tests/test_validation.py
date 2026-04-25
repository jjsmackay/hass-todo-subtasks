"""Tests for parent_uid service field validation (US1).

Covers: parent_uid optional on add/update; feature-flag gating (flag absent
raises ServiceValidationError; flag present succeeds with the value forwarded).
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from homeassistant.exceptions import ServiceValidationError

from custom_components.todo import (
    TodoItem,
    _async_add_todo_item,
    _async_update_todo_item,
)
from custom_components.todo.const import TodoListEntityFeature


def _make_entity(*, supports_parent: bool) -> MagicMock:
    features = TodoListEntityFeature.CREATE_TODO_ITEM | TodoListEntityFeature.UPDATE_TODO_ITEM
    if supports_parent:
        features |= TodoListEntityFeature.SET_PARENT_ON_ITEM
    entity = MagicMock()
    entity.supported_features = features
    entity.todo_items = []
    entity.async_create_todo_item = AsyncMock()
    entity.async_update_todo_item = AsyncMock()
    return entity


def _make_call(data: dict) -> MagicMock:
    call = MagicMock()
    call.data = data
    return call


async def test_add_item_parent_uid_is_optional(hass):
    """parent_uid absent from call data → item created without a parent."""
    entity = _make_entity(supports_parent=True)
    await _async_add_todo_item(entity, _make_call({"item": "Task"}))
    created = entity.async_create_todo_item.call_args.kwargs["item"]
    assert created.parent_uid is None


async def test_add_item_parent_uid_forwarded_when_flag_set(hass):
    """parent_uid value is forwarded to the provider when flag is declared."""
    entity = _make_entity(supports_parent=True)
    entity.todo_items = [TodoItem(uid="p-1", summary="Parent")]
    await _async_add_todo_item(entity, _make_call({"item": "Child", "parent_uid": "p-1"}))
    created = entity.async_create_todo_item.call_args.kwargs["item"]
    assert created.parent_uid == "p-1"


async def test_add_item_parent_uid_rejected_without_flag(hass):
    """parent_uid causes ServiceValidationError when SET_PARENT_ON_ITEM is absent."""
    entity = _make_entity(supports_parent=False)
    with pytest.raises(ServiceValidationError):
        await _async_add_todo_item(entity, _make_call({"item": "Child", "parent_uid": "p-1"}))
    entity.async_create_todo_item.assert_not_called()


async def test_update_item_parent_uid_is_optional(hass):
    """parent_uid absent from update call → existing value is preserved."""
    entity = _make_entity(supports_parent=True)
    entity.todo_items = [TodoItem(uid="c-1", summary="Child", parent_uid="p-1")]
    await _async_update_todo_item(entity, _make_call({"item": "c-1", "rename": "Child 2"}))
    updated = entity.async_update_todo_item.call_args.kwargs["item"]
    assert updated.parent_uid == "p-1"


async def test_update_item_parent_uid_forwarded_when_flag_set(hass):
    """parent_uid is forwarded on update when flag is declared."""
    entity = _make_entity(supports_parent=True)
    parent = TodoItem(uid="p-1", summary="Parent")
    child = TodoItem(uid="c-1", summary="Child")
    entity.todo_items = [parent, child]
    await _async_update_todo_item(entity, _make_call({"item": "c-1", "parent_uid": "p-1"}))
    updated = entity.async_update_todo_item.call_args.kwargs["item"]
    assert updated.parent_uid == "p-1"


async def test_update_item_parent_uid_rejected_without_flag(hass):
    """parent_uid causes ServiceValidationError on update when flag is absent."""
    entity = _make_entity(supports_parent=False)
    entity.todo_items = [TodoItem(uid="i-1", summary="Task")]
    with pytest.raises(ServiceValidationError):
        await _async_update_todo_item(entity, _make_call({"item": "i-1", "parent_uid": "p-1"}))
    entity.async_update_todo_item.assert_not_called()


async def test_update_item_parent_uid_cleared_when_none(hass):
    """Explicit None in update call clears the parent reference."""
    entity = _make_entity(supports_parent=True)
    entity.todo_items = [TodoItem(uid="c-1", summary="Child", parent_uid="p-1")]
    await _async_update_todo_item(entity, _make_call({"item": "c-1", "parent_uid": None}))
    updated = entity.async_update_todo_item.call_args.kwargs["item"]
    assert updated.parent_uid is None
