# Service Contract: `todo.update_item`

This document describes the integration's extension to the existing `todo.update_item` service. The only addition is an optional `parent_uid` field; existing semantics for `rename`, `status`, `due_date`, `due_datetime`, and `description` are unchanged.

## Schema (post-extension)

```yaml
update_item:
  target:
    entity:
      domain: todo
  fields:
    item:
      required: true
      example: "abc123"
      selector:
        text:
    rename:
      example: "Take vitamins (updated)"
      selector:
        text:
    status:
      example: "completed"
      selector:
        select:
          options:
            - needs_action
            - completed
    due_date:
      example: "2026-12-25"
      selector:
        date:
    due_datetime:
      example: "2026-12-25 12:00:00"
      selector:
        datetime:
    description:
      example: "Updated description"
      selector:
        text:
          multiline: true
    parent_uid:
      example: "abc123"
      selector:
        text:
```

## Behaviour

- `parent_uid` is optional. The interpretation matches HA's existing convention for optional update fields:
  - **Field absent from the call**: the existing `parent_uid` value is preserved.
  - **Field present with explicit `None`**: the existing parent reference is cleared (item becomes top-level).
  - **Field present with a string value**: the existing parent reference is replaced with the new uid.
- If a non-`None` `parent_uid` is supplied:
  - The target entity MUST declare `SET_PARENT_ON_ITEM` in its supported features.
  - The referenced uid MUST exist in the same list (FR-004).
  - The referenced uid MUST NOT be the item being updated.
  - The referenced uid MUST NOT be any descendant of the item being updated (cycle check, FR-004).
- On success, the updated item carries the new `parent_uid` value.

## Cycle-detection algorithm

For an `update_item` call setting `target.parent_uid := P`:

1. If `P` equals the target's own `uid`, reject (immediate self-cycle).
2. Walk the parent chain starting from `P`:
   - Look up the item with `uid == P` in the same list. If it doesn't exist, reject ("parent not found").
   - If that item's own `parent_uid` is `None`, accept (no cycle).
   - If that item's `parent_uid` equals the target's `uid`, reject (cycle).
   - Otherwise repeat with that item's `parent_uid` as the new `P`.
3. Cap the walk at the list size as a safety bound; if exceeded, reject and log (defensive — should be unreachable).

## Examples

**Set parent on an existing item:**

```yaml
service: todo.update_item
target:
  entity_id: todo.morning_routine
data:
  item: "vitamin-d-uid"
  parent_uid: "vitamins-uid"
```

**Clear parent (promote to top-level):**

```yaml
service: todo.update_item
target:
  entity_id: todo.morning_routine
data:
  item: "vitamin-d-uid"
  parent_uid: null
```

**Failure: cycle:**

```yaml
# Setup: A is child of B, B is child of C (A → B → C).
# Attempt to make C a child of A would create A → B → C → A.
service: todo.update_item
target:
  entity_id: todo.morning_routine
data:
  item: "C-uid"
  parent_uid: "A-uid"
# → HomeAssistantError: cycle detected
```

**Failure: self-parent:**

```yaml
service: todo.update_item
target:
  entity_id: todo.morning_routine
data:
  item: "abc123"
  parent_uid: "abc123"
# → HomeAssistantError: cycle detected (self-parent)
```
