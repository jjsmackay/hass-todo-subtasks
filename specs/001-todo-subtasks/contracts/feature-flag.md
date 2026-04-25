# Feature-Flag Contract: `SET_PARENT_ON_ITEM`

## Declaration

```python
class TodoListEntityFeature(IntFlag):
    """Supported features of the To-do List entity."""

    CREATE_TODO_ITEM = 1
    DELETE_TODO_ITEM = 2
    UPDATE_TODO_ITEM = 4
    MOVE_TODO_ITEM = 8
    SET_DUE_DATE_ON_ITEM = 16
    SET_DUE_DATETIME_ON_ITEM = 32
    SET_DESCRIPTION_ON_ITEM = 64
    SET_PARENT_ON_ITEM = 128  # new
```

The choice of `128` is the next free bit; see [research.md](../research.md) > item 2.

## Provider contract

A provider integration declares `SET_PARENT_ON_ITEM` in its `_attr_supported_features` if and only if it accepts the `parent_uid` field on create and update service calls AND round-trips the value through its underlying provider/backend.

A declaring provider MUST:

- Accept `parent_uid` (`str | None`) on `async_create_todo_item` and `async_update_todo_item`.
- Persist the value to its backend in whatever form the backend supports (Local To-do uses `RELATED-TO;RELTYPE=PARENT`; Todoist uses its `parent_id` field; Marvin uses its checklist-item `parentId`; etc.).
- Round-trip the value: items returned via `todo_items` MUST carry the `parent_uid` they were last set with, or that the backend independently reports.
- Self-police any backend-specific constraints (FR-005, FR-006). The platform does not enforce depth caps, deletion cascade, completion propagation, or sibling ordering.

A provider that does NOT declare the flag will see `parent_uid` rejected by the platform's service handlers before reaching provider code; provider code does not need to be aware of the field at all (FR-002, FR-007).

## Platform contract

The platform MUST:

- Reject `parent_uid` on `add_item` / `update_item` calls targeting an entity that does not declare `SET_PARENT_ON_ITEM`, with HA's standard "feature not supported" error.
- Validate that `parent_uid`, when supplied non-`None`, refers to an existing item in the same list (FR-004).
- Validate that `parent_uid`, on update, does not introduce a cycle (FR-004; algorithm in [contracts/service-update-item.md](service-update-item.md)).
- NOT enforce a maximum depth (FR-005).
- NOT prescribe semantics for cascade-on-delete, completion propagation, or sibling ordering (FR-006).

## Detection contract (FR-010)

When HA core natively gains an equivalent field, this integration detects native support at integration setup (mechanism documented in [research.md](../research.md) > item 1), refuses to register the platform, and emits a Repairs notification informing the user that the integration can be removed.

Native support is presumed equivalent if the upstream change uses the same field name (`parent_uid`) and the same flag name (`SET_PARENT_ON_ITEM`). Divergent upstream naming would be a re-research item — currently low risk, since the upstream proposal mirrors this repo's exact wire shape.
