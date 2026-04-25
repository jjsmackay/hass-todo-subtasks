# Research: Todo Item Sub-tasks

Consolidated decisions for the open technical questions identified in [plan.md](plan.md) > Technical Context.

## 1. Native-support detection mechanism (FR-010)

**Decision:** Detect native upstream support by parsing HA core's installed `homeassistant/components/todo/__init__.py` and `homeassistant/components/todo/const.py` (whichever holds each symbol in the running release) using Python's `ast` module, and checking for both: (a) a `parent_uid` `AnnAssign` node within the `TodoItem` class definition, AND (b) a `SET_PARENT_ON_ITEM` member in the `TodoListEntityFeature` enum / `IntFlag`. Both must be present to declare native support. Perform the check once at the integration's `async_setup_entry`. If detected, refuse to register the platform, log a one-line message, and create a Repairs issue telling the user the integration can be removed.

**Rationale:** HA's component-loader places `custom_components/` ahead of core in the import order, so any runtime `import homeassistant.components.todo as core_todo` from inside our shadow resolves to OUR module — not core's. Filesystem inspection bypasses that import-shadowing entirely and looks at HA's actual installed source, which is the only authoritative answer. AST parsing (rather than substring matching on the source text) avoids false positives from comments, docstrings, removed-but-still-mentioned attributes, or unrelated identifiers; checking BOTH the field and the flag avoids declaring "native support" if upstream lands one half of the change without the other (e.g. an internal-use-only field, or a flag without the wired schema). Cost is two file reads + two AST traversals at startup; cached after first call. If a file is unreadable or unparseable for any reason, the implementation defaults to "not natively supported" — i.e. fail-open for the shadow, since a false positive (claiming native support when it doesn't exist) would brick the user's todo platform, while a false negative (continuing to shadow when core could handle it) is benign and only delays cleanup.

**Alternatives considered:**

- **Re-import via `importlib` with a custom finder that skips custom_components.** Possible but fragile across HA versions; HA's loader internals are not a public API and could change. Rejected.
- **Check HA's package version metadata against a "first version that has parent_uid" mapping.** Requires us to maintain the mapping (an extra release-tracking burden) and conflicts with FR-011's no-version-pin stance. Rejected.
- **Use `dataclasses.fields()` on a side-imported core `TodoItem`.** Same import-order-shadowing problem as the first alternative. Rejected.
- **Have HA core publish a stable feature-detection sentinel (e.g. a module-level `__supports_parent_uid__ = True`).** Requires upstream to land first, which is exactly the condition we're trying to detect. Rejected (chicken-and-egg).

**Implementation notes:**

- Resolve HA's installed root via `os.path.dirname(homeassistant.__file__)` then join `components/todo/`. The `TodoItem` dataclass currently lives in `__init__.py`; the `TodoListEntityFeature` IntFlag currently lives in `const.py`. The detection helper should read whichever file holds each symbol in the running release — locate by parsing each file once and searching for `ClassDef` nodes with the expected names.
- Field check: walk the body of the matched `TodoItem` `ClassDef` for an `AnnAssign` whose `target.id` is `parent_uid`.
- Flag check: walk the body of the matched `TodoListEntityFeature` `ClassDef` for an `Assign` (or `AnnAssign`) whose target is `SET_PARENT_ON_ITEM`.
- Cache the (boolean) result in module scope so it does not re-run on reload.
- Wrap the entire detection routine in a broad `try`/`except` that returns `False` on any exception (file-not-found, parse error, unexpected AST shape). Fail-open per the rationale above.

## 2. `TodoListEntityFeature` flag value selection

**Decision:** `SET_PARENT_ON_ITEM = 128`.

**Rationale:** `TodoListEntityFeature` is an `IntFlag` whose existing members occupy bits 1, 2, 4, 8, 16, 32, 64. The next free bit is 128. This is the value the upstream PR will use (assuming no other flag lands between now and then), so picking it now keeps this shadow's wire format identical to the eventual upstream form — important for SC-004 and for round-trip compatibility once a user upgrades onto a native-support release.

**Alternatives considered:** none — IntFlag conventions and existing usage dictate this directly.

**Caveat:** If HA core adds another flag (e.g. a hypothetical `SET_LABELS_ON_ITEM`) before our upstream PR lands and takes 128, the parent_uid PR would shift to 256. Re-confirm at PR-prep time, not at planning time.

## 3. Service-schema extension pattern

**Decision:** Add `parent_uid` to the existing `TodoItemFieldDescription` registry that already covers `due_date`, `due_datetime`, and `description`. Both `services.yaml` (declarative, for the UI) and the runtime schemas in `__init__.py` (for validation) iterate over this registry, so adding one entry plumbs the field through both surfaces.

**Rationale:** This pattern is what HA's todo platform already uses for every optional item-level field. Following it for `parent_uid` makes the patch mechanically identical to the precedent fields, which is a core part of the upstream-proposal pitch ("no new platform machinery"). The diff is small and easy to review.

**Alternatives considered:**

- **Define a parent_uid-specific schema branch.** Adds machinery the existing fields don't need. Rejected.
- **Inline `vol.Optional(ATTR_PARENT_UID): cv.string` directly in each service schema without using `TodoItemFieldDescription`.** Works but bypasses the existing extension pattern, which loses the "no new machinery" property. Rejected.

## 4. Cycle-detection algorithm (`update_item`)

**Decision:** Iterative parent-walk from the candidate's would-be parent up the ancestor chain, terminating on (a) reaching an item whose `parent_uid` is `None` (no cycle, accept), (b) reaching the candidate's own `uid` (cycle, reject), or (c) exceeding a safety bound equal to the current list size (defensive — should be unreachable in well-formed lists; if hit, reject and log).

**Rationale:** Cycle detection on a single new edge in a tree-shaped graph is well-established. Iterative beats recursive to avoid Python's recursion limit on degenerate input. The safety bound guards against malformed external state (e.g. a provider that previously violated the invariant). O(depth) per call, no extra memory beyond the current ancestor pointer.

**Alternatives considered:**

- **Full DFS/BFS over the list's reference graph.** Overkill — only the new edge can introduce a cycle. Rejected.
- **Tarjan's strongly-connected-components.** Massive overkill for tree-shaped data. Rejected.
- **Mark-and-sweep with a `visited` set.** Equivalent for our case but with extra allocation overhead. Rejected in favour of plain ancestor-walk.

## 5. Test harness

**Decision:** `pytest` + `pytest-homeassistant-custom-component`, with the test layout mirroring HA core's `tests/components/todo/` so test files transplant cleanly when the upstream PR is opened.

**Rationale:** This is the canonical custom-integration test harness and matches what HA core uses for its own todo tests. Writing tests in this form now maximises the upstream PR's reviewability — reviewers see tests that look exactly like the ones already in `tests/components/todo/`.

**Alternatives considered:**

- **Standalone pytest with hand-rolled HA fixtures.** Works but produces tests that need rewriting to land upstream. Rejected.
- **`unittest`-style tests.** HA core has migrated to pytest; using `unittest` here would also need rewriting. Rejected.

## 6. HACS metadata

**Decision:** Provide a minimal `hacs.json` at the repo root with `type: "integration"` and `render_readme: true`. Do not target the HACS default repositories list; the README's installation instructions specify "custom repositories" install.

**Rationale:** Minimum required for the README-documented HACS install flow to work. Beyond that, this prototype does not need first-class HACS visibility — its lifetime is intentionally short and its install audience is intentionally small.

**Alternatives considered:**

- **Apply for inclusion in HACS default repositories.** Out of scope per the spec's prototype framing. Rejected.
- **Skip `hacs.json` entirely.** Would break the README's HACS install flow. Rejected.
