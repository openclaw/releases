# OpenClaw Release Evidence: ci-source-review-20261225

Generated: 2026-12-25T02:48:16.855Z

## Provenance

| Field | Value |
| --- | --- |
| Evidence id | `ci-source-review-20261225` |
| Release ref input | not recorded |
| Release ref status | not-recorded |
| Release ref kind | unknown |
| Release ref name | unknown |
| Release ref SHA | not resolved |
| Runs at release SHA | none |
| Package spec | not recorded |
| npm status | not-recorded |
| npm note | No package spec was recorded for this evidence run; npm release matching cannot be proven from this report. |

## Summary

| Class | Passed | Failed | Skipped | Incomplete |
| --- | ---: | ---: | ---: | ---: |
| Blocking | 0 | 0 | 0 | 0 |
| Advisory | 1 | 0 | 0 | 0 |

## Runs

| Result | Class | Label | Workflow | Ref | SHA | Duration | Job Time | Max Queue | Run | Artifacts |
| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | --- | ---: |
| pass | advisory | `release-ci` | CI | `security/release-source-review-20261225` | `75a4398f7352` | 5m 14s | 7m 26s | 8s | [51710948436](https://github.com/openclaw/releases/actions/runs/51710948436) | 2 |

## Slowest Jobs

| Duration | Run | Job | Result | Link |
| ---: | --- | --- | --- | --- |
| 5m 8s | `release-ci` | validate (xcode-27, 12.15.0) | success | [job](https://github.com/openclaw/releases/actions/runs/51710948436/job/159854729134) |
| 2m 10s | `release-ci` | validate (ubuntu-latest, 10.33.0) | success | [job](https://github.com/openclaw/releases/actions/runs/51710948436/job/159854728817) |
| 8s | `release-ci` | Store publisher tests | success | [job](https://github.com/openclaw/releases/actions/runs/51710948436/job/159854729151) |

## Longest Queues

| Queue | Duration | Run | Job | Result | Link |
| ---: | ---: | --- | --- | --- | --- |
| 8s | 2m 10s | `release-ci` | validate (ubuntu-latest, 10.33.0) | success | [job](https://github.com/openclaw/releases/actions/runs/51710948436/job/159854728817) |
| 6s | 8s | `release-ci` | Store publisher tests | success | [job](https://github.com/openclaw/releases/actions/runs/51710948436/job/159854729151) |
| 5s | 5m 8s | `release-ci` | validate (xcode-27, 12.15.0) | success | [job](https://github.com/openclaw/releases/actions/runs/51710948436/job/159854729134) |

## Notes

Verification of automated evidence publication under the release source review policy. This record does not represent a product release.

## Storage Policy

This directory stores release summaries and evidence manifests only. Raw logs, provider payloads, channel transcripts, signing material, and secret-bearing config stay out of git.

