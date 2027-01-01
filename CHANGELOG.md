# Changelog

## Unreleased

- Run macOS notarization recovery through the selected source's Node.js helper, retaining Python only for historical sources and stopping on helper failures without retrying.

- Publish release evidence through pull requests, retaining unmerged candidates and verifying the exact evidence directory at the squash merge before reporting publication. Require strict server-side source freshness with a trusted metadata-only validator before automatic merging.

- Retry transient exact-tag GitHub release lookups before macOS promotion, with six attempts and immediate failure for authentication or other non-transient responses. Thanks @RomneyDa.

- Install the separate Metal compiler component when missing on Xcode 27 runners, retaining full MLX voice-helper builds.

- Keep disk-image creation working on macOS 27 while preserving read-only source snapshots and final compressed artifacts.

- Use the organization-owned macOS Publisher App with short-lived repository-scoped tokens, and propose stable feeds through owned appcast PRs without direct main or force pushes.

- Include the published core npm packages (`@openclaw/ai`, `@openclaw/gateway-client`, `@openclaw/gateway-protocol`) in the beta floor, derived from the `openclaw/openclaw` core package policy, so their `beta` no longer lags `latest`.

- Attach promoted macOS assets to draft or public GitHub releases using the release token; the core npm publisher makes the release public.

- Automatically resume signed macOS preflights from matching per-variant checkpoints, with exact source indexes, explicit run/attempt overrides, and a fresh-build option.

- Split macOS signing from notarization for sources with the checkpoint interface, allowing failed notarization jobs and their collector to rerun from the original signed bytes while preserving older-source packaging and manual recovery.

- Allow macOS notarization recovery for arm64, x86_64, or all variants while preserving existing universal recovery and checkpoint identity checks.

- Bind macOS provenance to each artifact variant before signing, and preserve the universal appcast filename without a redundant rename.

- Run macOS chat preference isolation tests in the named-profile validation pass, matching product CI and preserving one execution per test.

- Enforce the npm beta floor for `openclaw` and every published official plugin: run it after any successful `latest` promotion or sync, on manual dispatch, and daily; advance a missing or older `beta` to `latest`, preserve an equal or newer one, and stop overwriting `beta` unconditionally during stable dist-tag sync.

- Start signed macOS artifact preparation and Swift validation from an exact signed release candidate before tagging, while preserving final publication provenance.

- Verify the complete release evidence directory after publication, reject concurrent changes to that directory, and share publication handling between both workflows. Thanks @vincentkoc.
