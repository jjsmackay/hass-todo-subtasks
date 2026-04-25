# Service Contract: `todo.add_item`

This document describes the integration's extension to the existing `todo.add_item` service. Existing behaviour is unchanged; the only addition is an optional `parent_uid` field gated by `TodoListEntityFeature.SET_PARENT_ON_ITEM`.

## Schema (post-extension)

```yaml
add_item:
  target:
    entity:
      domain: todo
  fields:
    item:
      required: true
      example: "Buy groceries"
      selector:
        text:
    due_date:
      example: "2026-12-25"
      selector:
        date:
    due_datetime:
      example: "2026-12-25 12:00:00"
      selector:
        datetime:
    description:
      example: "Don't forget the eggs"
      selector:
        text:
          multiline: true
    parent_uid:
      example: "abc123"
      selector:
        text:
```

## Behaviour

- `parent_uid` is optional. Absent (or explicitly `None`) means the new item is top-level.
- If `parent_uid` is supplied non-`None`:
  - The target entity MUST declare `SET_PARENT_ON_ITEM` in its supported features. If not, the service call fails with HA's standard "feature not supported" error before reaching the provider's create handler.
  - The referenced item MUST exist in the same list at the time of the call (FR-004). If not, the service call fails with a "parent not found" error.
  - Cycle check is **not applicable** for create — a brand-new item has no descendants and cannot be its own ancestor.
- On success, the created item carries the supplied `parent_uid` and is visible in subsequent reads.

## Examples

**Create top-level item (existing behaviour):**

```yaml
service: todo.add_item
target:
  entity_id: todo.morning_routine
data:
  item: "Take vitamins"
```

**Create child of existing item:**

```yaml
service: todo.add_item
target:
  entity_id: todo.morning_routine
data:
  item: "Take vitamin D"
  parent_uid: "abc123"  # uid of "Take vitamins" parent in the same list
```

**Failure: provider does not support `SET_PARENT_ON_ITEM`:**

```yaml
service: todo.add_item
target:
  entity_id: todo.shopping_list  # Bring integration, no sub-task support
data:
  item: "Eggs"
  parent_uid: "abc123"
# → HomeAssistantError: feature not supported
```

**Failure: parent does not exist:**

```yaml
service: todo.add_item
target:
  entity_id: todo.morning_routine
data:
  item: "Take vitamin D"
  parent_uid: "ghost-uid-that-isnt-there"
# → HomeAssistantError: parent not found
```
