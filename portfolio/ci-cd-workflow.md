# CI/CD workflow, step by step

Explains [`.github/workflows/ci.yml`](../.github/workflows/ci.yml), in the style of the course example `GITHUB_ACTIONS_WORKFLOW.md`.
**Status:** `test`, `security` and `build-scan-smoke` ran on GitHub (`evidence/github-first-green-run.txt`). `release` and `deploy` ran after the approval, as a rehearsal (`evidence/github-first-release-and-deployment.txt`).

```mermaid
flowchart TD
  trigger["Push to main, pull request, manual, every Monday"] --> test
  trigger --> security
  test["test: 112 tests, mutation check, test list"] --> build
  security["security: secrets, code, packages, alert rules"] --> build
  build["build-scan-smoke: build once, Trivy, smoke tests, restore drill"] --> gate{"main, and a person approves?"}
  gate -->|no| stop["nothing is released"]
  gate -->|yes| release["release: compare image IDs, publish by digest"]
  release --> deploy["deploy: backup, start, follow one guest journey"]
  deploy -->|works| live["release is live"]
  deploy -->|fails, same database structure| back["previous release starts again"]
  deploy -->|fails, database structure changed| pause["site offline, a person decides"]
```

## Triggers
| Event | Runs |
|---|---|
| Pull request | `test`, `security`, `build-scan-smoke`. Never `release` or `deploy`, because the ref is a pull-request ref |
| Push to `main` | everything; stops at `release` until someone approves |
| Monday, 05:17 UTC | `test` and `security` only: new vulnerabilities appear without a code change |
| Manual, with the box `inject_mutation` | breaks the double-booking protection inside that run, to show that the gate stops it |

Manual and Monday runs work only if `ci.yml` is on the repository's **default branch**.

## Permissions
The workflow may only read the repository. The job `release` may also write packages, the job `deploy` may also read them. No password is stored in the file.

## Jobs
**`test`** starts PostgreSQL 16 and Python 3.12, checks that every test is listed in `test-cases.md`, installs the exact versions from
`requirements.lock`, runs the three test suites and then `mutation-check.sh`. A skipped concurrency test fails the job.

**`security`** searches the whole git history for secrets (gitleaks), our code for risky patterns (bandit), the locked packages for known
vulnerabilities (pip-audit), and tests the alert rules (promtool).

**`build-scan-smoke`** builds the four images once, records their IDs in `artifact-identity.txt`, scans them with Trivy, starts **the same**
images, runs three smoke tests, backs up both databases and restores them, and saves the images for the next job.

**`release`** waits for the approval, loads the saved images, stops if one ID differs from the tested one, pushes them to the GitHub
registry and writes their digests into `release.env`.

**`deploy`** runs `app/scripts/deploy.sh` with that file. Where it runs depends on two repository variables; without them it is a
rehearsal on a temporary machine (`runbook.md`).

## What each run leaves behind
| Artifact | Content |
|---|---|
| `test-evidence` | test logs, mutation check, installed versions |
| `build-scan-smoke-evidence` | build log, Trivy results, image IDs, restore drill, container logs |
| `tested-images` | the images themselves, 14 days |
| `release` | `release.env` |
| `deploy-evidence` | `deploy.log` |

## Compared with the course example
| Point | Course example | Here | Reason |
|---|---|---|---|
| Deploy jobs | print text only | really start the images and check them | L23: CI must continue to CD |
| Staging | own job for `develop` | none; the rehearsal takes that place | two developers, one machine. **Gap:** no permanent test environment |
| Trivy | action `@master`, only reports | fixed version, blocks fixable HIGH and CRITICAL | a moving reference can change to malicious code, as happened to Trivy in March 2026 |
| Actions | version tags | commit SHAs | a tag can be moved |
| Versions | Node 18, 20, 22 | Python 3.12 only | we ship one fixed image, so other versions never run |
| Coverage | uploaded to Codecov | not measured | **Gap:** we list every test and its missing cases instead of a percentage |
