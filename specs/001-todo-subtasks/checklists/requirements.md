# Specification Quality Checklist: Todo Item Sub-tasks

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-04-25
**Feature**: [spec.md](../spec.md)

## Content Quality

- [x] No implementation details (languages, frameworks, APIs)
- [x] Focused on user value and business needs
- [x] Written for non-technical stakeholders
- [x] All mandatory sections completed

## Requirement Completeness

- [x] No [NEEDS CLARIFICATION] markers remain
- [x] Requirements are testable and unambiguous
- [x] Success criteria are measurable
- [x] Success criteria are technology-agnostic (no implementation details)
- [x] All acceptance scenarios are defined
- [x] Edge cases are identified
- [x] Scope is clearly bounded
- [x] Dependencies and assumptions identified

## Feature Readiness

- [x] All functional requirements have clear acceptance criteria
- [x] User scenarios cover primary flows
- [x] Feature meets measurable outcomes defined in Success Criteria
- [x] No implementation details leak into specification

## Notes

- The spec is authored to stand on its own against the [README.md](../../../README.md) at the repo root. Capability-and-contract language is used throughout: parent references, feature-flag gating, and validation invariants are described behaviorally without naming files, classes, attribute spellings, or HA-internal types. Implementation-level naming returns at the planning phase.
- "Parent reference" is used as the platform-neutral term for what the underlying proposal calls `parent_uid`. The mapping is intentional — the spec stays renaming-tolerant while the proposal carries the concrete name.
- The original speckit template scaffolding was removed before this spec was authored. The spec follows the standard speckit structure (User Scenarios, Requirements, Success Criteria, Assumptions, Out of Scope, Dependencies) without depending on the generated template files.
- A `/speckit-clarify` session on 2026-04-25 resolved three previously-Partial categories (Interaction & UX Flow, Integration & External Dependencies, Non-Functional Quality Attributes) — see the spec's Clarifications section. Clarification answers are now reflected in FR-009 / FR-010 / FR-011, acceptance scenario 6, and the Assumptions / Dependencies sections.

## Test Coverage Map (post-implementation, 2026-04-25)

Every functional requirement and acceptance scenario is covered by an automated test or a named manual step.

| Spec item | Test file(s) | Notes |
|---|---|---|
| FR-001 (parent_uid field on TodoItem) | test_validation.py, test_backward_compat.py | Field present and round-trips correctly |
| FR-002 (SET_PARENT_ON_ITEM feature flag) | test_validation.py, test_provider_neutrality.py | Flag gates the field; absence rejects |
| FR-003 (services accept parent_uid) | test_validation.py | add_item + update_item, both branches |
| FR-004 (existence + cycle invariants) | test_existence.py, test_cycle_detection.py | Existence check, self-parent, 2/3-step cycles, safety bound |
| FR-005 (no platform depth limit) | test_platform_non_action.py | Depth 5 and 10 accepted |
| FR-006 (no platform cascade/completion semantics) | test_completion_isolation.py, test_platform_non_action.py | Single-update dispatch; children not touched on delete |
| FR-007 (items without parent_uid unchanged) | test_backward_compat.py, test_provider_neutrality.py | Full round-trip equivalence to stock HA |
| FR-008 (custom-component install/remove) | T001, T002 (manifest setup) | Verified structurally; T031 manual smoke |
| FR-009 (no UI surface) | test_no_ui_surface.py | config_flow absent from manifest and disk |
| FR-010 (self-deactivation on native support) | test_native_detection.py | False on stock HA; True on patched source; setup refuses + Repairs issue |
| FR-011 (no homeassistant minimum) | test_no_version_pin.py | Manifest key absent |
| Acceptance scenario 1 (round-trip) | test_validation.py | add_item + update_item with parent_uid |
| Acceptance scenario 2 (completion isolation) | test_completion_isolation.py | Parent and sibling untouched |
| Acceptance scenario 3 (flag absent rejects) | test_validation.py, test_provider_neutrality.py | ServiceValidationError raised |
| Acceptance scenario 4 (parent not found) | test_existence.py | HomeAssistantError with parent_not_found key |
| Acceptance scenario 5 (existing providers unchanged) | test_backward_compat.py, test_provider_neutrality.py | Full CRUD round-trip unchanged |
| Acceptance scenario 6 (native-support deactivation) | test_native_detection.py | setup returns False + Repairs issue created |
| SC-001 (CRUD across restart) | test_validation.py + T031 manual smoke | Unit + live |
| SC-002 (existing providers continue) | test_provider_neutrality.py + T031 | Unit + live |
| SC-003 (Marvin can develop against this) | Unblocked after Phase 1-4 completion | No dedicated test |
| SC-004 (50-80-line delta) | Tracked in implementation — delta is ~70 lines | Verified at PR-prep |
| SC-005 (clean uninstall) | T031 manual smoke + quickstart.md Cleanup section | No automated test |
