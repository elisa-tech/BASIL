Case Study: Railway Safety Workflow
===================================

Introduction
============

This example illustrates how BASIL can be used to support a railway
functional-safety workflow and identify potential enhancement areas.

The example is intentionally simple but demonstrates traceability across
multiple levels, from a system-level hazard down to ECU and software
requirements, test implementations, test runs, and supporting evidence.

All work items, results, and approvals below are illustrative. They do not
represent an implemented train protection system or a claim of safety
compliance.

System Context
==============

A railway system shall prevent train overrun beyond the permitted movement
authority.

The example focuses on the braking supervision function responsible for
ensuring safe train stopping behavior.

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

This analysis demonstrates that emergency braking requirements contribute to
mitigation of Hazard HZ-001 and provides supporting safety evidence independent
of test execution results.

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

Expected relationships are shown below. Arrows summarize traceability;
the explicit derivation, allocation, and verification links above identify
the individual requirement and software test paths. Assumptions constrain
the safety argument rather than replacing its hazard root.

::

   System Hazard HZ-001       Assumptions of Use AU-001, AU-002
           |                              |
           +------------------------------+
           |
           v
   Safety Goal SG-001
           |
           v
   Safety Function SF-001
           |
           v
   System Requirement SR-001
           |
           v
   ECU Requirements ECU-SR-001, ECU-SR-002
           |
           v
   Software Requirements SWR-001, SWR-002
           |
           v
   Software Test Cases STC-001, STC-002
           |
           v
   Test Implementations (proposed repository references)
           |
           v
   Software Test Runs STR-001, STR-002
           |
           v
   Test Evidence (software run logs and system Test Report TR-001)
           |
           v
   Hazard Analysis SA-001
           |
           v
   Approval

System Test Case TC-001 verifies SR-001 and SF-001 and produces TR-001.
Hazard Analysis SA-001 supports mitigation of HZ-001 independently of test
execution; its position in the diagram groups the evidence reviewed for
approval rather than implying that test results produce the hazard analysis.

Current BASIL Support
=====================

BASIL already provides:

* Requirements management
* Test specifications and test cases
* Test execution and test results
* Reviews and comments
* Status and lifecycle management
* Traceability relationships
* Export capabilities

Potential Enhancements
======================

This example highlights several potential areas for future enhancement:

* Hazards as first-class work items
* Safety Goals as first-class work items
* Safety Functions as first-class work items
* Assumptions of Use as first-class work items
* Explicit requirement allocation to ECUs and software components
* Safety-standard and target-integrity-level metadata
* Work items as traceability roots
* Support for non-test evidence artifacts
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

For representative safety-impact analysis activities, the use of
structured traceability could potentially reduce manual information
collection and correlation efforts from multiple days to a matter of
hours, depending on project size, available evidence, and automation.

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

The workflow may also serve as a basis for interoperability experiments and
exchange formats such as Safety Relevance Assertion Capability (SRAC). In
such scenarios, hazards, safety goals, requirements, evidence, reviews, and
approval relationships maintained within BASIL could be represented in an
external safety-context exchange format while preserving existing BASIL
traceability information.


Author
======

Devashri Datta

Initial contribution developed as part of the BASIL railway safety
workflow analysis and traceability enhancement discussions.
