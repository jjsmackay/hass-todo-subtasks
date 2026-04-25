# Tasks: Todo Item Sub-tasks

**Feature Directory:** `specs/001-todo-subtasks/`
**Spec:** [spec.md](spec.md)
**Plan:** [plan.md](plan.md)
**Created:** 2026-04-25
**Status:** Draft

---

## User Stories

The spec uses acceptance-scenario numbering rather than P1/P2/P3 priority labels. The four user stories below are derived from the functional requirements and acceptance scenarios — see [spec.md](spec.md) for the full text.

| ID | Priority | Story | Spec mapping |
|---|---|---|---|
| US1 | P1 | A provider integration that declares `SET_PARENT_ON_ITEM` can round-trip a `parent_uid` through `add_item` / `update_item`, and items with no parent reference behave exactly as they do today. | FR-001, FR-002, FR-003, FR-007; acceptance scenarios 1, 5 (FR-008 and FR-011 are addressed in Setup tasks; FR-009 is enforced by absence — see T034) |
| US2 | P1 | The platform validates `parent_uid` invariants (existence in same list, no cycles, no self-parent) and rejects bad calls with clear errors before reaching provider code. | FR-004; acceptance scenarios 3, 4; cycle edge case |
| US3 | P2 | When the running Home Assistant core supports the parent reference natively, the integration self-deactivates with a Repairs notification rather than continuing to shadow. | FR-010; acceptance scenario 6 |
| US4 | P2 | The platform delegates depth limits, cascade-on-delete, completion propagation, and sibling ordering to the provider integration — i.e. it does NOT enforce platform-level semantics. | FR-005, FR-006; acceptance scenario 2; edge cases on parent deletion / completion / depth |

**MVP scope:** US1 + US2. Without US3 the integration still works; the user is just expected to uninstall manually once upstream lands. Without US4's verification, FR-005 and FR-006 are upheld by omission (we never wrote enforcement code) but not asserted by tests — fine for prototype.

---

## Phase 1 — Setup

- [ ] T001 Snapshot Home Assistant core's `homeassistant/components/todo/` directory into `custom_components/todo/` at a current HA release that does NOT yet support `parent_uid` natively. Copy `__init__.py`, `const.py`, `services.yaml`, `strings.json`, `translations/`, `manifest.json`. At the top of `custom_components/todo/__init__.py`, add a comment recording the source HA version (e.g. `# Snapshotted from homeassistant==<X.Y.Z>; see plan.md > Phase 2 step 1`).
- [ ] T002 [P] Adjust `custom_components/todo/manifest.json`: keep `domain: "todo"`, change `name` to `"Todo (with sub-tasks)"`, set `version` to `"0.1.0"`, set `documentation` and `issue_tracker` URLs to this repository, set `codeowners` to the maintainer's GitHub handle, and OMIT any `homeassistant` minimum-version field per FR-011. Per [plan.md](plan.md) > Phase 2 step 2.
- [ ] T003 [P] Create `hacs.json` at the repo root with content `{"type": "integration", "render_readme": true}`. Do NOT include `country` — see [research.md](research.md) item 6.
- [ ] T004 [P] Create `requirements-test.txt` at the repo root listing `pytest`, `pytest-homeassistant-custom-component`, and `homeassistant`. Document the install step in [quickstart.md](quickstart.md) if not already present.
- [ ] T005 [P] Create `tests/conftest.py` with the `enable_custom_integrations` fixture from `pytest-homeassistant-custom-component` (autouse) so subsequent test files don't repeat the boilerplate.

## Phase 2 — Foundational

These touch the dataclass and IntFlag that every user story depends on, so they must complete before US1, US2, US3 begin. T006 + T007 share `const.py` and run sequentially; T008 + T009 share `__init__.py` and run sequentially.

- [ ] T006 Add `ATTR_PARENT_UID = "parent_uid"` to `custom_components/todo/const.py`, alongside the existing `ATTR_*` constants.
- [ ] T007 Add `SET_PARENT_ON_ITEM = 128` as a new member of the `TodoListEntityFeature` IntFlag in `custom_components/todo/const.py`. Position after the existing `SET_DESCRIPTION_ON_ITEM = 64` member to preserve declaration order.
- [ ] T008 Add `parent_uid: str | None = None` to the `TodoItem` dataclass in `custom_components/todo/__init__.py`. Position after the existing `description` field; keep the default of `None` so existing call sites are unaffected.
- [ ] T009 Add a `TodoItemFieldDescription` entry for `parent_uid` in `custom_components/todo/__init__.py`, mirroring the shape of the existing `due_date` / `due_datetime` / `description` entries: `service_field` → `ATTR_PARENT_UID`, `validation` → `cv.string` (allowing `None`), `required_feature` → `TodoListEntityFeature.SET_PARENT_ON_ITEM`. Per [research.md](research.md) item 3.

## Phase 3 — User Story 1: Provider can round-trip `parent_uid`

**Independent test criterion:** with a test provider that declares `SET_PARENT_ON_ITEM`, calling `todo.add_item` with a `parent_uid` and then reading the item back returns the same `parent_uid`. Calling `todo.add_item` against a provider that does NOT declare the flag with a `parent_uid` argument fails with HA's standard "feature not supported" error. Items created without a `parent_uid` round-trip identically to stock HA behaviour.

T010 / T011 / T012 share `__init__.py` and run sequentially. T013 / T014 / T015 / T016 / T017 are different files and can run in parallel with each other and (where applicable) with T010-T012.

- [ ] T010 [US1] In `custom_components/todo/__init__.py`, extend the service-schema construction (the part that iterates over `TodoItemFieldDescription` entries to build `vol.Schema`s) so that `parent_uid` is included in both the `add_item` and `update_item` schemas, gated by the `SET_PARENT_ON_ITEM` feature-flag check that already gates the other optional fields. Per [contracts/service-add-item.md](contracts/service-add-item.md) and [contracts/service-update-item.md](contracts/service-update-item.md). **Adaptive note:** if the snapshot taken in T001 uses a different schema-construction pattern (e.g. inline schema literals rather than iteration over `TodoItemFieldDescription`), adapt this task to that pattern but preserve the property that `parent_uid` is wired through the same mechanism the existing optional fields (`due_date`, `due_datetime`, `description`) already use. Verify the assumption against the snapshot before starting.
- [ ] T011 [US1] In the `add_item` service handler in `custom_components/todo/__init__.py`, propagate the optional `parent_uid` from the validated service-call data onto the constructed `TodoItem` instance before dispatching to `async_create_todo_item`. Absence of the field maps to `parent_uid = None`.
- [ ] T012 [US1] In the `update_item` service handler in `custom_components/todo/__init__.py`, propagate `parent_uid` onto the merged `TodoItem` according to the contract's three-state rule (absent ⇒ preserve existing value; explicit `None` ⇒ clear; string ⇒ replace). Per [contracts/service-update-item.md](contracts/service-update-item.md) > Behaviour.
- [ ] T013 [P] [US1] Add `parent_uid` field entries to `custom_components/todo/services.yaml` under both `add_item` and `update_item`, using a `text` selector and the example `"abc123"`. Per [contracts/service-add-item.md](contracts/service-add-item.md) > Schema.
- [ ] T014 [P] [US1] Add description strings for the new `parent_uid` field in `custom_components/todo/strings.json`, under both `services.add_item.fields` and `services.update_item.fields`. Use `name: "Parent UID"` and a `description` that explains the field is optional and references the parent item by uid in the same list. **Also** add an `errors` block at the file root (or extend the existing one if present in the snapshot) with two entries used by US2's validations: `parent_not_found: "The supplied parent_uid does not match any item in this list."` and `cycle_detected: "The supplied parent_uid would create a cycle (an item cannot be its own ancestor)."`. T015 mirrors all of T014 into `translations/en.json`, so both the field strings and the error strings land in one pass.
- [ ] T015 [P] [US1] Mirror the new strings from T014 into `custom_components/todo/translations/en.json`.
- [ ] T016 [P] [US1] Author `tests/test_validation.py` covering: (a) `parent_uid` is optional on `add_item` / `update_item`; (b) supplying `parent_uid` against a provider that does NOT declare `SET_PARENT_ON_ITEM` raises `HomeAssistantError` with the standard "feature not supported" code; (c) supplying `parent_uid` against a provider that DOES declare the flag succeeds and the item is created/updated with the supplied value. Use a fixture provider that exposes the flag as a parameter so both branches can be exercised.
- [ ] T017 [P] [US1] Author `tests/test_backward_compat.py` covering: items created without a `parent_uid` field present in the service data round-trip identically to stock HA's todo platform — same fields populated, no `parent_uid` key serialised, `_attr_supported_features` of providers without the flag is unchanged. Per FR-007.

## Phase 4 — User Story 2: Platform validates `parent_uid` invariants

**Independent test criterion:** `add_item` and `update_item` reject calls where `parent_uid` does not resolve to an existing item in the same list, with the error string identifying "parent not found." `update_item` rejects calls where `parent_uid` equals the item being updated (immediate self-cycle) or where the proposed new edge would close a cycle through the existing parent chain. The cycle check is bounded.

T018 / T019 / T020 share `__init__.py` and run sequentially. T021 and T022 are different test files and run in parallel with each other and with the implementation tasks.

- [ ] T018 [US2] In the `add_item` handler in `custom_components/todo/__init__.py`, after the schema validation succeeds and `parent_uid` is non-`None`, look up the uid against the entity's current `todo_items` list. If not present, raise `HomeAssistantError` with translation key `errors.parent_not_found`. Per FR-004 and [contracts/service-add-item.md](contracts/service-add-item.md) > Behaviour.
- [ ] T019 [US2] In the `update_item` handler in `custom_components/todo/__init__.py`, perform the same existence check as T018, plus a self-parent check: if the supplied `parent_uid` equals the item being updated, raise `HomeAssistantError` with translation key `errors.cycle_detected` (immediate self-cycle).
- [ ] T020 [US2] Implement an iterative cycle-detection helper `_would_introduce_cycle(items, target_uid, candidate_parent_uid) -> bool` in `custom_components/todo/__init__.py` per the algorithm in [contracts/service-update-item.md](contracts/service-update-item.md) > Cycle-detection algorithm. Walk ancestors from the candidate parent, terminating on `None` (no cycle), encountering `target_uid` (cycle), or exceeding `len(items)` iterations (defensive bound; reject and log). Call this helper from the `update_item` handler immediately after T019's self-parent check and raise `HomeAssistantError` with translation key `errors.cycle_detected` on a positive result.
- [ ] T021 [P] [US2] Author `tests/test_existence.py` covering: `add_item` with a non-existent `parent_uid` raises `HomeAssistantError` ("parent not found"); `update_item` with a non-existent `parent_uid` raises the same; both errors are user-readable and reference the bad uid.
- [ ] T022 [P] [US2] Author `tests/test_cycle_detection.py` covering: self-parent rejection (item set as its own parent); two-step cycle (A → B → A); three-step cycle (A → B → C → A); a chain longer than the list size hits the safety bound and rejects defensively (construct by mutating in-memory items to include a malformed cycle, then call update_item on it). Add an extra test that confirms a deep-but-non-cyclic chain (depth 10) is permitted.

## Phase 5 — User Story 3: Self-deactivation when upstream lands

**Independent test criterion:** with HA core's installed todo `__init__.py` AND `const.py` patched (or mocked) so that `TodoItem` has a `parent_uid` field AND `TodoListEntityFeature` has a `SET_PARENT_ON_ITEM` member, the integration's `async_setup_entry` returns False (or equivalent — refuses to register the platform) and a Repairs issue with key `native_support_detected` is created. Without those patches, the integration loads and operates normally.

T023 and T024 share `__init__.py`. T025 / T026 / T027 are different files and run in parallel.

- [ ] T023 [US3] Implement `_detect_native_support() -> bool` in `custom_components/todo/__init__.py` per [research.md](research.md) item 1's implementation notes. AST-parse HA core's installed `homeassistant/components/todo/__init__.py` and `homeassistant/components/todo/const.py` (locate via `os.path.dirname(homeassistant.__file__)`); look for an `AnnAssign` with target `parent_uid` inside the `TodoItem` `ClassDef`, AND an assignment to `SET_PARENT_ON_ITEM` inside the `TodoListEntityFeature` `ClassDef`. Both must be present. Wrap in a broad `try`/`except` returning `False` on any exception (fail-open per research notes). Cache the result in module scope.
- [ ] T024 [US3] At the start of `async_setup_entry` (or `async_setup`, whichever is the integration's entrypoint after the snapshot) in `custom_components/todo/__init__.py`, call `_detect_native_support()`. If True: log an INFO-level message naming the integration and recommending uninstall; create a Repairs issue via `async_create_issue` with `domain=DOMAIN`, `issue_id="native_support_detected"`, `is_fixable=False`, `severity=ir.IssueSeverity.WARNING`, `translation_key="native_support_detected"`; return False (refuse to register). If False: proceed to the normal platform registration flow inherited from the snapshot.
- [ ] T025 [P] [US3] Add a `repairs.native_support_detected` block to `custom_components/todo/strings.json` with `title: "Todo (with sub-tasks) is no longer needed"` and `description` explaining that the running Home Assistant release supports the parent reference natively, that this integration declined to shadow, and that the user can safely remove it via HACS (or by deleting `custom_components/todo/`).
- [ ] T026 [P] [US3] Mirror the `repairs.native_support_detected` block from T025 into `custom_components/todo/translations/en.json`.
- [ ] T027 [P] [US3] Author `tests/test_native_detection.py` covering: (a) `_detect_native_support()` returns `False` against a stock HA todo source (use the actual installed `homeassistant` package as the input — the test only passes on HA versions without the field, which is precisely the supported substrate); (b) `_detect_native_support()` returns `True` when the helper is fed a temp directory containing patched copies of `__init__.py` and `const.py` that define both symbols (use `monkeypatch` to point the helper at the temp dir); (c) `True` from the detector causes `async_setup_entry` to return `False` and call `async_create_issue` once with `issue_id="native_support_detected"`; (d) `False` from the detector lets setup proceed normally.

## Phase 6 — User Story 4 / Polish & Cross-Cutting

These tasks verify the platform's deliberate non-actions (FR-005, FR-006), the manifest's no-version-pin posture (FR-011), and end-to-end live behaviour. Most are tests; one is a manual smoke step.

- [ ] T028 [P] [US4] Author `tests/test_completion_isolation.py` covering: in a list with a parent and at least two children, calling `update_item` to mark one child as `completed` leaves the parent's status unchanged AND leaves the sibling's status unchanged. Per acceptance scenario 2 / FR-006.
- [ ] T029 [P] [US4] Author `tests/test_provider_neutrality.py` covering: with the shadow registered as the platform, the Local To-do provider (or, if Local To-do is impractical to fixture, an in-memory test provider declaring CREATE/UPDATE/DELETE flags but NOT `SET_PARENT_ON_ITEM`) loads its existing items and round-trips create/update/delete identically to stock HA. Per acceptance scenario 5 / FR-007.
- [ ] T030 [P] [US4] Author `tests/test_no_version_pin.py` covering: parse `custom_components/todo/manifest.json`, assert that no `homeassistant` key is present at the top level, per FR-011.
- [ ] T031 Manual smoke test against a live Home Assistant instance per [quickstart.md](quickstart.md) > "Live test against a real HA instance". Confirm: shadow loads (log line visible at startup); a Local To-do list accepts `parent_uid` via `todo.add_item` and round-trips it; `todo.update_item` with a `parent_uid` that creates a self-cycle is rejected with the cycle error; `todo.add_item` against a provider lacking `SET_PARENT_ON_ITEM` rejects `parent_uid`. Record results as a comment in the eventual upstream PR description; no committed artifact. **Note on dual coverage:** T029 covers the "existing providers continue to work" property at the unit level using an in-memory test provider; T031 verifies the same property end-to-end against a real provider implementation. The two are intentionally redundant — different scopes, different failure modes.
- [ ] T032 Update [specs/001-todo-subtasks/checklists/requirements.md](checklists/requirements.md) with a final coverage note: every functional requirement (FR-001 through FR-011) and acceptance scenario (1-6) is covered by either a numbered test from T016 / T017 / T021 / T022 / T027 / T028 / T029 / T030 / T033 / T034 or by the T031 manual smoke step. Brief mapping table inside the existing Notes section.
- [ ] T033 [P] [US4] Author `tests/test_platform_non_action.py` covering the platform's deliberate non-actions per FR-005 and FR-006: (a) **cascade-on-delete**: in a list with a parent and children, deleting the parent leaves each child's `parent_uid` referencing the now-missing uid — the platform does NOT auto-clear or auto-delete children; provider integrations may handle this differently in their own `async_delete_todo_items`, but the platform layer must not; (b) **depth non-enforcement**: creating a chain of items at depth 5+ via successive `add_item` calls succeeds at the platform layer regardless of any depth caps a real provider would enforce — verifies the platform does not impose a `max_subtask_depth`. Use the same in-memory test provider used by T029 so both behaviours can be exercised without provider-specific quirks.
- [ ] T034 [P] [US4] Author `tests/test_no_ui_surface.py` covering FR-009: parse `custom_components/todo/manifest.json` and assert that `config_flow` is either absent or explicitly `false`; assert that `custom_components/todo/config_flow.py` does not exist on disk. This is a defensive regression net — without it, a future contributor could add a config flow without realising FR-009 prohibits it. Per FR-009 (positive coverage) and the [Clarifications session 2026-04-25](spec.md) Q1 answer.

---

## Dependencies

```
Phase 1 (T001-T005) ─┐
                     ├─→ Phase 2 (T006-T009) ─┬─→ Phase 3 (US1: T010-T017)
                                              ├─→ Phase 4 (US2: T018-T022) [requires US1's handler stubs]
                                              └─→ Phase 5 (US3: T023-T027) [independent of US1/US2]

                                                                  Phase 3 ─┐
                                                                  Phase 4 ─┼─→ Phase 6 (Polish: T028-T034)
                                                                  Phase 5 ─┘
```

Notes on the cross-edges:

- US2 (T018-T020) modifies the `add_item` and `update_item` handlers introduced in US1 (T011, T012). Implement US1 first, then layer US2's validations on top.
- US3 (T023-T027) is genuinely independent of US1 / US2 — the detection check sits ahead of all platform registration. It can be developed in parallel with US1 and US2 by a second contributor if desired.
- Polish tests (T028-T030) verify behaviour that should already exist after US1 and US2 land; they are last-in-time for sequencing but their files are independent and can be authored alongside the implementation phases if convenient.

## Parallel execution examples

**Within Phase 1 (Setup):** T002, T003, T004, T005 all touch different files and can run in parallel after T001 completes.

**Within Phase 3 (US1):** T013 (services.yaml), T014 (strings.json), T015 (translations/en.json), T016 (test_validation.py), T017 (test_backward_compat.py) all touch different files. T010-T012 share `__init__.py` and run sequentially; the others can run in parallel with that sequence and with each other.

**Within Phase 4 (US2):** T021 (test_existence.py) and T022 (test_cycle_detection.py) are independent test files and run in parallel. T018-T020 share `__init__.py` and run sequentially.

**Within Phase 5 (US3):** T025 (strings.json), T026 (translations/en.json), T027 (test_native_detection.py) all touch different files and run in parallel. T023-T024 share `__init__.py` and run sequentially.

**Within Phase 6 (Polish):** T028, T029, T030, T033, T034 are independent test files and run fully in parallel. T031 (manual smoke) and T032 (docs) are sequential and best done last.

**Cross-phase parallelism:** Phase 5 (US3) shares no files with Phase 3 (US1) or Phase 4 (US2) (except `strings.json` and `translations/en.json` for the Repairs strings vs. service-field strings — disjoint blocks within those files). With light coordination, US3 implementation can happen in parallel with US1 + US2 by a second contributor.

## Implementation strategy

**MVP first.** Complete Phase 1 → Phase 2 → Phase 3 (US1) → Phase 4 (US2). After Phase 4 the integration delivers the spec's primary capability (parent reference round-trip with full validation) and can be installed and used by the Marvin consumer integration. SC-001, SC-003, SC-005, and most of SC-002 are achievable with just MVP scope.

**Then US3 (Phase 5).** Adds the FR-010 self-deactivation. Without this, users on a future HA release with native support would silently keep using the shadow; with it, they get a clear "uninstall me" prompt. Worth doing before the integration is published more broadly than personal use.

**Polish last.** Phase 6 verifies the deliberate non-actions and produces the testing-coverage map. None of these gate functional release; they harden against regression and produce the artifact (the manifest + tests) that the upstream PR will need.

**Diff-size discipline (SC-004).** Track the parent_uid-specific delta — measured against the unmodified HA core todo snapshot — separately from the full `custom_components/todo/` tree. Aim for the 50-80-line target on the delta, not the snapshot.

---

## Format Validation

All tasks above conform to the required checklist format:

- ✅ Every task starts with `- [ ]`
- ✅ Every task has a sequential `T###` ID (T001 through T034)
- ✅ `[P]` marker present only on tasks that are parallelisable (different files, no incomplete-task dependency)
- ✅ `[USx]` story label present on every task in Phase 3 / Phase 4 / Phase 5 / Phase 6 (US4) and absent on Phase 1 / Phase 2 / Phase 6 (manual + docs) tasks
- ✅ Every task names an exact file path or directory
- ✅ Tests requested explicitly via [plan.md](plan.md) > Technical Context > Testing — task list includes corresponding test files, organised under their owning user story

## Coverage cross-reference

| Spec item | Task(s) |
|---|---|
| FR-001 (parent reference field) | T008, T009 |
| FR-002 (feature flag mechanism) | T007, T009, T010 |
| FR-003 (services accept parent_uid) | T010, T011, T012, T013, T014, T015 |
| FR-004 (existence + cycle invariants) | T018, T019, T020, T021, T022 |
| FR-005 (no platform depth limit) | T033 (verifies non-action) |
| FR-006 (no platform cascade/completion semantics) | T028 (completion isolation), T033 (cascade-on-delete) |
| FR-007 (items without parent_uid unchanged) | T017, T029 |
| FR-008 (custom-component install/remove) | T001, T002 |
| FR-009 (no UI surface) | T034 (defensive regression net); enforced by absence of any config_flow / diagnostics task |
| FR-010 (self-deactivation on native support) | T023, T024, T025, T026, T027 |
| FR-011 (no homeassistant minimum) | T002, T030 |
| Acceptance scenario 1 (round-trip) | T011, T012, T016 |
| Acceptance scenario 2 (completion isolation) | T028 |
| Acceptance scenario 3 (provider without flag rejects) | T010, T016 |
| Acceptance scenario 4 (parent not found) | T018, T019, T021 |
| Acceptance scenario 5 (existing providers unchanged) | T017, T029 |
| Acceptance scenario 6 (native-support deactivation) | T024, T027 |
| SC-001 (CRUD across restart) | T011, T012, T016, T031 |
| SC-002 (existing providers continue to load) | T029, T031 |
| SC-003 (Marvin can develop against this) | unblocked by MVP completion (Phase 1-4) |
| SC-004 (50-80-line delta) | tracking discipline noted in Implementation Strategy |
| SC-005 (clean uninstall) | T031, [quickstart.md](quickstart.md) > Cleanup |
