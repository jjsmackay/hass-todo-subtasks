# Quickstart: hass-todo-subtasks

This document gets a developer from a fresh clone to a working dev loop and a passing test run, plus a recipe for live-testing the shadow against a real HA instance.

## Prerequisites

- Python 3.13+ (matches HA's current minimum)
- A working `git` checkout of this repo

## One-time setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install homeassistant pytest pytest-homeassistant-custom-component
```

## Run the tests

```bash
pytest tests/
```

Targeted runs:

```bash
pytest tests/test_validation.py            # service-call validation
pytest tests/test_cycle_detection.py       # cycle-detection algorithm
pytest tests/test_native_detection.py      # FR-010 self-deactivation path
pytest tests/test_backward_compat.py       # FR-007 — existing items unchanged
```

## Live test against a real HA instance

1. Pick (or create) a dev HA config directory, for example `~/.hass-dev/`.
2. Initialise it once: `hass --config ~/.hass-dev` (let it run, hit Ctrl-C after onboarding).
3. Symlink the integration:
   ```bash
   mkdir -p ~/.hass-dev/custom_components
   ln -s "$(pwd)/custom_components/todo" ~/.hass-dev/custom_components/todo
   ```
4. Start HA: `hass --config ~/.hass-dev`
5. Look for the log line confirming the shadow loaded — the integration's `async_setup` emits one at INFO level.
6. Exercise the new field:
   - Add a Local To-do list (or any todo provider with `SET_PARENT_ON_ITEM` declared) via the UI.
   - Open Developer Tools → Services.
   - Call `todo.add_item` against the list, supplying `parent_uid: <existing-item-uid>`.
   - Verify via `todo.get_items` (or the UI) that the new item carries the parent reference.
7. Verify cycle rejection:
   - Try to update an item to be its own descendant. Expect `HomeAssistantError: cycle detected`.

## Verify the FR-010 self-deactivation path

Until HA core natively supports `parent_uid`, this path can only be exercised by either:

- **Patch the test HA install.** Edit the venv's `homeassistant/components/todo/__init__.py`, add a `parent_uid: str | None = None` field to the TodoItem dataclass, and restart HA. The integration's startup detection should refuse to shadow, log the deprecation message, and create a Repairs notification visible under Settings → System → Repairs.
- **Mock the disk-inspection check in tests.** Preferred for CI — see `tests/test_native_detection.py`.

## Common issues

- **Shadow doesn't load on restart.** HA caches imports; a full process restart is required after dropping the integration in. Reload-on-modify does not apply to platform components. Confirm the integration's directory is at `<config>/custom_components/todo/__init__.py`.
- **An existing todo provider stops working.** Should not happen — the shadow is a strict superset. File an issue with the HA log line that mentions the failing provider.
- **`pytest` can't find HA fixtures.** Ensure `pytest-homeassistant-custom-component` is installed in the active venv (`pip list | grep -i homeassistant`).
- **`hass` command not found.** Install HA's CLI alongside the library: `pip install homeassistant` brings it in; ensure the venv is activated.

## Cleanup

To revert to stock HA:

```bash
rm ~/.hass-dev/custom_components/todo
hass --config ~/.hass-dev  # restart
```

The shadow leaves no per-machine state outside the symlink (FR-008, SC-005). Provider data is unaffected; providers persist their own state in HA's config directory.
