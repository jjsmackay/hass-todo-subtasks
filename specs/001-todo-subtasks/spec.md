# Feature Specification: Todo Item Sub-tasks

**Feature Directory:** `specs/001-todo-subtasks/`
**Created:** 2026-04-25
**Status:** Draft
**Input:** See [README.md](../../README.md) — user-facing project description, installation, and design rationale.

---

## Overview

Home Assistant's todo platform lets integrations expose to-do lists as entities, but the underlying item model has no concept of parent-child relationships. Every major task backend the platform talks to (Todoist, Apple Reminders, CalDAV, Microsoft To Do, Google Tasks, Amazing Marvin) supports sub-tasks in some form, and today they either round-trip the relationship through ad-hoc workarounds or simply lose the structure on entry.

This feature adds an optional parent reference to to-do items so a provider integration can faithfully represent hierarchical tasks against the platform's standard model. The change ships as a custom integration that shadows the built-in `todo` component while a matching upstream proposal is in flight; once the upstream change lands, this integration becomes redundant.

## Clarifications

### Session 2026-04-25

- Q: Should the integration expose any user-facing UI surface (config flow, diagnostics, repairs panel) beyond shadowing the todo component? → A: No — silent shadow only, no config flow, no diagnostics panel, no UI entry. Confirmation that the shadow is active is via HA logs and the `custom_components/` directory only.
- Q: When a user is on an HA version that already has the parent reference field natively, what should the shadow do? → A: Self-deactivate — at setup, detect native support; if present, refuse to shadow, emit a Repairs notification telling the user to uninstall, and fall through to core.
- Q: How should the integration handle Home Assistant version compatibility? → A: No pin — declare no `homeassistant` minimum version requirement; the integration loads on any HA version, drift is the user's responsibility.

## User Scenarios & Testing

### Primary User Story

A user has a provider integration (e.g. Amazing Marvin) that natively models tasks with embedded sub-items. They expect their todo entity in Home Assistant to expose the same structure, so that automations, dashboards, and voice assistants can act on individual sub-items independently of the parent.

### Acceptance Scenarios

1. **Given** a provider integration that declares sub-task support, **When** the user creates a todo item with a parent reference pointing to another item in the same list, **Then** the item is stored and reported back with its parent reference intact, and the relationship survives a full reload of Home Assistant.

2. **Given** a parent item with one or more child items, **When** the user (or an automation) marks a child complete, **Then** only that child's status changes and the parent and siblings are unaffected unless the provider's own backend rules say otherwise.

3. **Given** a provider integration that does **not** declare sub-task support, **When** a service call is made with a parent reference, **Then** the call fails with the platform's standard "feature not supported" error and no item is mutated.

4. **Given** a service call with a parent reference, **When** the referenced parent does not exist in the same list, **Then** the call is rejected and the user is informed that the parent could not be found.

5. **Given** an existing todo entity from any provider that doesn't use sub-tasks, **When** the integration is installed, **Then** all current items continue to round-trip identically with no behavioral change.

6. **Given** the integration is installed and the user upgrades Home Assistant to a version whose core todo platform already supports the parent reference field natively, **When** Home Assistant starts, **Then** the integration declines to shadow the core component, the core component loads in its place, and a Repairs notification appears telling the user the integration can be removed.

### Edge Cases

- A service call attempts to make an item its own ancestor (direct or indirect cycle). The platform must reject this regardless of provider.
- A parent item is deleted while it still has children. The platform leaves resolution to the provider (cascade, orphan, or reject — provider's call).
- A provider supports sub-tasks but caps depth (e.g. Todoist at 4, Google/Microsoft/Marvin at 1). The platform does not enforce a depth limit; the provider rejects too-deep calls in its own create/update path.
- A sub-item carries fewer fields than its parent (e.g. Marvin checklist items only have summary + status). The platform accepts partially-populated items; richness is provider-defined.
- A user replaces the integration with stock HA after creating items with parent references. Item data persists per provider; the platform-level field is simply dropped from API responses on stock HA. (See assumptions.)

## Requirements

### Functional Requirements

- **FR-001**: A todo item MUST be able to carry an optional reference to another todo item that is treated as its parent. The reference MUST be either absent (top-level item) or the unique identifier of an item in the same list.

- **FR-002**: The platform MUST expose a feature flag that a provider integration declares to opt into accepting parent references. Provider integrations that do not declare the flag MUST behave exactly as they do today.

- **FR-003**: The platform's standard "add item" and "update item" service calls MUST accept the parent reference as an optional input, gated by the feature flag declared in FR-002.

- **FR-004**: The platform MUST validate that any supplied parent reference resolves to an existing item in the same list at the time of the call, and MUST reject calls that would create a cycle (an item becoming its own ancestor through any chain of parent references).

- **FR-005**: The platform MUST NOT enforce a maximum depth for parent-child relationships. Depth limits are a provider concern.

- **FR-006**: The platform MUST NOT prescribe semantics for what happens to children when a parent is deleted, nor for whether completing a parent affects children, nor for sibling ordering. These are provider concerns.

- **FR-007**: Items with no parent reference MUST be indistinguishable in behavior from items as they exist today. Existing provider integrations and existing items MUST continue to work without modification.

- **FR-008**: The integration MUST install as a custom component that fully replaces the built-in todo platform while present, and MUST be removable, with stock behavior restored once removed.

- **FR-009**: The integration MUST NOT expose a user-facing setup surface (no config flow, no diagnostics panel, no settings UI, no entry under Settings → Devices & Services). The shadow activates purely from the integration's presence on disk; activation MAY be confirmed by inspecting Home Assistant logs at startup and by the existence of the integration directory under `custom_components/`. The only permitted UI surface is the Repairs notification described in FR-010, and only under the conditions stated there.

- **FR-010**: At integration setup, the integration MUST detect whether the running Home Assistant core already supports a parent reference on todo items natively. If native support is detected, the integration MUST refuse to shadow the core `todo` component, MUST allow the core component to load instead, and MUST emit a Repairs notification informing the user that the integration can now be removed. If native support is not detected, the integration MUST proceed to shadow the core component as normal.

- **FR-011**: The integration's manifest MUST NOT declare a minimum Home Assistant version. The integration is expected to load on any HA version that exposes a todo platform; users assume responsibility for any breakage caused by HA core changes that diverge from what the shadow expects.

### Key Entities

- **Todo Item** — the existing platform item, now with one additional optional attribute: a reference to a parent item by unique identifier. All other attributes (summary, identifier, status, due, description) are unchanged.

- **Todo List Entity** — the existing platform entity, now with one additional supported feature flag declaring whether the entity accepts parent references on item create/update.

## Success Criteria

### Measurable Outcomes

- **SC-001**: A provider integration that declares sub-task support can round-trip a parent reference through create, read, update, and delete with no data loss across a Home Assistant restart.

- **SC-002**: All existing provider integrations (Todoist, CalDAV, Local To-do, Google Tasks, Microsoft To Do, Bring, Mealie, OurGroceries) continue to load and serve their existing items without modification when this integration is installed in place of the built-in todo component.

- **SC-003**: A consumer integration (the Amazing Marvin integration) can be developed and run against an HA instance with this integration installed, without waiting for any upstream change.

- **SC-004**: The diff implementing the change is small enough (target: 50–80 lines, plus tests, measured against the parent-reference-specific delta on top of the current HA core todo platform — not the full `custom_components/todo/` snapshot, which necessarily copies the entire upstream tree) that it can be submitted to `home-assistant/core` substantially as-is once the corresponding architecture discussion is approved.

- **SC-005**: Removing the integration restores stock todo behavior with no residual configuration or state required, beyond per-provider data that the providers themselves manage.

## Assumptions

- The architecture-discussion-then-PR upstream path will succeed, on a timeline of weeks to months. This integration exists to unblock real provider work in the meantime, not as a permanent fork.

- Providers self-police depth, cascade-on-delete, completion propagation, and sibling ordering. The platform's contribution is the data field and the existence/cycle invariants; everything else is delegated.

- Feature detection on stock HA uses a runtime check (presence of the new attribute on the item type). When the upstream change lands, that check silently flips to "supported" and no consumer migration is required.

- Custom-component shadowing of a built-in domain is a supported pattern in HA. Installing this integration places it ahead of the built-in todo component in the load order, and existing platform integrations that declare `todo` continue to register against whatever component currently owns the domain.

- A user who installs this integration accepts that they are running an unmerged proposal locally. The integration's status is "personal use / prototype," tracking the upstream discussion.

- The integration declares no minimum Home Assistant version. If a future HA release changes the todo platform's internals in a way that diverges from what the shadow expects, the user is responsible for diagnosing and uninstalling. This is an explicit tradeoff in favor of keeping the prototype's surface minimal — see FR-011.

## Out of Scope

- Nested todo **lists**. The relationship being added is between items in the same list; entity-to-entity composition is a separate, more invasive feature with its own architecture concerns.

- A platform-level `max_subtask_depth` attribute on todo list entities. This is a candidate follow-up only if multiple providers end up duplicating equivalent depth-validation code.

- Cascade-on-delete, completion-propagation, and sibling-ordering semantics at the platform layer. These remain provider-defined.

- Any feature growth in this repo beyond the parent reference and the supporting plumbing. The repo is a vehicle for one upstream proposal and is intended to be deleted, not extended.

- A Marvin (or other provider) integration. Those live in their own repos and consume this integration as a runtime dependency.

## Dependencies

- Depends on Home Assistant exposing a todo platform with the dataclass-based item model and feature-flag-driven service surface that exists today. No minimum HA version is declared (see FR-011 and Assumptions); contract drift in HA core is treated as a user-side problem rather than a versioning constraint. Tracks `home-assistant/core` and the architecture discussion referenced in [README.md](../../README.md).
- Reference precedent: [home-assistant/architecture#1349](https://github.com/home-assistant/architecture/discussions/1349) (priority field) and [home-assistant/core#159912](https://github.com/home-assistant/core/pull/159912) (priority PR) — establishes the pattern this proposal mirrors.
- Reference precedent for the shadowing approach: [Olen/homeassistant-plant](https://github.com/Olen/homeassistant-plant).
