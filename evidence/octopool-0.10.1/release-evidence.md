# OpenClaw Release Evidence: octopool-0.10.1

Generated: 2026-12-04T21:49:23.778Z

## Provenance

| Field | Value |
| --- | --- |
| Evidence id | `octopool-0.10.1` |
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
| Blocking | 4 | 0 | 0 | 0 |
| Advisory | 0 | 0 | 0 | 0 |

## Runs

| Result | Class | Label | Workflow | Ref | SHA | Duration | Job Time | Max Queue | Run | Artifacts |
| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | --- | ---: |
| pass | blocking | `ci-release-gate` | CI | `chore/release-0.10.1` | `2896f859de23` | 20m 30s | 18m 19s | 20m 26s | [47425212153](https://github.com/openclaw/octopool/actions/runs/47425212153) | 0 |
| pass | blocking | `ci` | CI | `main` | `a200a6402312` | 17m 59s | 18m 36s | 17m 56s | [47428975888](https://github.com/openclaw/octopool/actions/runs/47428975888) | 0 |
| pass | blocking | `release` | release | `v0.10.1` | `a200a6402312` | 1m 33s | 1m 29s | 2s | [47429016360](https://github.com/openclaw/octopool/actions/runs/47429016360) | 0 |
| pass | blocking | `homebrew-tap` | Update octopool for v0.10.1 (request-id=octopool-0.10.1-051f901d20e1; source-tag-object=f545d5a4be518c3a15b195561757732b4a6b53a6; source-tag-commit=a200a64023122ea362cf7225f5f97ddec50020e6) | `main` | `cf0057f4cfc0` | 6m 10s | 1m 46s | 4m 23s | [47430776886](https://github.com/openclaw/homebrew-tap/actions/runs/47430776886) | 0 |

## Slowest Jobs

| Duration | Run | Job | Result | Link |
| ---: | --- | --- | --- | --- |
| 5m 27s | `ci` | macos-latest Go suite | success | [job](https://github.com/openclaw/octopool/actions/runs/47428975888/job/145376928722) |
| 5m 22s | `ci` | Windows Go suite and release asset helpers | success | [job](https://github.com/openclaw/octopool/actions/runs/47428975888/job/145376928871) |
| 5m 14s | `ci-release-gate` | Windows Go suite and release asset helpers | success | [job](https://github.com/openclaw/octopool/actions/runs/47425212153/job/145363805888) |
| 5m 9s | `ci-release-gate` | macos-latest Go suite | success | [job](https://github.com/openclaw/octopool/actions/runs/47425212153/job/145363806150) |
| 4m 8s | `ci` | ubuntu-latest Go suite | success | [job](https://github.com/openclaw/octopool/actions/runs/47428975888/job/145376928714) |
| 3m 54s | `ci-release-gate` | ubuntu-latest Go suite | success | [job](https://github.com/openclaw/octopool/actions/runs/47425212153/job/145363806037) |
| 3m 30s | `ci-release-gate` | Worker checks | success | [job](https://github.com/openclaw/octopool/actions/runs/47425212153/job/145363805897) |
| 3m 12s | `ci` | Worker checks | success | [job](https://github.com/openclaw/octopool/actions/runs/47428975888/job/145376928247) |
| 1m 46s | `homebrew-tap` | update-formula | success | [job](https://github.com/openclaw/homebrew-tap/actions/runs/47430776886/job/145383184229) |
| 1m 29s | `release` | goreleaser | success | [job](https://github.com/openclaw/octopool/actions/runs/47429016360/job/145377079078) |
| 29s | `ci-release-gate` | Release snapshot | success | [job](https://github.com/openclaw/octopool/actions/runs/47425212153/job/145363805413) |
| 24s | `ci` | Release snapshot | success | [job](https://github.com/openclaw/octopool/actions/runs/47428975888/job/145376928886) |
| 3s | `ci-release-gate` | Check | success | [job](https://github.com/openclaw/octopool/actions/runs/47425212153/job/145375670063) |
| 3s | `ci` | Check | success | [job](https://github.com/openclaw/octopool/actions/runs/47428975888/job/145386933965) |

## Longest Queues

| Queue | Duration | Run | Job | Result | Link |
| ---: | ---: | --- | --- | --- | --- |
| 20m 26s | 3s | `ci-release-gate` | Check | success | [job](https://github.com/openclaw/octopool/actions/runs/47425212153/job/145375670063) |
| 17m 56s | 3s | `ci` | Check | success | [job](https://github.com/openclaw/octopool/actions/runs/47428975888/job/145386933965) |
| 15m 15s | 5m 9s | `ci-release-gate` | macos-latest Go suite | success | [job](https://github.com/openclaw/octopool/actions/runs/47425212153/job/145363806150) |
| 12m 27s | 5m 27s | `ci` | macos-latest Go suite | success | [job](https://github.com/openclaw/octopool/actions/runs/47428975888/job/145376928722) |
| 4m 23s | 1m 46s | `homebrew-tap` | update-formula | success | [job](https://github.com/openclaw/homebrew-tap/actions/runs/47430776886/job/145383184229) |
| 4s | 5m 22s | `ci` | Windows Go suite and release asset helpers | success | [job](https://github.com/openclaw/octopool/actions/runs/47428975888/job/145376928871) |
| 3s | 29s | `ci-release-gate` | Release snapshot | success | [job](https://github.com/openclaw/octopool/actions/runs/47425212153/job/145363805413) |
| 3s | 5m 14s | `ci-release-gate` | Windows Go suite and release asset helpers | success | [job](https://github.com/openclaw/octopool/actions/runs/47425212153/job/145363805888) |
| 3s | 3m 30s | `ci-release-gate` | Worker checks | success | [job](https://github.com/openclaw/octopool/actions/runs/47425212153/job/145363805897) |
| 3s | 3m 54s | `ci-release-gate` | ubuntu-latest Go suite | success | [job](https://github.com/openclaw/octopool/actions/runs/47425212153/job/145363806037) |
| 2s | 3m 12s | `ci` | Worker checks | success | [job](https://github.com/openclaw/octopool/actions/runs/47428975888/job/145376928247) |
| 2s | 4m 8s | `ci` | ubuntu-latest Go suite | success | [job](https://github.com/openclaw/octopool/actions/runs/47428975888/job/145376928714) |
| 2s | 24s | `ci` | Release snapshot | success | [job](https://github.com/openclaw/octopool/actions/runs/47428975888/job/145376928886) |
| 2s | 1m 29s | `release` | goreleaser | success | [job](https://github.com/openclaw/octopool/actions/runs/47429016360/job/145377079078) |

## Notes

Octopool 0.10.1 (Go CLI + Worker).
Tag: v0.10.1 (annotated, SSH-signed; tag object f545d5a4be518c3a15b195561757732b4a6b53a6, commit a200a64023122ea362cf7225f5f97ddec50020e6).
Release: https://github.com/openclaw/octopool/releases/tag/v0.10.1 (staged as draft by GoReleaser, published after verification; body verified identical to the CHANGELOG 0.10.1 section).
Release gate: CI workflow_dispatch on release-prep commit 2896f85 (tree identical to merge commit a200a64) passed including CLI to Worker release smoke (run 47425212153); push CI on a200a64 green (run 47428975888).
Toolchain: release binaries built with Go 1.27.4 (patched for the 2026-11-10 cgo/linker security fixes).
Darwin signing: Developer ID Application: OpenClaw Foundation (FWJYW4S8P8), hardened runtime, timestamped; notarized arm64 78e62d8c-a0cf-4e95-b3a4-806df09e660e and amd64 92e2dff8-5e1d-4bc3-a744-14e3bd46a18c (both Accepted); codesign --check-notarization ok. A first signing attempt was rejected by codesign for a transient 293-second timestamp skew (local clock verified in sync immediately afterwards) and retried from the unmodified draft assets.
Final assets re-downloaded into a clean directory: all six archives pass shasum -c; both darwin binaries verified (strict + notarized requirement, team FWJYW4S8P8, runtime flag); binary reports octopool 0.10.1 (a200a64).
SHA-256: darwin_arm64 4d6bff739040db2b8a7d109c3010a076a51fd0eef183604ccb8cfbce5a8961d1, darwin_amd64 dfba53c4ed15312540802ff007c55ccefccecd9b31cfdce405c40d45221a5ec7, linux_arm64 478f01f139a5fd61c8b56b199d85b34b89c14da4111c581c838ec16a2e50ca8c, linux_amd64 fca18d11ca7a12effbcc3394588e650046bd0f86ee35eb02211fb4730fb77c66.
Homebrew: openclaw/homebrew-tap Formula/octopool.rb at 0.10.1 with the final hashes (request-id octopool-0.10.1-051f901d20e1).
Worker: deployed from a0c7033 (identical Worker code to a200a64; octopool 2226034b-31be-4125-82a7-c78495390891, octopool-public-proxy 7781abe7-637b-4578-bb37-1859e2703325), version source verified as version_upload; no pending D1 migrations (0026 applied in the preceding same-day deploy of 323c64d). Note: production had been running the 2026-10-14 Worker code until 2026-12-04 because the 2026-11-05 version was a secret change only.
Fleet: brew upgrade on 5 Macs (clawstudio, steipete-studio-sf-worker, steipete-studio-sf, steipete-mini-sf, miniclaw) each reporting octopool 0.10.1 (a200a64), relaying with OCTOPOOL_NO_FALLBACK=1 and serving single check-run reads through the relay. steipete-mbp and megaclaw offline; pending.
Includes #496 (check-run and concurrency-group routes), #497 (dependency/toolchain refresh) and the fixes listed in the 0.10.1 changelog; release prep #498.

## Storage Policy

This directory stores release summaries and evidence manifests only. Raw logs, provider payloads, channel transcripts, signing material, and secret-bearing config stay out of git.

