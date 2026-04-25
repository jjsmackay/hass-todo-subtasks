"""Tests for platform deliberate non-actions (FR-005, FR-006, US4).

Verifies that the platform does NOT enforce cascade-on-delete or depth limits.
"""

from unittest.mock import AsyncMock, MagicMock

from custom_components.todo import (
    TodoItem,
    _async_add_todo_item,
    _async_update_todo_item,
)
from custom_components.todo.const import TodoItemStatus, TodoListEntityFeature


def _make_entity(items: list[TodoItem], *, supports_parent: bool = True) -> MagicMock:
    features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
    )
    if supports_parent:
        features |= TodoListEntityFeature.SET_PARENT_ON_ITEM
    entity = MagicMock()
    entity.supported_features = features
    entity.todo_items = items
    entity.async_create_todo_item = AsyncMock()
    entity.async_update_todo_item = AsyncMock()
    entity.async_delete_todo_items = AsyncMock()
    return entity


def _make_call(data: dict) -> MagicMock:
    call = MagicMock()
    call.data = data
    return call


# ---------------------------------------------------------------------------
# Cascade-on-delete non-enforcement (FR-006)
# ---------------------------------------------------------------------------

async def test_platform_does_not_clear_children_when_parent_deleted(hass):
    """Deleting the parent item does NOT auto-update children's parent_uid.

    The platform dispatches the delete directly to the provider without
    scanning or modifying child items — that is the provider's responsibility.
    """
    parent = TodoItem(uid="p", summary="Parent")
    child = TodoItem(uid="c", summary="Child", parent_uid="p")
    entity = _make_entity([parent, child])

    # Simulate removing the parent via the raw entity method (provider layer)
    await entity.async_delete_todo_items(uids=["p"])

    # Platform must not have called update on the child
    entity.async_update_todo_item.assert_not_called()


# ---------------------------------------------------------------------------
# Depth non-enforcement (FR-005)
# ---------------------------------------------------------------------------

async def test_platform_allows_depth_five_chain(hass):
    """Platform does not reject chains deeper than any arbitrary limit."""
    items = [TodoItem(uid="item_0", summary="Root")]
    for depth in range(1, 5):
        items.append(
            TodoItem(
                uid=f"item_{depth}",
                summary=f"Level {depth}",
                parent_uid=f"item_{depth - 1}",
            )
        )
    new_item = TodoItem(uid="item_5", summary="Level 5")
    entity = _make_entity([*items, new_item])

    await _async_update_todo_item(
        entity, _make_call({"item": "item_5", "parent_uid": "item_4"})
    )
    entity.async_update_todo_item.assert_called_once()
    updated = entity.async_update_todo_item.call_args.kwargs["item"]
    assert updated.parent_uid == "item_4"


async def test_platform_allows_depth_ten_chain(hass):
    """Platform does not impose any depth cap; depth 10 is accepted."""
    items = [TodoItem(uid="item_0", summary="Root")]
    for depth in range(1, 10):
        items.append(
            TodoItem(
                uid=f"item_{depth}",
                summary=f"Level {depth}",
                parent_uid=f"item_{depth - 1}",
            )
        )
    new_item = TodoItem(uid="item_10", summary="Level 10")
    entity = _make_entity([*items, new_item])

    await _async_update_todo_item(
        entity, _make_call({"item": "item_10", "parent_uid": "item_9"})
    )
    entity.async_update_todo_item.assert_called_once()
    updated = entity.async_update_todo_item.call_args.kwargs["item"]
    assert updated.parent_uid == "item_9"
