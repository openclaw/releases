# OpenClaw Release Evidence: 2026.12.23

Generated: 2026-12-29T10:37:49.875Z

## Provenance

| Field | Value |
| --- | --- |
| Evidence id | `2026.12.23` |
| Release ref input | `v2026.12.23` |
| Release ref status | resolved |
| Release ref kind | `tag` |
| Release ref name | `v2026.12.23` |
| Release ref SHA | `f21b3e01ff2dac6ced8f08fdf6cff23bbc95c108` |
| Runs at release SHA | none |
| Package spec | `openclaw@2026.12.23` |
| npm status | published |
| npm resolved version | `2026.12.23` |
| npm expected version match | yes |
| npm dist-tags pointing here | `latest` |
| npm gitHead | not recorded in npm metadata |
| npm published at | 2026-12-29T06:13:29.781Z |
| npm tarball | https://registry.npmjs.org/openclaw/-/openclaw-2026.12.23.tgz |

## Summary

| Class | Passed | Failed | Skipped | Incomplete |
| --- | ---: | ---: | ---: | ---: |
| Blocking | 1 | 0 | 0 | 0 |
| Advisory | 0 | 0 | 0 | 0 |

## Runs

| Result | Class | Label | Workflow | Ref | SHA | Duration | Job Time | Max Queue | Run | Artifacts |
| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | --- | ---: |
| pass | blocking | `full-release-validation` | Full Release Validation | `release-ci/06f4d8a60056-17161948772625168561798499288250` | `06f4d8a60056` | 14m 0s | 22m 8s | 12m 29s | [52405636478](https://github.com/openclaw/openclaw/actions/runs/52405636478) | 11 |

## Slowest Jobs

| Duration | Run | Job | Result | Link |
| ---: | --- | --- | --- | --- |
| 3m 42s | `full-release-validation` | Prepare exact plugin npm artifacts | success | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162107123743) |
| 2m 31s | `full-release-validation` | Release Decision / Watch | success | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162109878725) |
| 2m 14s | `full-release-validation` | Check for reusable validation evidence | success | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162105955614) |
| 2m 13s | `full-release-validation` | Resolve target ref | success | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162104793198) |
| 1m 59s | `full-release-validation` | Diagnostic Drain / Watch | success | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162109878847) |
| 1m 51s | `full-release-validation` | Check release source readiness | success | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162105955641) |
| 1m 31s | `full-release-validation` | Seal release execution plan | success | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162109095226) |
| 1m 30s | `full-release-validation` | Verify full validation | success | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162111210936) |
| 56s | `full-release-validation` | Run normal full CI | success | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162107123589) |
| 56s | `full-release-validation` | Run release checks independent validation | success | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162107123620) |

## Longest Queues

| Queue | Duration | Run | Job | Result | Link |
| ---: | ---: | --- | --- | --- | --- |
| 12m 29s | 1m 30s | `full-release-validation` | Verify full validation | success | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162111210936) |
| 12m 27s |  | `full-release-validation` | Release Decision / Remove Boat watcher | skipped | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162111211879) |
| 11m 54s | 0s | `full-release-validation` | Diagnostic Drain / Remove Boat watcher | skipped | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162110934440) |
| 9m 55s | 2m 31s | `full-release-validation` | Release Decision / Watch | success | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162109878725) |
| 9m 55s | 1m 59s | `full-release-validation` | Diagnostic Drain / Watch | success | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162109878847) |
| 9m 53s | 0s | `full-release-validation` | Release Decision / Provision Boat ${{ inputs.mode }} watcher | skipped | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162109880135) |
| 9m 53s | 0s | `full-release-validation` | Diagnostic Drain / Provision Boat ${{ inputs.mode }} watcher | skipped | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162109880698) |
| 9m 53s | 0s | `full-release-validation` | Release Decision / Await Boat watcher startup | skipped | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162109880835) |
| 9m 53s | 0s | `full-release-validation` | Diagnostic Drain / Await Boat watcher startup | skipped | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162109881832) |
| 8m 22s | 1m 31s | `full-release-validation` | Seal release execution plan | success | [job](https://github.com/openclaw/openclaw/actions/runs/52405636478/job/162109095226) |

## Notes

Stable v2026.12.23 at f21b3e01ff2dac6ced8f08fdf6cff23bbc95c108. FRV 52405636478/1 passed with 15 recorded waivers (14 scoped job exceptions and performance); reused raw child failures were not passes. See the immutable validation manifest on the GitHub release. Publisher 52446157474/1; stable main closeout 52501678871/1.

## Storage Policy

This directory stores release summaries and evidence manifests only. Raw logs, provider payloads, channel transcripts, signing material, and secret-bearing config stay out of git.

