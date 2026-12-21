<p align="center">
  <img src="app/src/app/bgimages/basil_black.svg" alt="BASIL | The FuSa Spice" height="85">
</p>

[![Release](https://img.shields.io/badge/release-latest-blue?style=flat&logo=github)](https://github.com/elisa-tech/BASIL/releases) [![Documentation](https://img.shields.io/badge/docs-read-blue?style=flat&logo=readthedocs)](https://basil-the-fusa-spice.readthedocs.io/) [![Discord](https://img.shields.io/badge/discord-join-%235865F2?style=flat&logo=discord&logoColor=white)](https://discord.gg/2sCQSTZHTW) [![YouTube](https://img.shields.io/badge/youtube-watch-%23FF0000?style=flat&logo=youtube&logoColor=white)](https://www.youtube.com/@basil-the-fusa-spice/videos) [![ELISA Tech](https://img.shields.io/badge/ELISA-website-%23000000?style=flat)](https://elisa.tech) [![ELISA Online Public Instance](https://img.shields.io/badge/ELISA-BASIL%20Instance-brightgreen?style=flat)](http://elisa-builder-00.iol.unh.edu:9056/)

A tool developed to manage software related work items, design their traceability towards specifications and source code and ensure completeness of analysis.

It comes with a web user interface to provide a simplified view of work item relationships and with a REST api to simplify the integration in other toolchains.

## What is it for?

With BASIL you can decompose a Software Component Specification (or source code directly) in snippets and assign to each one a set of desired work items.

BASIL will help you on identifying gaps and on tracking progress.

## Differentiating Factors

- Web User Interface
- HTTP REST Api (to simplify integration in automated workflows)
- User management
- Granular user permissions (e.g restrict access to critical info or provide read account to an assessor)
- Manage multiple work items in the same place (see **Supported Work Items**)
- Reuse work items across software components and libraries
- Work items history and lifecycle (keep track of any changes and support work items states like new, in progress, in review, ...)
- Test Infratructure (To run your test and track results in the same place where you define requirements)
- Support multiple test environment (Container, Virtual Machines, Physical Hardwares)
- Trace tests executed on external test infrastructures (GitlabCI, Github Actions, Testing Farm, KernelCI)
- Collaboration (comments, user mentions, notifications, todo)
- Clarifies gaps (each relationship support a percentage of completeness)
- Impact analysis of specification changes and automatic fix of warnings
- Parallelize teams work (supporting multiple mapping views)
- Export traceability matrix in SPDX Model 3, HTML and PDF
- Import Software Requirements from multiple sources: SPDX Model3 json, yaml, json, csv, xlsx
- Import Test Cases from remote test repositories (via tmt)
- In-app AI suggestions for work item design using openai API

## Supported Work Items

- Software Requirements
- Test Specifications
- Test Cases
- Test Runs
- Test Run Configurations
- Justifications
- Documents

## Test Infrastructure

BASIL comes with its own test infrastructure that allow users to run any kind of test case (written in any programming language)
against different kind of test environment, such as containers, virtual machines, physical hardwares.
That is possible thanks to a Test Management Tool (**tmt**), a python project that is using metadata files (**fmf** format) to describe test cases, test plans and user stories.
The metadata file is the abstraction layer BASIL needs to run any kind of test case.
**tmt** is also able to provision different kind of test environment, as the one above listed.

## Trace test executed on external infrastructures

BASIL is also able to trace test cases executed on external test infrastructure such as

- KernelCI
- Testing Farm
- github actions
- gitlab CI
- LAVA (Linaro Automated Validation Architecture)

to test cases.

## DESIGN SBOM

BASIL supports the export of DESIGN SBOM based on SPDX Model 3 in JSON format.
It also supports the import of Software Requirements from SBOM exported from BASIL.

## How to run it

BASIL consists of 2 sub projects

- API - Python Flask backend
- APP - React Patternfly frontend

To run those applications, you can follow instructions provided into the [documentation](https://basil-the-fusa-spice.readthedocs.io/en/latest/how_to_run_it.html).

## Documentation

BASIL The FuSa Spice documentation is available [here](https://basil-the-fusa-spice.readthedocs.io/)

## Links

- [ELISA BASIL Instance](http://elisa-builder-00.iol.unh.edu:9056/)
- [ELISA Webinar: Introducing Basil](https://elisa.tech/blog/2023/10/04/introducing-basil-video/)
- [Critical Software Summit - Seattle 2024](https://www.youtube.com/watch?v=1xmcpco14nE)
- [Critical Software Summit - Wien 2024](https://www.youtube.com/watch?v=dTXGpzM6eYw&pp=ygUVc3VtbWl0IHNvZnR3YXJlIGJhc2ls)
- [Linux Plumbers - Wien 2024](https://www.youtube.com/watch?v=3QuEXTafxT0&pp=ygUZbGludXggcGx1bWJlcnMgMjAyNCBiYXNpbA%3D%3D)
- [ELISA Workshop - NASA Goddard 2024](https://directory.elisa.tech/workshops/index.html#december-2024-maryland)
- [FOSDEM - Brussels 2025](https://fosdem.org/2025/schedule/event/fosdem-2025-4798-basil-an-open-source-tool-that-supports-requirements-traceability-with-design-sbom/)
- [Open Source Summit - Amsterdam 2025](https://www.youtube.com/watch?v=17ftITXJjGI)
- [ELISA Workshop - Volvo Cars Lund 2025](https://www.youtube.com/watch?v=BUJfYmMYQf8)
- [Youtube - BASIL The Fusa Spice](https://www.youtube.com/@basil-the-fusa-spice/videos)
- [Discord](https://discord.gg/2sCQSTZHTW)
- [ELISA Blog](https://elisa.tech/blog/)
- [tmt - github](https://github.com/teemtee/tmt)
- [tmt - documentation](https://tmt.readthedocs.io/en/stable/)

## BASIL 2.0 upgrade

Components now use configurable traceability roots. Existing PostgreSQL installations require the consolidated migration after old workers stop and the native application code is prepared. See [native roots, Safety Assertions and upgrade instructions](docs/source/native_roots.rst).
