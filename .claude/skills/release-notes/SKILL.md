---
name: release-notes
description: Draft the CHANGELOG.md entry for the next pitwall release from git history, in the existing changelog style. Use before tagging a v* release.
disable-model-invocation: true
---
# release-notes

Argument: the version, e.g. `v0.9.0`.

1. Find the base: `git describe --tags --abbrev=0` (if there are no tags, ask the user for the base commit).
2. Read `git log --no-merges <base>..HEAD` and the diffs of anything unclear.
3. Turn the `## Unreleased ...` sections at the top of `CHANGELOG.md` into `## <version> (<YYYY-MM-DD>)`, merging in anything from the log they miss.
4. Keep the house style: one bullet per change, leading with the path or component in backticks (`ingest/`, `pitwall/...`, `CI:`), plain sentences, numbers with their report (e.g. `reports/...md`), licence changes called out.
5. Show the user the diff of CHANGELOG.md. Do not tag, push or run `release.yml`: the user does that.
