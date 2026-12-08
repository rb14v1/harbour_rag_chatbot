# Accepted dependency risks

This file lists known CRITICAL/HIGH CVEs in dependencies that we have **not** fixed yet, with the reason and a review date.
CRITICAL/HIGH CVEs that have a fixed version must be fixed by pinning to the patched version (see `requirements.txt`,
`project_root_directory/ui-chatbot-qa/package.json` `overrides`, `Dockerfile` and `docker-compose.yml`). They do not go here.

Last reviewed: 2026-12-08 — next review due: 2027-03-08 (every quarter, and whenever a dependency scan reports something new).

## Remediated in this change

| Package | Was | Now | CVEs |
|---|---|---|---|
| Django | 5.0.14 (EOL series) | `>=5.2.9,<5.3` (LTS) | CVE-2025-64459 (critical), CVE-2025-57833 (high), CVE-2025-13372 |
| langchain-community | 0.2.19 | `>=0.3.27,<0.4` | CVE-2025-6984 (XXE) |
| langchain-text-splitters | 0.2.4 | `>=0.3.9,<0.4` | CVE-2025-6985 (XXE) |
| langchain-core | transitive 0.2.x | `>=0.3.81,<1.0.0` | CVE-2025-68664 (serialization injection) |
| langchain / langchain-huggingface / langchain_postgres / langgraph | 0.2.x / 0.0.x | 0.3.x-compatible lines | moved so they work with the patched langchain-core / community |
| chromadb | 0.5.23 | `>=0.6.3,<0.7` | moved to the latest 0.x line that langchain-community supports |
| npm transitive (cross-spawn, websocket-driver, serialize-javascript, nth-check, postcss) | locked vulnerable versions | forced to patched ranges via `overrides` | see `npm audit` |
| Base images | `python:3-slim`, `ollama/ollama`, `pgvector/pgvector:pg16`, `rclone/rclone:latest` | pinned version tags | image drift / unreviewed upgrades |

## Accepted risks (open)

| ID | Package / version | Severity | Fix available? | Justification | Owner | Review by |
|---|---|---|---|---|---|---|
| CVE-2025-64439 | langgraph-checkpoint 2.x (pulled in by langgraph 0.2.x) | HIGH | Only in langgraph-checkpoint 3.0, which needs langgraph 1.x. That is a breaking API change for the agent code. | The bug is in deserializing checkpoint data that has already been saved. Exposure is limited because checkpoint storage is not reachable by untrusted users. Tracked as a planned upgrade to langgraph 1.x. | App team | 2027-01-31 |
| svgo 1.x (build-time only) | svgo 1.3.2 via react-scripts 5.0.1 → @svgr/plugin-svgo 5 | HIGH (as reported by npm audit) | No fix in the 1.x line. The svgo 2+ API is not compatible with @svgr/plugin-svgo 5. | Used only at build time on SVG files we control in the repo. It never runs in production or on user input. It goes away when we migrate off react-scripts (CRA is unmaintained). | Frontend team | 2027-03-08 |

## Base image digests

Base images are pinned to explicit version tags. To lock them further to immutable digests, resolve each tag with
`docker buildx imagetools inspect <image:tag>` in CI and replace `image:tag` with `image:tag@sha256:<digest>`.
Review this whenever an image scan (e.g. Trivy) reports a fixable CRITICAL/HIGH CVE.
