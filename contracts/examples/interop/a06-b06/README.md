# A06 → B06 interoperability sample

This directory contains the concrete MISSING finding requested by B06 for authoring REPAIR request, success and rejection examples.

## Fixed inputs

- Tested repository: `https://gitee.com/yuisawe/nju-devops-2026-a06.git`
- Tested commit: `f104b5bc7f4044a119d1b46aab5d64e70cf89de8`
- Project directory: `contracts/fixtures/missing-dependency`
- Finding: `main.o` is missing declared prerequisite `config.h`
- Provenance: `INSTRUCTOR_ORACLE`

The provenance is deliberately not `BUILDCHECKER`: the fixture is a human-labelled E2/E3 baseline, while the detector has not yet been implemented.

## Read the report

```sh
curl --fail --location \
  https://gitee.com/yuisawe/nju-devops-2026-a06/raw/e2-missing-report-v2/contracts/examples/interop/a06-b06/missing-report.json
```

Gitee serves raw JSON with the HTTP header `Content-Type: text/plain; charset=utf-8`; consumers must decode UTF-8 and parse the body as JSON. The tag in the URL is immutable by team policy. Version `v2` supersedes `v1`, which incorrectly expected an `application/json` response header.

B06 should reject a REPAIR request when:

- the finding type is changed to `REDUNDANT`;
- the request repository commit differs from the report commit;
- the request configuration differs from the report configuration;
- the referenced report cannot be read.

## B06 DRAFT → A06 FULL_CHECK

B06 `e2-draft-contract-v3` is the accepted DRAFT environment baseline. Its immutable GHCR image, configuration and argv commands are mapped into a concrete A06 request in `full-check-from-draft-v3.json`. The accepted tag, resource hashes, image manifest and layer descriptors are locked in `contracts/baselines/b06-draft-e2-contract-v3.json`.
