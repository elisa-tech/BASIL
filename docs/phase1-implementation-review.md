# Phase 1 native-root implementation review

This implementation addresses traceability roots (#342 and #343–#352) and versioned Safety Assertions (#353). The native application no longer reads or writes the retired component reference-document columns. Existing databases require the consolidated 2.0 migration.

## Capability and acceptance map

| Issue | Native implementation | Acceptance evidence |
| --- | --- | --- |
| #343 | Mapping tables, history tables, foreign-key attributes and stored discriminators use mapping_root. | Consolidated migration tests and old-source upgrade rehearsal. |
| #344 | Ordered, revision-selectable roots and persistent, versioned document snippets. | test_traceability_roots.py; SQL migration tests. |
| #345 | Root/snippet CRUD, existing-item search, revision listing, strict integer/revision validation, scoped authorization and duplicate-creation serialization. | test_phase1_native_contract.py; test_phase1_authorization.py; root/snippet tests. |
| #346 | Per-root sections, aggregate coverage, dynamic views, indirect mappings, source checking/repair, copies, HTML and SPDX root context. | test_phase1_multiroot_acceptance.py; upgrade rehearsal; browser suites. |
| #347 | Existing-item search, uploaded-file selection, latest/explicit revision dropdowns, filtering, order editing, guarded removal and source operations. | mapping_roots.cy.js; user_file_select.cy.js; specification_permissions.cy.js. |
| #348 | Standalone snippets, assignment with root/range prefill and independent root boundaries in the dynamic view. | Multi-root API tests and mapping_roots.cy.js. |
| #349 | Component POST/PUT reject retired reference-document fields. New components are rootless. | Native component contract tests. |
| #350 | Dashboard source inputs removed; checking/repair is available per root in Manage Roots. | Native component and root browser scenarios. |
| #351 | Transactional, repeatable postgres_2_0_0.sql; backfill and provenance archive; mapping/history renames; final source-column removal. | Isolated migration/rollback tests and an installation seeded with the original 1.8 source. |
| #352 | 2.0 version metadata, migration/rollback guidance, user documentation, deployment source preservation and CI documentation build. | Native-root guide, changelog, shell checks, deployment/browser checks and Sphinx build. |
| #353 | Versioned assertions, immutable revision associations, reuse, usage, history and deletion guards. | Existing assertion suite and the acceptance matrix below. |

Use the exact commit's CI results to determine execution status. This source map does not replace the workflow's test reports.

## Safety Assertion acceptance matrix

The assertion tables and association design are retained.

| Scenario | Test |
| --- | --- |
| Same assertion reused by multiple work items | test_same_assertion_can_be_reused_across_work_item_types |
| Different assertion revisions used by different work-item revisions | test_assertion_and_work_item_revisions_keep_independent_immutable_associations |
| Assertion changes after association | test_revision_links_remain_pinned_and_can_be_removed |
| Work item changes after association | Assertion/work-item revision matrix |
| Assertion deletion while associations exist | Pinned-link and reuse deletion guards |
| Unauthorized modifications | test_assertion_mutations_require_authentication_and_write_role |
| Component copy with existing assertions | test_component_copy_preserves_work_item_assertions_without_reasserting_component, for fork and new-version |

Unchanged shared work-item revisions retain their existing assertion associations when a component is copied. Component-level assertions remain attached to the original component revision. No new safety determination is inferred.

## Validation

The full pipeline checks Python/JavaScript lint, all PostgreSQL API tests, frontend type checking and configured unit tests, production builds, Apache deployment and isolated browser suites. The browser runner verifies that each assigned specification file executes once and reports missing, duplicate or unexpected execution.

The upgrade rehearsal seeds a separate database with the original BASIL source, creates revisioned engineering data, applies the consolidated migration twice, then verifies that data through the native ORM, completeness engine, HTML and SPDX exporter. It does not alter a maintained installation.

The configured Jest suite selects .test.ts files; the existing App .test.tsx suite is outside that configuration. Test totals and warnings belong to the workflow for the reviewed commit.

## Migration boundary

Stop old workers and back up the database and user files before upgrading. Prepare the matching native application, run the consolidated migration, then start the new workers. The migration runner checks that its application model no longer contains the retired column.

Column removal is the final transactional stage. Unassignable current mappings cause rollback with the old columns retained. Original source-URL history is preserved in traceability_migration_source_history as migration provenance. The native application does not use it as a compatibility fallback.

See [the native-root and upgrade guide](source/native_roots.rst) for rollout and rollback. Restoring the old application alone is insufficient after the table and column changes.

## Phase 2 interoperability boundary

Safety Assertions are native BASIL records. Root/snippet SPDX context is implemented; versioned Safety Assertion associations are not yet exchanged by that exporter. Evaluate supported APIs and SPDX against the railway example's required assertion revisions, determination provenance and evidence references.

Propose an external SRAC adapter only if required information remains unresolved after the agreed API/SPDX evaluation. Any adapter preserves existing determinations and does not make safety-relevance decisions. This implementation does not claim that the complete SRAC model is native to BASIL or that an upstream release has been published.
