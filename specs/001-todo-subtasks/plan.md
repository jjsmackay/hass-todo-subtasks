# Implementation Plan: Todo Item Sub-tasks

**Feature Directory:** `specs/001-todo-subtasks/`
**Spec:** [spec.md](spec.md)
**Created:** 2026-04-25
**Status:** Draft

## Technical Context

### Language & runtime

Python 3.13+, matching Home Assistant's current minimum. No additional language-level constraints. Per FR-011 the integration's manifest declares no `homeassistant` minimum version; the runtime Python version is whatever HA itself requires at install time.

### Primary dependencies

- `homeassistant` — host platform; provides the todo platform we shadow, the `voluptuous` schema layer, and the HA component-loader behaviour we depend on.
- No new third-party runtime dependencies are introduced.

### Storage

None at the integration layer. Item state is the responsibility of provider integrations (Local To-do uses iCal files, Todoist hits the Todoist API, Marvin will use its own backend). The shadow only round-trips items in-memory.

### Testing

`pytest` + `pytest-homeassistant-custom-component`, mirroring the harness HA core uses for its own todo tests so test code can be transplanted into the upstream PR with minimal change. Coverage targets:

- Service-call validation: `parent_uid` is optional, gated by `SET_PARENT_ON_ITEM`
- Existence check: `parent_uid` must resolve to an item in the same list
- Cycle detection: an item cannot be its own ancestor
- Native-support detection: the FR-010 self-deactivation path
- Backward compatibility: items without `parent_uid` round-trip unchanged (FR-007)
- Provider neutrality (acceptance scenario 5): with the shadow active, a non-declaring provider (Local To-do) loads its existing items and round-trips create/update/delete identically to stock HA — verified via at least one provider integration in addition to the abstract platform tests
- Completion isolation (acceptance scenario 2): with a parent and at least two children present, completing one child changes only that child's status — parent and sibling statuses are unchanged at the platform layer

### Target platform

Whatever Home Assistant runs on. No platform-specific code paths.

### Project type

Single-component HA custom integration. One source tree at `custom_components/todo/` plus a sibling `tests/` tree.

### Performance

Thin pass-through. The shadow adds one optional field on the item dataclass, one feature-flag check per relevant service call, and one cycle-walk per `update_item` call that supplies `parent_uid`. No additional async I/O beyond what HA's existing todo platform performs.

### Constraints

- No `homeassistant` minimum version in the manifest (FR-011); contract drift in HA core is treated as a user-side problem.
- No user-facing setup surface (FR-009): no config_flow, no diagnostics panel, no settings UI. The single permitted exception is the FR-010 deprecation Repairs notification.
- Diff-size target ~50–80 lines for the parent_uid-specific delta (SC-004). The shadow's full source tree is necessarily larger because it includes a copy of HA core's todo platform; the target applies to the patch on top of that copy.

### Scale / scope

Single integration, one-off prototype. Expected lifetime: weeks-to-months until upstream lands.

### NEEDS CLARIFICATION

None. Phase 0 research resolves the three open technical questions (native-support detection, flag-value selection, schema-extension pattern) — see [research.md](research.md).

## Constitution Check

This project does not currently maintain `.specify/memory/constitution.md`. No constitutional gates to evaluate. If a constitution is added later, this section should be re-run before implementation begins.

## Phases

### Phase 0 — Research

See [research.md](research.md). Resolves:

1. Native-support detection mechanism for FR-010
2. `TodoListEntityFeature` flag value selection for `SET_PARENT_ON_ITEM`
3. Service-schema extension pattern in HA's todo platform
4. Cycle-detection algorithm for `update_item`
5. Test-harness selection

### Phase 1 — Design & Contracts

- Entities and invariants: [data-model.md](data-model.md)
- Service contracts:
  - [contracts/service-add-item.md](contracts/service-add-item.md)
  - [contracts/service-update-item.md](contracts/service-update-item.md)
- Feature-flag contract: [contracts/feature-flag.md](contracts/feature-flag.md)
- Developer onboarding & verification: [quickstart.md](quickstart.md)

### Phase 2 — Implementation Outline

This is the last phase `/speckit-plan` produces; `/speckit-tasks` and `/speckit-implement` carry it forward.

1. **Snapshot HA core's todo platform.** Copy `homeassistant/components/todo/` from a current HA release that does NOT yet have `parent_uid` natively, into this repo's `custom_components/todo/`. Files included: `__init__.py`, `const.py`, `services.yaml`, `strings.json`, `translations/`, `manifest.json`. The snapshot is a starting point, not a version pin — the manifest itself stays open per FR-011.

2. **Adjust the manifest.** Set `domain: todo`, `name: "Todo (with sub-tasks)"`, a project version (e.g. `0.1.0`), the integration's repository URL, and explicitly OMIT the `homeassistant` minimum-version field per FR-011.

3. **Apply the parent_uid patch on top of the snapshot.**
   - `const.py` — add `SET_PARENT_ON_ITEM = 128` to the `TodoListEntityFeature` IntFlag, plus an `ATTR_PARENT_UID = "parent_uid"` constant.
   - `__init__.py` — add `parent_uid: str | None = None` to the `TodoItem` dataclass; add a `TodoItemFieldDescription` entry for `parent_uid` mirroring the existing `due_date`/`due_datetime`/`description` entries; extend the create/update service handlers to validate existence (FR-004) and cycles (FR-004 + research item 4); implement the FR-010 native-detection bail-out at `async_setup`.
   - `services.yaml` — add `parent_uid` to the `add_item` and `update_item` schemas, gated by `SET_PARENT_ON_ITEM`.
   - `strings.json` + `translations/en.json` — add description strings for the new `parent_uid` field on `add_item` / `update_item` (one entry per service), and a `repairs.native_support_detected` block with `title` ("This integration is no longer needed") and `description` (explains that core HA now supports the parent reference natively, points the user at the manifest to confirm, and tells them to uninstall the integration via HACS or by removing `custom_components/todo/`). The Repairs translation key is the only user-visible string the integration adds beyond the service field descriptions.

4. **Author tests.** Mirror HA core's todo test layout under `tests/`. One file per area in Technical Context > Testing. Use `pytest-homeassistant-custom-component` fixtures.

5. **Author HACS metadata.** A `hacs.json` at repo root with `type: "integration"` and `render_readme: true`. Omit `country` — it is only consulted for HACS default-repository discovery, which this prototype intentionally does not target (see [research.md](research.md) item 6). This file unblocks the "HACS custom repository" install path the README documents.

6. **Smoke-test against a real HA instance.** Use the procedure in [quickstart.md](quickstart.md). Verify: shadow loads, existing providers still work, `parent_uid` round-trips through Local To-do (the iCal-backed provider supports unbounded depth, so it's the most permissive smoke target), `todo.update_item` rejects cycles, `todo.add_item` rejects non-existent parent uids.

## Risks & Open Questions

- **Native-detection brittleness.** FR-010 self-deactivation requires inspecting HA core's todo module while our shadow IS that module. The leading approach (filesystem inspection of HA's installed `homeassistant/components/todo/__init__.py`) is documented in research.md. If it proves unreliable in the field, the fallback is a manifest-version comparison — but that conflicts with FR-011 and would need spec revision before adoption.
- **HA core-todo internals drift.** Without a version pin (FR-011), an HA upgrade that reshapes the todo platform's internals could break the shadow silently. This is an explicit tradeoff in the spec; the most likely first-failure mode is a TodoItem field added upstream that downstream providers start populating, which the shadow would silently drop. The Repairs notification path (FR-010) does not catch this case — it only catches the "upstream added parent_uid" case.
- **Diff-size measurement.** SC-004's 50–80-line target is for the parent_uid-specific delta, not the full custom_components/todo/ tree. Track the delta separately so the eventual upstream PR's diff size can be cited honestly.
- **Test transplantability.** Tests written against `pytest-homeassistant-custom-component` should be near-trivially portable into HA core's own todo test suite when the upstream PR is opened. Worth a brief audit at PR-prep time to confirm fixtures and import paths match.

## Progress

- [x] Phase 0 — Research ([research.md](research.md))
- [x] Phase 1 — Design & Contracts ([data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md))
- [ ] Phase 2 — Implementation Outline (above; awaits `/speckit-tasks` for actionable breakdown)
