"""Tests for provider neutrality — existing providers unchanged (FR-007, acceptance scenario 5).

Verifies that a provider not declaring SET_PARENT_ON_ITEM loads items and
round-trips create/update/delete identically to stock HA.
"""

import dataclasses
from unittest.mock import AsyncMock, MagicMock

import pytest

from homeassistant.exceptions import ServiceValidationError

from custom_components.todo import (
    TodoItem,
    _async_add_todo_item,
    _async_remove_todo_items,
    _async_update_todo_item,
)
from custom_components.todo.const import TodoItemStatus, TodoListEntityFeature


def _make_plain_entity(items: list[TodoItem]) -> MagicMock:
    """Entity with standard flags but no SET_PARENT_ON_ITEM."""
    entity = MagicMock()
    entity.supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
    )
    entity.todo_items = items
    entity.async_create_todo_item = AsyncMock()
    entity.async_update_todo_item = AsyncMock()
    entity.async_delete_todo_items = AsyncMock()
    return entity


def _make_call(data: dict) -> MagicMock:
    call = MagicMock()
    call.data = data
    return call


async def test_create_item_without_parent_uid_succeeds(hass):
    """Plain provider: add_item with no parent_uid works identically to stock HA."""
    entity = _make_plain_entity([])
    await _async_add_todo_item(entity, _make_call({"item": "Buy milk"}))
    entity.async_create_todo_item.assert_called_once()
    created = entity.async_create_todo_item.call_args.kwargs["item"]
    assert created.summary == "Buy milk"
    assert created.status == TodoItemStatus.NEEDS_ACTION
    assert created.parent_uid is None


async def test_update_item_without_parent_uid_succeeds(hass):
    """Plain provider: update_item with no parent_uid works identically to stock HA."""
    entity = _make_plain_entity([TodoItem(uid="i-1", summary="Task")])
    await _async_update_todo_item(entity, _make_call({"item": "i-1", "rename": "Task v2"}))
    entity.async_update_todo_item.assert_called_once()
    updated = entity.async_update_todo_item.call_args.kwargs["item"]
    assert updated.summary == "Task v2"


async def test_delete_item_succeeds(hass):
    """Plain provider: remove_item works identically to stock HA."""
    entity = _make_plain_entity([TodoItem(uid="i-1", summary="Task")])
    await _async_remove_todo_items(entity, _make_call({"item": ["i-1"]}))
    entity.async_delete_todo_items.assert_called_once_with(uids=["i-1"])


async def test_plain_provider_rejects_parent_uid(hass):
    """Plain provider: supplying parent_uid raises ServiceValidationError (standard HA error)."""
    entity = _make_plain_entity([])
    with pytest.raises(ServiceValidationError):
        await _async_add_todo_item(entity, _make_call({"item": "Child", "parent_uid": "p"}))
    entity.async_create_todo_item.assert_not_called()


async def test_existing_items_serialise_without_parent_uid(hass):
    """Existing items from a plain provider have no parent_uid in their dict form."""
    item = TodoItem(uid="i-1", summary="Old task", status=TodoItemStatus.NEEDS_ACTION)
    as_dict = dataclasses.asdict(item)
    # parent_uid is present in the dataclass but must be None — not a surprise field
    assert as_dict.get("parent_uid") is None


async def test_supported_features_without_parent_flag(hass):
    """Plain provider's feature integer must NOT include SET_PARENT_ON_ITEM."""
    entity = _make_plain_entity([])
    assert not (entity.supported_features & TodoListEntityFeature.SET_PARENT_ON_ITEM)
