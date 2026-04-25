# hass-todo-subtasks

A Home Assistant custom integration that shadows the built-in `todo` component to add an optional **parent reference** to to-do items, enabling parent-child relationships between items in the same list.

> **Status:** Personal use / prototype. This integration is a working preview of a proposed upstream change to Home Assistant core. It is intended to become redundant — and be deleted — once the upstream change lands.

## What it adds

| Element | Effect |
|---|---|
| Optional parent reference on each todo item | An item can declare another item in the same list as its parent. Items without a parent behave identically to today's items. |
| New feature flag on todo entities | Provider integrations opt in by declaring the flag; integrations that don't declare it reject the new field at the service layer with the standard "feature not supported" error. |
| Extended `todo.add_item` and `todo.update_item` services | Both services accept an optional parent reference, gated by the feature flag above. |

The platform-level rules are deliberately small:

- A parent reference is either absent or the identifier of an item in the same list.
- The referenced parent must exist at the time of the call.
- An item cannot be its own ancestor (no cycles).

Everything else — depth limits, what happens to children when a parent is deleted, whether completing a parent affects children, sibling ordering — is delegated to the provider integration. Backends vary widely (Todoist caps depth at 4, Microsoft / Google / Marvin at 1, CalDAV is unbounded), and the platform doesn't try to express that matrix.

## Why this exists

Every major task system the HA todo platform talks to (Todoist, Apple Reminders, CalDAV, Microsoft To Do, Google Tasks, Amazing Marvin) supports sub-tasks in some form, but the platform's item model has no parent-child concept. Provider integrations either round-trip the relationship through ad-hoc workarounds or lose the structure on entry.

This repo serves two purposes:

1. **Unblock real work.** A provider integration (an Amazing Marvin integration is the first consumer) can use the parent reference today, without waiting for the upstream change.
2. **Prototype an upstream proposal.** The diff in this repo is the same diff intended to be submitted to `home-assistant/core` once the corresponding architecture discussion is approved.

## Installation

> **Warning:** This integration **replaces** the built-in `todo` component while installed. Existing to-do providers (Todoist, CalDAV, Local To-do, etc.) continue to work — they declare `todo` as a platform and register against whichever component currently owns the domain — but the platform itself is being substituted. Uninstall to revert to stock behaviour.

### HACS (custom repository)

1. HACS → ⋮ → Custom repositories → add this repo with category **Integration**
2. Install **Todo (with sub-tasks)**
3. Restart Home Assistant

### Manual

1. Copy `custom_components/todo/` from this repo into your `<config>/custom_components/`
2. Restart Home Assistant

There is no UI step. The integration shadows the core `todo` component automatically when its files are present in `custom_components/`. There is no config flow, diagnostics panel, or settings entry — confirmation that the shadow is active is via Home Assistant logs at startup and the presence of the integration directory.

### Home Assistant version

The integration declares **no minimum Home Assistant version** in its manifest. It loads on any HA release that exposes a todo platform. If a future HA release changes the todo platform's internals in a way the shadow does not expect, you are responsible for diagnosing and uninstalling. This is a deliberate tradeoff in favour of keeping the prototype's surface minimal.

### What happens once the upstream change lands

When you upgrade Home Assistant to a release whose core `todo` platform supports a parent reference natively, the integration detects this at startup, declines to shadow the core component, lets core load in its place, and emits a **Repairs notification** telling you the integration can be removed. Your existing items and provider data are unaffected.

## Use cases

**Primary:** companion to a forthcoming `hass-marvin` integration that uses the parent reference to model Marvin's task-with-checklist structure as parent-child to-do items. This enables sensor-driven automations that complete individual sub-items (e.g. a vibration sensor on a medication basket marks "take meds" complete inside a "Morning routine" parent).

**Incidental:** any provider integration that wants to surface sub-item hierarchy can opt in by declaring the feature flag and populating the parent reference on returned items. No coordination with this repo is required — providers just need to be running on an HA instance that has the field, which currently means having this shadow installed.

## Design rationale (short version)

- **Item-level, not list-level.** The relationship is between two items in the same list, not between two lists. Nested *lists* is a separate, more invasive feature; nested *items* is an additional optional field on an existing dataclass.
- **Optional and nullable.** Absent parent reference means top-level item, which is what every existing item already implicitly is. Strictly backward-compatible.
- **Providers self-police semantics.** Backends differ in depth limits, deletion cascade, completion propagation, and ordering. The platform does not try to unify these — providers enforce their own rules.
- **No platform-level depth limit.** Adding a `max_subtask_depth` attribute would be new platform machinery, breaking the "no new machinery required" property that the proposal leans on. Reconsider as a follow-up only if multiple providers end up duplicating equivalent depth-validation code.

For the formal feature specification — including the full requirements list, acceptance scenarios, and clarification log — see [specs/001-todo-subtasks/spec.md](specs/001-todo-subtasks/spec.md).

## Roadmap

This repo is a vehicle for **one** upstream proposal. The intended lifecycle is:

1. File an architecture discussion in `home-assistant/architecture` proposing the field, mirroring the structure of [discussion #1349](https://github.com/home-assistant/architecture/discussions/1349) (priority field).
2. Run this integration locally alongside the Marvin consumer integration while the discussion progresses.
3. Open a PR against `home-assistant/core` once the architecture discussion is approved. The diff already exists — it is this repo's patch.
4. Delete this repo once the change lands. Consumers using runtime feature detection silently fall into the "supported" branch on stock HA; no migration required.

PRs are welcome, but the goal is upstream landing, not feature growth in this repo. Anything beyond the parent reference and the supporting plumbing is out of scope here and belongs in either the upstream proposal or a downstream provider integration.

## References

| Resource | Why |
|---|---|
| [home-assistant/architecture#1349](https://github.com/home-assistant/architecture/discussions/1349) | Priority field discussion — direct precedent and template for this proposal |
| [home-assistant/core#159912](https://github.com/home-assistant/core/pull/159912) | Priority PR (closed stale) — model for the diff shape |
| [HA developer docs: To-do list entity](https://developers.home-assistant.io/docs/core/entity/todo/) | Authoritative reference for the entity interface |
| [RFC 5545 §3.8.4.5](https://datatracker.ietf.org/doc/html/rfc5545#section-3.8.4.5) | `RELATED-TO;RELTYPE=PARENT` — iCal precedent for parent references on VTODO |
| [Olen/homeassistant-plant](https://github.com/Olen/homeassistant-plant) | Reference implementation of the custom-component-shadowing pattern |
