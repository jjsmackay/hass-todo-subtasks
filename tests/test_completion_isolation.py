"""Tests for completion isolation — platform does not propagate status (FR-006).

Acceptance scenario 2: completing one child changes only that child's status;
parent and sibling are unaffected at the platform layer.
"""

from unittest.mock import AsyncMock, MagicMock

from custom_components.todo import (
    TodoItem,
    _async_update_todo_item,
)
from custom_components.todo.const import TodoItemStatus, TodoListEntityFeature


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


async def test_completing_child_does_not_change_parent_status(hass):
    """Marking a child complete leaves the parent's status unchanged."""
    parent = TodoItem(uid="p", summary="Parent", status=TodoItemStatus.NEEDS_ACTION)
    child_a = TodoItem(uid="ca", summary="Child A", status=TodoItemStatus.NEEDS_ACTION, parent_uid="p")
    child_b = TodoItem(uid="cb", summary="Child B", status=TodoItemStatus.NEEDS_ACTION, parent_uid="p")
    entity = _make_entity([parent, child_a, child_b])

    await _async_update_todo_item(
        entity, _make_call({"item": "ca", "status": TodoItemStatus.COMPLETED})
    )

    # Only child A should have been updated (one async_update_todo_item call)
    entity.async_update_todo_item.assert_called_once()
    updated = entity.async_update_todo_item.call_args.kwargs["item"]
    assert updated.uid == "ca"
    assert updated.status == TodoItemStatus.COMPLETED

    # Platform must not have touched parent or child B — they stay as-is
    # (i.e., the entity's original items list is unmodified by the platform)
    assert parent.status == TodoItemStatus.NEEDS_ACTION
    assert child_b.status == TodoItemStatus.NEEDS_ACTION


async def test_completing_child_does_not_change_sibling_status(hass):
    """Marking a child complete leaves the sibling's status unchanged."""
    parent = TodoItem(uid="p", summary="Parent", status=TodoItemStatus.NEEDS_ACTION)
    child_a = TodoItem(uid="ca", summary="Child A", status=TodoItemStatus.NEEDS_ACTION, parent_uid="p")
    child_b = TodoItem(uid="cb", summary="Child B", status=TodoItemStatus.NEEDS_ACTION, parent_uid="p")
    entity = _make_entity([parent, child_a, child_b])

    await _async_update_todo_item(
        entity, _make_call({"item": "cb", "status": TodoItemStatus.COMPLETED})
    )

    entity.async_update_todo_item.assert_called_once()
    updated = entity.async_update_todo_item.call_args.kwargs["item"]
    assert updated.uid == "cb"
    assert updated.status == TodoItemStatus.COMPLETED
    assert child_a.status == TodoItemStatus.NEEDS_ACTION


async def test_platform_dispatches_single_update_call(hass):
    """Platform issues exactly one async_update_todo_item call per service invocation."""
    parent = TodoItem(uid="p", summary="Parent", status=TodoItemStatus.NEEDS_ACTION)
    child = TodoItem(uid="c", summary="Child", status=TodoItemStatus.NEEDS_ACTION, parent_uid="p")
    entity = _make_entity([parent, child])

    await _async_update_todo_item(
        entity, _make_call({"item": "c", "status": TodoItemStatus.COMPLETED})
    )

    assert entity.async_update_todo_item.call_count == 1
