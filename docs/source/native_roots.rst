Native traceability roots and Safety Assertions
===============================================

BASIL 2.0 creates software components without a reference-document field.
Open a component's mapping page and select **Manage Roots** before adding mappings.

Managing roots
--------------

Choose a work-item type and search existing items by title, description or ID.
Documents, Software Requirements, Test Specifications, Test Cases and
Justifications can be roots. For a new plain-text document, enter a URL or select
an uploaded file. Choose **Latest revision** or an explicit revision from the
history dropdown. Existing roots can be filtered, reordered,
repinned, or removed after their dependent mappings have been removed.

The root list displays source-load status, coverage and its weight in component
coverage. Document roots are weighted by text length; a non-document root has
unit weight. An unavailable root contributes a zero-covered unit.

A pinned work-item revision freezes the BASIL record and its URL, not an
externally hosted file's bytes. Use immutable commit URLs or separately versioned
artifacts when reproducible source content is required.

Snippets and views
------------------

**Manage snippets** creates independent section boundaries without requiring a
child work item. Select document text or enter its exact text and offset.
**Assign work item to snippet** opens the mapping form with that root and range
prefilled. Mapped snippets cannot be deleted until dependencies are removed.
Identical text and offsets in different roots remain independent.

Use the active-root selector to inspect one root or **All roots**. The dynamic
view renders each root with its own document, mappings and unassigned sections.
Component coverage remains the aggregate across all roots.

**Check source** analyzes only the selected document root. **Repair offsets**
moves a mapping or persistent snippet only when its unchanged text has one
unambiguous new location. Missing or ambiguous text requires manual review.
Repair requires component write permission and records the authorized editor.

Safety Assertions
-----------------

Create or reuse a Safety Assertion, then associate an explicit assertion revision
with an explicit engineering work-item revision. Revising either record does
not move the old association. Remove an association to replace it; linked
assertions cannot be deleted. Usage and history display the referenced revision.

When a component is copied, unchanged shared work-item revisions retain their
existing associations. Component-level assertions remain attached to the
original component revision. A copy does not create a new safety determination.

Interfaces and export
---------------------

Root and snippet CRUD use **/mapping/roots** and **/mapping/roots/snippets**.
Use **/mapping/roots/work-items** for existing-item search and **/work-items/history**
for revision choices. Root-aware views use **/mapping/root/specifications** and
**/mapping/root/dynamic-view**. Requests carry **api-id** and, for a selected
root, **root-id**. Specification check/repair require both **id** (component ID)
and **root-id**.

Component POST/PUT reject both spellings of the retired source field. Clients
must create the component, then add roots. Mapping table names and foreign-key
attributes use **mapping_root** in 2.0.

HTML lists roots and revision context. SPDX exports separate root files and
annotations; snippet ranges refer to their own root file. Review source
availability and range-match metadata before using exports as evidence.

These exports do not implement the complete SRAC representation. Evaluate the
supported API/SPDX context first; propose an external adapter only for remaining
interoperability gaps. An adapter preserves existing determinations.

Upgrading an existing PostgreSQL installation
---------------------------------------------

1. Back up the database and user files; rehearse on a restored copy.
2. Stop all old API workers and background writers.
3. Prepare the matching native 2.0 application source. Do not start it against
   the old schema, or remove columns while compatibility code is deployed.
4. Set the usual database environment variables and run::

       python deploy/migrate_2_0.py --database basil

5. Start the native application and verify roots, mappings, permissions,
   revisions, component copying and exports using the railway example.

The consolidated script runs in one transaction. It backfills document roots,
preserves existing roots and mapping ranges, updates current/history root IDs,
creates assertion tables, renames mapping tables and foreign-key columns, then
removes the retired component columns. Repeated execution is supported.

If mappings have no assignable source root, the upgrade fails and rolls back,
retaining the old columns. Correct the source under the old installation before
retrying. Original component source-URL history remains in
**traceability_migration_source_history** as migration provenance. The native
application does not use that archive as a fallback. Backfill does not invent
historical source snapshots or safety decisions.

**create_all** initializes fresh databases; it does not upgrade an existing
schema. To roll back a completed upgrade, restore the database, user files and
matching old application together. Old workers cannot use the renamed schema.

Validation and release
----------------------

CI covers PostgreSQL APIs, validation/authorization/concurrency cases, frontend
type checking and unit tests, production builds, isolated browser suites, Apache
deployment and an old-source installation upgrade rehearsal. Check results for
the exact commit before deployment. A development branch does not publish an
upstream release.
