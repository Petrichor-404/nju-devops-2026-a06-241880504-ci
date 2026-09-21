# E2 BuildChecker Contract Design

## Purpose and scope

A06 needs a reviewable E2 contract for the `FULL_CHECK` job. A caller must be able to identify the exact repository version and build conditions, submit one full dependency check, distinguish completed detection from execution failure, and consume the graphs and MD/RD report. This work defines files and examples; it does not implement build tracing, run a real project build, or deploy an HTTP service.

The contract starts from `feat/common-contract` at `cf0fe7d`. It follows the E2 slides and the BuildChecker paper: trace one clean build to obtain actual file dependencies, obtain declared dependencies from GNU Make's database, and compare project-local dependencies per target. The paper's detection procedure motivates the fields; this E2 branch does not claim to reproduce the paper's experimental results.

## Deliverables

- `contracts/schemas/full-check.schema.json`: `FULL_CHECK` request and Job response shapes, referring to common definitions.
- `contracts/schemas/error-report.schema.json`: standalone report containing BuildChecker findings and their evidence.
- `contracts/examples/full-check/`: valid request, accepted Job, successful Job, failed Job, invalid request, graph and report examples, plus a short index explaining expected validity.
- `docs/BUILDCHECKER_CONTRACT.md`: field meanings, method boundary, success/failure semantics, graph format and example walkthrough.
- `docs/DRAFT_TO_BUILDCHECKER.md`: proposed DRAFT handoff, with unresolved B06 decisions identified explicitly.

No edits to `common.schema.json`, `openapi.yaml`, `scripts/validate.py`, other team members' files, or personal contribution records belong to this slice. Integrating this schema into the shared OpenAPI and validator is the common-contract owner's next step.

## Request and handoff

The request reuses common `schema_version`, `trace_id`, `idempotency_key`, and `job_type`. The specialized schema fixes `job_type` to `FULL_CHECK`. Its `input` requires:

- `repository`: URL, full 40-character commit SHA, and optional subdirectory identifying the project root.
- `runtime_environment`: `configuration_id`, OS, architecture, and a usable image reference. The immutable image digest is optional until B06 confirms its output.
- `build`: explicit `clean` and `build` commands, using argument arrays and working directories from the common command definition.
- `execution_policy`: timeout and optional resource/network limits.

The DRAFT handoff is a proposed mapping from B06's container image, build logs, repository commit and configuration to these fields. The exact image reference and artifact retrieval protocol remain pending B06 review. A caller can still construct a valid request from an independently prepared image for contract testing.

## Job result and artifacts

The accepted response is a `QUEUED` Job with a server-generated `job_id`. A successful Job has `status: SUCCEEDED`, an `output` containing `ACTUAL_GRAPH`, `DECLARED_GRAPH`, and `ERROR_REPORT` Artifact references, and counts of MISSING and REDUNDANT findings. An optional `BUILD_LOG` reference may accompany it. Empty findings are a successful clean result.

Graph files are JSON artifacts. Each records schema version, graph kind, repository commit, configuration ID, producer Job ID, and an array of target/dependency edges using project-relative normalized paths. The actual graph records dependencies observed during execution; the declared graph records dependencies derived from GNU Make's database. The graph format will be documented and represented by examples in this branch; a reusable graph schema can be negotiated with the EChecker owner during integration.

Artifact references must include `producer_job_id`, `repository_commit`, and `configuration_id`. The report and graph metadata must agree with the request and producing Job. JSON Schema enforces field presence and local shapes; cross-document equality is an integration validation rule, not something this branch pretends JSON Schema can prove.

## Findings and failure

The standalone error report records the checked commit, configuration, producer Job, and an array of findings. Each finding uses the common `finding` structure, with detector fixed to `BUILDCHECKER`, type MISSING or REDUNDANT, target, dependency, and at least one piece of evidence. Evidence may point to file access or Make declaration details and an artifact. The report describes detected dependency errors, not a failed tool run.

If the build environment is unavailable, a command fails, tracing/analysis fails, or the task times out, the Job uses `FAILED` or `TIMED_OUT` and a common structured `error`. It does not present an incomplete report as a successful result. The full-check-specific schema requires the successful output only for `SUCCEEDED`.

Only project-local dependencies are candidates for MD/RD findings. External system headers and libraries are excluded as in the BuildChecker paper. This is a semantic rule explained in the documentation; the E2 schema cannot verify a future tracer's file classification.

## Validation and acceptance

The branch includes examples that demonstrate:

1. A valid request is accepted as a queued Job.
2. A successful Job with a MISSING finding remains `SUCCEEDED` and exposes three required Artifact references.
3. A failed build is represented by a system error, not by a MISSING finding.
4. A wrong `job_type` or missing complete commit is rejected.
5. Graph and report examples identify the same commit, configuration and producer Job as the successful Job.

Schema structure and examples will be checked with a Draft 2020-12 JSON Schema validator. If a validator is not already installed, the branch will include an exact reproducible validation command and dependency declaration rather than claiming unrun validation. Documentation and samples will be reviewed against the E2 slides and the BuildChecker paper. No real detector performance or correctness claim follows from contract validation.

## Collaboration and authorship

This branch is isolated from the current `feat/common-contract` checkout. The current checkout's uncommitted `.gitignore` change is not copied. Git commits use the actual configured author; no commit will be attributed to another person. B06 handoff decisions and the BuildChecker owner's personal contribution record require those participants' own review and actions.
