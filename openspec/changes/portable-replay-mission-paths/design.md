# Design

## Context

See [proposal.md](proposal.md) for the portability problem. Replay records include both a host-specific `mission.path` and a campaign-relative `mission.generation.path`; current replay loading resolves only the former. Campaign records live below a campaign directory, commonly under `runs/<run-id>/experiment.json`, and the exact generated mission is retained under that campaign's `missions/` directory.

## Goals / Non-Goals

**Goals:**

- Resolve a saved generated mission from the campaign that contains the replay record.
- Verify the selected artifact's SHA-256 before any SITL process starts.
- Preserve replay for older records that have no campaign-relative mission metadata when their absolute path is still available.

**Non-Goals:**

- Relocate or rewrite result records or mission artifacts.
- Replay entire campaigns or promise bit-for-bit SITL outcomes.
- Change how new experiments store mission artifacts in this change.

## Decisions

### Find the campaign root from the replay record's ancestors

Walk upward from the replay record's parent directory and select the nearest ancestor containing `campaign.json`. Resolve `mission.generation.path` relative to that directory. This follows the campaign artifact layout without relying on the host's original absolute results path or on a fixed number of parent-directory steps. If no campaign directory can be identified, the relative candidate is unavailable.

Resolve the candidate and require it to remain inside the campaign directory. This prevents malformed relative metadata from escaping the saved campaign. Require the file to exist and match the SHA-256 in `mission.generation.sha256` before accepting it.

### Use the absolute path only for legacy records without relative metadata

When the record has no usable campaign-relative mission metadata, try its recorded absolute `mission.path` as a compatibility fallback and apply the same digest check. Do not let a mismatch in a found relative artifact silently select a different mission: if relative metadata identifies an existing file but its digest is wrong, fail with a digest error. This retains local replay for older records while making current generated records portable.

Alternative considered: keep using the absolute path and require users to reproduce the original mount path. That fails when results move across machines and depends on container mount details, so it is not the primary resolution strategy.

### Validate all replay inputs before SITL startup

Keep mission lookup and digest verification in replay input loading, before the runner launches SITL. Errors should identify whether the campaign root, mission artifact, or digest validation failed and tell the user to restore the campaign's `missions/` artifact when it is missing. Attack parameters and the source-record link continue to be loaded as they are today.

## Risks / Trade-offs

- [A campaign is copied without its `missions/` directory] → Fail before SITL and report the expected campaign-relative artifact path.
- [Older records have only an absolute path] → Preserve fallback when that path exists; otherwise explain that the generated mission artifact must be restored.
- [A campaign contains malformed or escaping relative paths] → Reject paths that resolve outside the campaign root and report the invalid artifact reference.
- [The artifact was modified after the run] → Keep SHA-256 validation and report expected and actual digests.
