# Data Model: Todo Item Sub-tasks

The spec describes the contract behaviorally; this document describes it in implementation-aware terms. Where the spec says "parent reference", the data model uses the concrete name `parent_uid`.

## TodoItem (extended)

Existing fields, unchanged:

| Field | Type | Notes |
|---|---|---|
| `summary` | `str` | Human-readable description of the item. |
| `uid` | `str \| None` | Unique identifier within the list. |
| `status` | `TodoItemStatus \| None` | `NEEDS_ACTION` or `COMPLETED`. |
| `due` | `date \| datetime \| None` | Due date or datetime. |
| `description` | `str \| None` | Extended free-text description. |

New field:

| Field | Type | Default | Notes |
|---|---|---|---|
| `parent_uid` | `str \| None` | `None` | Identifier of another item in the same list that is treated as this item's parent. `None` means top-level. |

### Invariants

- `parent_uid` is `None` or a string.
- If non-`None`, the referenced item MUST exist in the same list at the time of the create/update call (FR-004).
- The reference graph induced by `parent_uid` across the items in a list MUST be a forest — no item may be its own ancestor through any chain (FR-004).
- The platform does NOT enforce a maximum depth (FR-005). Provider integrations enforce their own limits.

### Backward compatibility

Items created before the integration was installed continue to round-trip. Their `parent_uid` is `None` (top-level), which is structurally identical to the pre-existing item shape (FR-007).

## `TodoListEntityFeature` (extended)

Existing flag set, unchanged:

| Flag | Value | Meaning |
|---|---|---|
| `CREATE_TODO_ITEM` | 1 | Provider accepts new items. |
| `DELETE_TODO_ITEM` | 2 | Provider accepts item deletion. |
| `UPDATE_TODO_ITEM` | 4 | Provider accepts item updates. |
| `MOVE_TODO_ITEM` | 8 | Provider accepts item reordering. |
| `SET_DUE_DATE_ON_ITEM` | 16 | Provider accepts `due` (date). |
| `SET_DUE_DATETIME_ON_ITEM` | 32 | Provider accepts `due` (datetime). |
| `SET_DESCRIPTION_ON_ITEM` | 64 | Provider accepts `description`. |

New flag:

| Flag | Value | Meaning |
|---|---|---|
| `SET_PARENT_ON_ITEM` | 128 | Provider accepts and round-trips `parent_uid` on create/update. |

A provider integration declares this flag in its `_attr_supported_features` (or equivalent) if and only if it accepts `parent_uid` on create/update and round-trips the value through its backend. Providers that do not declare the flag have `parent_uid` rejected by the platform's service handlers before reaching provider code (FR-002, FR-003).

## State transitions

`parent_uid` has no item-level state machine of its own. The transitions on this field are:

| From | To | Permitted? | Where validated |
|---|---|---|---|
| (new item, `parent_uid` absent) | `None` | yes | trivially |
| (new item) | `<uid>` | yes, if uid exists in same list | `add_item` handler |
| `None` | `<uid>` | yes, if uid exists in same list and provider declares flag | `update_item` handler |
| `<uid_a>` | `<uid_b>` | yes, if uid_b exists, no cycle introduced, provider declares flag | `update_item` handler |
| `<uid>` | `None` | yes, if provider declares flag | `update_item` handler |

When an item is deleted, the platform does NOT enforce cascade behaviour on its children (FR-006). Children become orphaned at the platform layer; the provider's underlying backend may cascade, reject, or otherwise handle this (Todoist cascades, CalDAV may orphan, etc.).

## Relationships

- An item with `parent_uid = X` is logically a child of the item with `uid = X` in the same list.
- Cross-list references are not permitted — the parent must be in the same list as the child.
- Sibling ordering, completion propagation, and cascade-on-delete are all provider concerns (FR-006).

## Key entities (mapping back to spec)

| Spec entity | Implementation |
|---|---|
| Todo Item | `TodoItem` dataclass in `homeassistant.components.todo` (shadowed by this integration), extended with `parent_uid`. |
| Todo List Entity | `TodoListEntity` base class, with `SET_PARENT_ON_ITEM` declarable in `_attr_supported_features`. |
| Parent reference | `parent_uid: str \| None`, the item's identifier of another item in the same list. |
| Feature flag | `TodoListEntityFeature.SET_PARENT_ON_ITEM = 128`. |
