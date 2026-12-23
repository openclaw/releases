# OpenClaw Release Evidence: 2026.12.21-beta.2

Generated: 2026-12-23T14:18:38.011Z

## Provenance

| Field | Value |
| --- | --- |
| Evidence id | `2026.12.21-beta.2` |
| Release ref input | `refs/tags/v2026.12.21-beta.2` |
| Release ref status | resolved |
| Release ref kind | `tag` |
| Release ref name | `v2026.12.21-beta.2` |
| Release ref SHA | `72178411a50b5aed24044ee9abb09ea6f6ad119f` |
| Runs at release SHA | `full-release-validation`, `normal-ci`, `stable-client-compatibility`, `plugin-prerelease-independent`, `plugin-prerelease-candidate`, `release-checks-independent`, `release-checks-candidate` |
| Package spec | `openclaw@2026.12.21-beta.2` |
| npm status | published |
| npm resolved version | `2026.12.21-beta.2` |
| npm expected version match | yes |
| npm dist-tags pointing here | `beta` |
| npm gitHead | not recorded in npm metadata |
| npm published at | 2026-12-23T13:39:48.140Z |
| npm tarball | https://registry.npmjs.org/openclaw/-/openclaw-2026.12.21-beta.2.tgz |

## Summary

| Class | Passed | Failed | Skipped | Incomplete |
| --- | ---: | ---: | ---: | ---: |
| Blocking | 7 | 2 | 0 | 0 |
| Advisory | 0 | 0 | 0 | 0 |

## Runs

| Result | Class | Label | Workflow | Ref | SHA | Duration | Job Time | Max Queue | Run | Artifacts |
| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | --- | ---: |
| fail | blocking | `full-release-validation` | Full Release Validation | `release-ci/72178411a50b-16464133195140055911798020827411` | `72178411a50b` | 1h 19m 23s | 2h 16m 17s | 1h 17m 6s | [51309850579](https://github.com/openclaw/openclaw/actions/runs/51309850579) | 11 |
| fail | blocking | `normal-ci` | CI full-release-validation-51309850579-1-ci | `release-ci/72178411a50b-16464133195140055911798020827411` | `72178411a50b` | 1h 1m 42s | 69h 13m 48s | 1h 1m 12s | [51311427135](https://github.com/openclaw/openclaw/actions/runs/51311427135) | 17 |
| pass | blocking | `stable-client-compatibility` | Stable Release Source Compatibility full-release-validation-51309850579-1-stable-client | `release-ci/72178411a50b-16464133195140055911798020827411` | `72178411a50b` | 27m 43s | 48m 59s | 27m 22s | [51311299346](https://github.com/openclaw/openclaw/actions/runs/51311299346) | 4 |
| pass | blocking | `plugin-prerelease-independent` | Plugin Prerelease full-release-validation-51309850579-1-plugin-prerelease-independent | `release-ci/72178411a50b-16464133195140055911798020827411` | `72178411a50b` | 33m 57s | 12h 39m 8s | 33m 35s | [51311317330](https://github.com/openclaw/openclaw/actions/runs/51311317330) | 2 |
| pass | blocking | `plugin-prerelease-candidate` | Plugin Prerelease full-release-validation-51309850579-1-plugin-prerelease-candidate | `release-ci/72178411a50b-16464133195140055911798020827411` | `72178411a50b` | 22m 6s | 2h 52m 49s | 21m 46s | [51315835028](https://github.com/openclaw/openclaw/actions/runs/51315835028) | 22 |
| pass | blocking | `release-checks-independent` | OpenClaw Release Checks full-release-validation-51309850579-1-release-checks-independent | `release-ci/72178411a50b-16464133195140055911798020827411` | `72178411a50b` | 32m 38s | 1h 24m 52s | 32m 16s | [51311291602](https://github.com/openclaw/openclaw/actions/runs/51311291602) | 18 |
| pass | blocking | `release-checks-candidate` | OpenClaw Release Checks full-release-validation-51309850579-1-release-checks-candidate | `release-ci/72178411a50b-16464133195140055911798020827411` | `72178411a50b` | 44m 16s | 23h 32m 21s | 43m 52s | [51315843663](https://github.com/openclaw/openclaw/actions/runs/51315843663) | 121 |
| pass | blocking | `authenticated-receipt-recovery` | Receipt Recovery 41436921-526a-4711-a99c-c1f4c20d4781 | `main` | `ab3b9fa0d5d1` | 6m 12s | 6m 3s | 8s | [51331380243](https://github.com/openclaw/openclaw/actions/runs/51331380243) | 3 |
| pass | blocking | `publisher` | OpenClaw Release Publish [v2026.12.21-beta.2] | `release-publish/ab3b9fa0d5d1-1798029136` | `ab3b9fa0d5d1` | 1h 28m 4s | 1h 26m 55s | 1h 27m 34s | [51335258751](https://github.com/openclaw/openclaw/actions/runs/51335258751) | 8 |

## Slowest Jobs

| Duration | Run | Job | Result | Link |
| ---: | --- | --- | --- | --- |
| 57m 49s | `publisher` | Publish plugins, then OpenClaw | success | [job](https://github.com/openclaw/openclaw/actions/runs/51335258751/job/158596540138) |
| 49m 20s | `normal-ci` | checks-node-compact-large-3 (node) | success | [job](https://github.com/openclaw/openclaw/actions/runs/51311427135/job/158512161297) |
| 44m 36s | `normal-ci` | checks-node-compact-large-5 (node) | success | [job](https://github.com/openclaw/openclaw/actions/runs/51311427135/job/158512170866) |
| 43m 6s | `full-release-validation` | Diagnostic Drain / Watch | success | [job](https://github.com/openclaw/openclaw/actions/runs/51309850579/job/158527966232) |
| 42m 39s | `normal-ci` | checks-node-compact-large-39 (node) | success | [job](https://github.com/openclaw/openclaw/actions/runs/51311427135/job/158512197768) |
| 41m 26s | `normal-ci` | checks-node-compact-large-14 (node) | success | [job](https://github.com/openclaw/openclaw/actions/runs/51311427135/job/158512161078) |
| 40m 15s | `normal-ci` | checks-node-compact-large-42 (node) | success | [job](https://github.com/openclaw/openclaw/actions/runs/51311427135/job/158512170979) |
| 34m 43s | `normal-ci` | checks-node-compact-large-7 (node) | success | [job](https://github.com/openclaw/openclaw/actions/runs/51311427135/job/158512170924) |
| 34m 28s | `normal-ci` | checks-ui-e2e-real-gateway (2/3) | success | [job](https://github.com/openclaw/openclaw/actions/runs/51311427135/job/158512136706) |
| 34m 5s | `normal-ci` | checks-node-compact-large-32 (node) | success | [job](https://github.com/openclaw/openclaw/actions/runs/51311427135/job/158512161315) |
| 33m 50s | `normal-ci` | checks-node-compact-large-35 (node) | success | [job](https://github.com/openclaw/openclaw/actions/runs/51311427135/job/158512209008) |
| 33m 14s | `normal-ci` | checks-node-compact-large-42 (bun) | success | [job](https://github.com/openclaw/openclaw/actions/runs/51311427135/job/158512170790) |
| 31m 39s | `plugin-prerelease-independent` | checks-node-extensions-shard-1 (node) | success | [job](https://github.com/openclaw/openclaw/actions/runs/51311317330/job/158512085795) |
| 28m 36s | `plugin-prerelease-independent` | checks-node-agentic-plugins | success | [job](https://github.com/openclaw/openclaw/actions/runs/51311317330/job/158512082928) |
| 27m 29s | `release-checks-independent` | Run QA Lab runtime-pair lane (core) | success | [job](https://github.com/openclaw/openclaw/actions/runs/51311291602/job/158512539016) |

## Longest Queues

| Queue | Duration | Run | Job | Result | Link |
| ---: | ---: | --- | --- | --- | --- |
| 1h 27m 34s | 29s | `publisher` | Request Gateway MSIX publication | success | [job](https://github.com/openclaw/openclaw/actions/runs/51335258751/job/158651758042) |
| 1h 27m 16s |  | `publisher` | Request Linux assets after publication | skipped | [job](https://github.com/openclaw/openclaw/actions/runs/51335258751/job/158651761580) |
| 1h 27m 16s |  | `publisher` | Dispatch legacy Linux mirror after publication | skipped | [job](https://github.com/openclaw/openclaw/actions/runs/51335258751/job/158651761713) |
| 1h 27m 16s |  | `publisher` | Notify Security of extended-stable publication | skipped | [job](https://github.com/openclaw/openclaw/actions/runs/51335258751/job/158651761867) |
| 1h 27m 16s |  | `publisher` | Close out beta.1 plugin trust | skipped | [job](https://github.com/openclaw/openclaw/actions/runs/51335258751/job/158651762106) |
| 1h 27m 16s |  | `publisher` | Dispatch Windows assets after publication | skipped | [job](https://github.com/openclaw/openclaw/actions/runs/51335258751/job/158651762381) |
| 1h 26m 50s | 25s | `publisher` | Finalize GitHub release | success | [job](https://github.com/openclaw/openclaw/actions/runs/51335258751/job/158651376534) |
| 1h 26m 40s | 4s | `publisher` | Approve verified GitHub release activation | success | [job](https://github.com/openclaw/openclaw/actions/runs/51335258751/job/158649859573) |
| 1h 24m 41s | 3m 22s | `publisher` | Mirror Docker images to Vercel Container Registry / publish | success | [job](https://github.com/openclaw/openclaw/actions/runs/51335258751/job/158649865380) |
| 1h 24m 39s |  | `publisher` | Mirror Docker images to Vercel Container Registry / validate_recovery | skipped | [job](https://github.com/openclaw/openclaw/actions/runs/51335258751/job/158649864218) |
| 1h 17m 6s | 2m 17s | `full-release-validation` | Verify full validation | failure | [job](https://github.com/openclaw/openclaw/actions/runs/51309850579/job/158555711689) |
| 1h 17m 5s |  | `full-release-validation` | Diagnostic Drain / Remove Boat watcher | skipped | [job](https://github.com/openclaw/openclaw/actions/runs/51309850579/job/158555713356) |
| 1h 1m 12s | 29s | `normal-ci` | Seal full release child evidence / Seal child receipt | success | [job](https://github.com/openclaw/openclaw/actions/runs/51311427135/job/158550770717) |
| 1h 1m 7s | 3s | `normal-ci` | openclaw/ci-gate | failure | [job](https://github.com/openclaw/openclaw/actions/runs/51311427135/job/158550720220) |
| 1h 1m 6s |  | `normal-ci` | pr-failure-report | skipped | [job](https://github.com/openclaw/openclaw/actions/runs/51311427135/job/158550722175) |

## Failures

- `full-release-validation`: failure - https://github.com/openclaw/openclaw/actions/runs/51309850579
  - Release Decision / Watch: failure - https://github.com/openclaw/openclaw/actions/runs/51309850579/job/158527966119
  - Verify full validation: failure - https://github.com/openclaw/openclaw/actions/runs/51309850579/job/158555711689
- `normal-ci`: failure - https://github.com/openclaw/openclaw/actions/runs/51311427135
  - checks-node-compact-large-45 (node): failure - https://github.com/openclaw/openclaw/actions/runs/51311427135/job/158512229438
  - openclaw/ci-gate: failure - https://github.com/openclaw/openclaw/actions/runs/51311427135/job/158550720220

## Notes

Candidate: `72178411a50b5aed24044ee9abb09ea6f6ad119f`. FRV #5 and normal CI retain their raw failing conclusions. Release-manager waiver applies only to the post-teardown import failure at `checks-node-compact-large-45 (node)` / `Run Node test shard` and its dependent `openclaw/ci-gate` / `Verify selected CI lanes`. Authenticated receipt recovery `51331380243`, attempt 1, reused existing exact-candidate receipts under that policy; no fresh FRV, candidate change, or unqualified green CI claim. Publisher `51335258751`, attempt 1, completed successfully. GitHub prerelease activated December 23, 2026 at 14:11:07 UTC (7:11:07 AM MT).

## Storage Policy

This directory stores release summaries and evidence manifests only. Raw logs, provider payloads, channel transcripts, signing material, and secret-bearing config stay out of git.

