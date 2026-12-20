===============
Railway example
===============

Introduction
============

.. warning::

   This is an experimental workflow proposal for discussion, not a guide
   to an implemented BASIL safety lifecycle. Only the capabilities listed
   as available below are supported today. The safety records and
   relationships in the scenario require further design and domain review.

This example explores a railway functional-safety workflow to identify
potential enhancements to BASIL.

The example is intentionally simple but demonstrates traceability across
multiple levels, from a system-level hazard down to ECU and software
requirements, test implementations, test runs, and supporting evidence.

All work items, results, and approvals below are illustrative. They do not
represent an implemented train protection system or a claim of safety
compliance.

This is a domain example for evaluating BASIL's general-purpose workflows.
It separates existing capabilities from candidate extensions and does not
prescribe a railway-specific data model. The example and any resulting
implementation proposals remain subject to maintainer and domain-expert
review.

System Context
==============

A railway system shall prevent train overrun beyond the permitted movement
authority.

The example focuses on the braking supervision function responsible for
ensuring safe train stopping behavior.

Reference Document and Hazard Origin
====================================

The reference document remains the anchor for BASIL traceability. For this
illustrative example, assume a system-definition document identified as
DOC-SYS-001, revision R1, with section 4.2 describing movement-authority
supervision, braking behavior, interfaces, and operating assumptions.

For this fictional project, safety-plan obligation OBL-001 states:
"Analyze the movement-authority supervision function, its interfaces, and
operating assumptions to identify hazardous outcomes and record the
analysis basis in SA-001 before allocating safety requirements."

OBL-001 motivates the analysis; it is not inferred from the assumed SIL.
A real project would record the applicable standard edition and clause or
project safety-plan section that creates this obligation. No such clause
is asserted by this example.

BASIL's existing reference-document snippets and Document work items can
preserve the safety-plan context and reference the external SA-001 report.
They do not provide a dedicated process-obligation or Hazard work-item
type, nor an enforced obligation-to-analysis relationship. OBL-001 is
therefore a narrative identifier here, not a Software Requirement: the
obligation describes an engineering activity rather than software behavior.

Hazard analysis examines those functions, interfaces, assumptions, and
potential failures. One identified unsafe outcome is HZ-001: the train
fails to stop before the end of movement authority. Hazard Analysis Report
SA-001 would record the analysis, its basis, and the proposed mitigation.
The document identifier, revision, section, and report are fictional
examples; this PR does not supply an actual system definition or analysis.

A proposed Hazard record should preserve the originating document
reference, its revision, a section or snippet locator, the analysis
reference, and the identification rationale. These are candidate provenance
attributes; their storage and connection to existing BASIL mappings need
agreement. A document revision change should remain visible when reviewing
the hazard's analysis basis.

A minimum integration to discuss is reference-document context associated
with a Hazard and a candidate Hazard-to-Requirement mapping, followed by
BASIL's existing requirement and test mappings. These candidate mappings
are not implemented by this documentation change.

System Hazard
=============

HZ-001: Train fails to stop before the end of movement authority.

Potential consequences include:

* Collision
* Derailment
* Injury to passengers and personnel

Assumptions of Use
==================

AU-001: Trackside signalling systems provide valid movement authority
information.

AU-002: Train braking equipment is maintained according to approved
maintenance procedures.

Both assumptions apply to SF-001 and its contribution to SG-001. AU-001
underpins the movement authority input used by ECU-SUP-001; AU-002 underpins
the braking performance assumed by ECU-SUP-001 and the braking response
commanded by ECU-BRAKE-001.

Safety Goal
===========

SG-001: Prevent train overrun through controlled braking intervention.

Safety Function
===============

SF-001: Train Braking Supervision.

This function continuously monitors train speed, available movement authority,
and braking performance to determine whether emergency braking intervention is
required.

Safety Standards and Integrity Level
====================================

Standards context for this example:

* EN 50126: Railway RAMS lifecycle.
* EN 50128: Software for railway control and protection systems (legacy
  software standards context).
* EN 50129: Safety-related electronic systems for signalling.

EN 50716:2023 supersedes EN 50128 and EN 50657; see the
`BS EN 50716:2023 foreword
<https://www.en-standard.eu/publicdoc/bs-en-50716-2023-preview-1.pdf>`_.
A real project must identify the applicable editions and transition basis.

Target Safety Integrity Level for SF-001:

* SIL 4, assumed for this illustrative example.

The target is not derived by the simplified hazard discussion here.
A project-specific risk assessment and safety integrity allocation would
be needed to justify it.

Electronic Control Units
========================

ECU-BRAKE-001: Braking Control Unit.

The Braking Control Unit issues emergency braking commands and contributes
to achievement of Safety Goal SG-001.

ECU-SUP-001: Speed Supervision Unit.

The Speed Supervision Unit monitors train speed, movement authority,
and braking margins to determine whether emergency braking intervention
is required.

System Requirement
==================

SR-001: The onboard control system shall trigger emergency braking when the
calculated stopping distance exceeds the available movement authority.

Allocated To:

* ECU-BRAKE-001 Braking Control Unit
* ECU-SUP-001 Speed Supervision Unit

ECU Requirements
================

ECU-SR-001: The Speed Supervision Unit shall calculate braking margins and
determine when emergency braking is required.

* Derived From: SR-001
* Allocated To: ECU-SUP-001

ECU-SR-002: The Braking Control Unit shall issue an emergency braking command
when the Speed Supervision Unit requests emergency braking because
braking-margin thresholds are exceeded.

* Derived From: SR-001
* Allocated To: ECU-BRAKE-001

These allocations illustrate multiple proposed ``AllocateTo`` values across
requirements. They describe a potential data-model extension rather than an
existing BASIL allocation field.

Software Requirements
=====================

SWR-001: The speed supervision software shall calculate braking margins
using train speed, braking performance, and available movement authority,
and request emergency braking when braking-margin thresholds are exceeded.

* Derived From: ECU-SR-001
* Allocated To: ECU-SUP-001 speed supervision software

SWR-002: The braking-control software shall issue an emergency braking
command in response to an emergency braking request from the speed
supervision software.

* Derived From: ECU-SR-002
* Allocated To: ECU-BRAKE-001 braking-control software

Software Test Cases
===================

STC-001: Verify braking-margin calculation under nominal operating conditions
against predefined expected margins, and verify emergency braking request
generation when the braking-margin threshold is exceeded.

* Verifies: SWR-001
* Proposed implementation reference: ``tests/test_speed_supervision.py``,
  ``test_braking_margin_and_intervention``

STC-002: Verify that the braking-control software issues an emergency braking
command when the speed supervision software requests intervention.

* Verifies: SWR-002
* Proposed implementation reference: ``tests/test_braking_control.py``,
  ``test_emergency_braking_command``

The implementation references are illustrative placeholders, not test files
supplied by this documentation change. In BASIL, a test case can link to
its implementation in a version-controlled repository.

Software Test Runs
==================

STR-001: Illustrative execution of STC-001. Example result: PASS.

STR-002: Illustrative execution of STC-002. Example result: PASS.

Each real run should identify the test implementation revision, software
revision, inputs, execution environment, expected and observed outputs, and
result log. No software tests have been executed for this example.

Verification Activity
=====================

TC-001: Verify emergency braking activation when stopping-distance calculations
indicate insufficient braking margin.

Test Evidence
=============

TR-001: Emergency braking test execution report.

In this example, TR-001 records the outcome of system verification TC-001.
Software run records STR-001 and STR-002 provide additional evidence for the
corresponding software requirements; they do not replace system verification.

Non-Test Evidence
=================

SA-001: Braking Hazard Analysis Report.

The proposed report would document the analysis of how emergency braking
requirements contribute to mitigation of HZ-001. It would provide non-test
evidence for review; no completed analysis or mitigation claim is supplied.

Additional examples of non-test evidence include:

* Safety assessments
* Independent reviews
* Checklists
* Certification records
* Safety case documents

Review and Approval
===================

The requirement, verification results, and supporting evidence are reviewed
before approval.

Example approval:

* Reviewer: Safety Assessor
* Status: Approved
* Rationale: Requirement adequately mitigates the identified hazard.

Traceability Relationships
==========================

The following existing BASIL mapping patterns provide the foundation:

::

   Reference-document section / snippet
       -> Software Requirement
           -> Software Requirement
           -> Test Specification
               -> Test Case
           -> Test Case

Test cases can reference repository implementations, and test runs record
execution results. The paths above are supported patterns, not a requirement
to use every intermediate item. They do not imply arbitrary mappings
between every work-item type.

For this example, the initial Hazard integration remains a proposal:

::

   Reference document DOC-SYS-001, revision R1, section 4.2
       ... hazard-analysis context recorded in SA-001 ...
       Hazard HZ-001
           -- candidate Hazard-to-Requirement mapping -->
       Requirement SR-001
           ... continue through existing requirement / test mappings ...

Dotted steps describe the illustrative origin workflow. The candidate
Hazard mapping requires community agreement; the reference document
continues to anchor traceability.

The broader safety workflow below describes proposed domain semantics.
It is not a statement that all these work-item types, mappings, or
traceability roots are currently supported:

::

   Hazard HZ-001
       -> Safety Goal SG-001
           -> Safety Function SF-001
               -> System Requirement SR-001
                   -> ECU-SR-001 (ECU-SUP-001)
                       -> SWR-001 -> STC-001 -> implementation -> STR-001
                   -> ECU-SR-002 (ECU-BRAKE-001)
                       -> SWR-002 -> STC-002 -> implementation -> STR-002

   AU-001, AU-002: constrain SF-001 and its operating / braking assumptions
   TC-001: system verification of SR-001 and SF-001; produces TR-001
   SA-001: hazard-analysis basis and supporting non-test evidence
   TR-001, STR-001, STR-002, SA-001: evidence considered during review

The arrows summarize derivation, contribution, allocation, or verification
as described in the individual sections; they are not a proposed universal
relationship type. Hazard analysis and test evidence have separate origins.
An approval decision would identify the reviewed revisions and evidence,
rather than being inferred from their presence or from an editor's identity.

Current BASIL Support
=====================

The available capabilities are described in :doc:`work_items`,
:doc:`test_run`, and :doc:`traceability_export`. This table distinguishes
them from the candidate extensions used in the scenario.

.. list-table:: Available capabilities and proposed extensions
   :header-rows: 1
   :widths: 20 40 40

   * - Area
     - Available in BASIL
     - Proposed extension
   * - Source context
     - Work-item mappings to specification or source snippets
     - Hazard provenance and its connection to source context
   * - Requirements
     - Software Requirements and supported requirement/test mappings
     - Explicit ECU/component allocation metadata
   * - Testing
     - Test Specifications, Test Cases with repository implementation
       references, and Test Runs
     - Reuse in this illustrative safety workflow
   * - Non-test evidence
     - Document work items referencing external artifacts
     - Structured safety-evidence classification and typing
   * - Review
     - Work-item statuses, including IN REVIEW and APPROVED, and comments
     - Authority-based approvals and structured approval rationale
   * - Safety concepts
     - No dedicated types for the safety concepts in this example
     - Hazard, Safety Goal, Safety Function, and Assumption of Use types
   * - Model and traceability
     - Reference-document context and supported work-item mappings
     - Configurable types and attributes; work items as roots deferred

Setting APPROVED is an existing status operation. It does not establish
an independent safety assessment or an authority-based approval decision.
Document work items can already reference SA-001; a dedicated safety
evidence type is a separate proposal.

Generic Work-Item Option and Delivery Scope
===========================================

One implementation option under investigation is a shared work-item
record with a configurable type and validated type-specific or
user-defined attributes. A type definition could describe fields,
validation, domain scope, and schema version. Record revisions should
preserve the applicable schema and attribute values so that historical
meaning is retained.

Source provenance and optional safety-relevance assertions could use
structured attribute groups. An assertion would identify its
classification, rationale, asserted-by identity, target revision, and
review or approval reference where applicable. These record explicit
source decisions; the model does not assign safety relevance or establish
approval merely because a field is populated.

Domain-specific fields should apply only to the relevant type or use case.
For example, this railway scenario starts with operating context. A space
scenario could start with mission objectives and system / operational
context before hazard analysis. These are illustrative workflows; the
appropriate reference documents and fields require domain review.

The generic model is not an agreed implementation or a commitment to a
single database table. Compatibility with existing services, mappings,
revision history, storage, and indexing must be assessed, including
performance at representative data volumes. Implementation belongs in
separate issues and PRs.

Hazards are the initial safety-work-item increment to investigate.
The minimum reference-document / Hazard / Requirement integration should
be agreed before implementation. Priorities for the other enhancements
remain open for community review. General relationship redesign and work
items as traceability roots are deferred; this example does not introduce
either change.

Potential Enhancements
======================

This example highlights several potential areas for future enhancement:

* Hazards as first-class work items
* Safety Goals as first-class work items
* Safety Functions as first-class work items
* Assumptions of Use as first-class work items
* Explicit requirement allocation to ECUs and software components
* Safety-standard and target-integrity-level metadata
* Work items as traceability roots (deferred)
* Structured classification of non-test evidence referenced by Documents
* Evidence classification and typing
* Authority-based approval permissions
* Approval rationale capture

Expected Benefits
=================

This workflow example is intended to demonstrate how safety-related
information can be traced across hazards, safety goals, requirements,
verification activities, evidence, reviews, and approvals.

Potential benefits include:

* Reduced effort required to collect and correlate safety-related
  information across engineering, verification, and assurance activities.

* Improved visibility of relationships between hazards, requirements,
  verification results, evidence artifacts, and approval decisions.

* Support for software impact analysis and change assessment when
  software components, vulnerabilities, requirements, evidence, or
  safety-relevant decisions change.

* Improved traceability to support regulatory and compliance activities,
  including Cyber Resilience Act (CRA) related software assurance,
  vulnerability impact assessment, and traceability needs.

* Increased interoperability between tools by enabling exchange of
  safety-assurance context while leveraging information that already
  exists within the engineering lifecycle.

These benefits are hypotheses for evaluation. This documentation example
contains no measured productivity results or validated time-saving estimate.

Relationship to Functional Safety Workflows
===========================================

Although this example is based on a railway scenario, similar concepts may
apply to other safety-critical domains including aerospace, automotive,
industrial automation, medical systems, and other functional-safety
environments.

The objective is to demonstrate how safety-related artifacts can be traced
through requirements, verification activities, evidence, reviews, and
approvals while identifying potential opportunities for future BASIL
enhancements.

The workflow may also serve as a basis for interoperability experiments
with Safety Relevance Assertion Capability (SRAC). Such experiments should
preserve source identity, revision context, explicit assertions, and
coverage gaps. They do not establish verified SRAC interoperability or
automatically determine safety relevance. Any export mapping for proposed
work-item types or relationships requires separate agreement and validation.


Author
======

Devashri Datta

Initial contribution developed as part of the BASIL railway safety
workflow analysis and traceability enhancement discussions.
