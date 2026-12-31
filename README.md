# Luotopia Contributors

This repository aggregates contributor source-line changes across the selected
ClosedWHU repositories using only local Git history inside GitHub Actions.
`repos.json` drives history retrieval and aggregation. It includes `Luotopia-Auth`,
`Luotopia-Web`, `Luotopia-WebKit` and `Luotopia-Promo`. The existing source
extension list covers TypeScript, TSX, Python and Swift, including Promo's
render scripts. Media assets, CSS and `.mjs` files remain outside that list.
The repository itself is excluded from the target list. `Luotopia-i18n` and
`ClosedWHU-glossary` are also excluded; `WHU-Calendar` is included explicitly.
Distribution-only and documentation-only repositories are also excluded:
`Luotopia-Certificates`, `Luotopia-Dist`, `Luotopia-Docs`, `Luotopia-Skills`,
and `homebrew-luotopia`.

Metric version 3 adds cumulative activity alongside the existing provenance
ledger, which replays the complete commit DAG in parent-before-child order.
Every commit has its own file snapshot. Git's histogram diff aligns unchanged
line occurrences, and Git's rename detection carries their provenance across
file moves. Paths are read from NUL-delimited raw metadata, including spaces and
non-ASCII names. Blank lines count; binary blobs and non-regular files do not.

At merges, unchanged lines retain the first parent's provenance; new regions
can inherit from other parents. Only lines absent from all parent alignments
belong to the merger. A copy creates new occurrences rather than duplicating a
single provenance token. Git-unrecognized moves/rewrite/copy operations count
as new occurrences; matching does not infer semantic equivalence.

## Cumulative added / modified / removed lines

Every reachable **non-merge** commit contributes once. Root text source files
count as additions. For each contiguous zero-context histogram diff block,
`modified = min(old lines, new lines)`, `added = new - modified`, and
`removed = old - modified`. Separate blocks never pair across unchanged lines.
Git-detected renames preserve alignment; a copy creates new occurrences. Moving
into or out of the source filter counts as entering or leaving the measured
scope. Binary blobs and non-regular files do not contribute text line counts.

The report exposes `cumulative_added_lines`, `cumulative_modified_lines` and
`cumulative_removed_lines` per author and repository in JSON/NDJSON/CSV.
Historical contributions remain counted after later changes: if A adds a line,
B edits it and C removes it, A has one addition, B one modification and C one
removal. Repeated edits are repeated work events, not unique retained lines.

Replacement pairing is a syntactic estimate, not semantic identity. Formatting
and rewrites can count as modifications; Git-unrecognized moves count as
additions/removals. Merge commits are excluded to avoid re-crediting branch
work to integrators. Merge-only conflict resolutions are **not** included in
cumulative activity; their final provenance is still recorded below. Independent
edits on both merged branches count separately even if one is later discarded.
These activity totals do not measure quality and are not summed into a score.

## Current code provenance and ranking

The report continues to rank authors by source lines retained at recorded HEAD:

- `added_lines` / `added_ksloc`: source lines still present at HEAD.
- `canceled_added_lines`: distinct introduced lines absent at HEAD, credited to
  their original authors.
- `canceled_deleted_lines`: those same absent lines, credited to their remover.
  Merges inherit a parent's existing removal attribution; when two parents
  independently removed the same origin, the first parent's attribution wins.
  If a merge discards a line still present in its parents, the merger receives
  the removal. These are final-state counts, not gross historical edit events.
- `deleted_lines` / `deleted_ksloc`: zero by construction. Complete replay has
  an origin for every removal; unmatched removals are not a contribution score.
- `net_lines` equals retained lines. `matched_cancellations` is the sum of the
  author's canceled additions and canceled deletions.

Each repository verifies that introduced lines equal retained plus canceled
lines, that no final occurrence has duplicate provenance, and that retained
and removed sets are disjoint. Report generation fails if these checks fail,
history is shallow, or a selected checkout is missing. Canceled lines are not
necessarily invalid code, and these counts do not measure code quality.
The final file paths, blob IDs and per-file line counts are independently
compared with `git ls-tree HEAD`, so a balanced but incomplete ledger also fails.

All identities are counted during diff processing. The final report separates
human and automation identities. Claude, Codex, Dependabot, GitHub Actions,
release bots, Fossa/Cloudflare bots, and self-hosted runners are classified as
`bot` and receive their own ranking instead of being mixed with people.

Aliases merge only explicitly identified Git author keys. The local identity
linked to Hsukqi Lee by the matching trees in [Luotopia PR #43](https://github.com/ClosedWHU/Luotopia/pull/43)
uses the SHA-256 fingerprint of its trimmed, lowercase UTF-8 address in
the alias table and member list. The primary ID stays stable for profile
lookups. A matching display name alone never joins two contributors.

The workflow fetches the full history of each target's `main` branch on an
ephemeral runner, up to three repositories at once. It reads Git objects
directly without checking out files or caching private repositories in Actions.
It uploads JSON, CSV, NDJSON and their gzip versions as a persistent Release
and the `contributor-sloc-report` artifact.
Private target repositories require the organization secret
`CROSS_REPO_TOKEN` with read access. Public repositories can use the workflow
token.

## Update schedule and retention

The report is generated daily at **06:17 China Standard Time (UTC+8)**
(`17 22 * * *` UTC), with manual runs available through Actions. Scheduled jobs
can start later when GitHub Actions is busy. Runs are serialized so publication
and cleanup cannot race each other.

Release titles contain the generation date and time down to seconds (UTC+8),
human and automation contributor counts, cumulative `+added ~modified -removed`
source lines and retained lines. Release bodies also list historical introduced
lines and reachable commits. These are totals across the selected
repositories, allowing successive reports to be compared in the release list.
Introduced lines are historical occurrences, not gross edits; introduced minus
retained is the number of canceled occurrences. Added/deleted cancellation
attributions must not be summed, as both describe the same removed lines.

After all report assets have been successfully published, the workflow retains
the newest **10 report releases** (and their tags) and **10 workflow runs** for
`contributors.yml`, counting the current run. Older completed runs are deleted
along with their logs/artifacts; active runs are never deleted, so the limit
may be temporarily exceeded. Draft, prerelease and non-report releases, and
other workflows' runs are not deleted. A failed publication does not prune
history. Cleanup requires `contents: write` and `actions: write` on the workflow
token. The retention count is defined once in `tool/publish_report.py`.

Run locally:

```sh
python3 tool/aggregate_local_git.py --sources sources --repos repos.json --output report
# Include test source paths:
python3 tool/aggregate_local_git.py --sources sources --repos repos.json --output report-all --include-tests
```

Test source paths are excluded by default, throughout the replay (including
historical files, deletions and renames across the scope boundary). Classification
uses directory and filename conventions, not file contents. Directories matched
case-insensitively are `test`, `tests`, `__tests__`, `integration_test`,
`integration_tests`, `test_driver`, `testdata`, `fixtures`, `e2e`, `testing`,
`test_support`, `testutil`, `testutils`, `androidTest`, `unitTest`, `unitTests`,
`uiTests`, `widgetTest`, `ohosTest`, `RunnerTests`, `PolicyTests` and
`captcha_test`. Filenames beginning with `test_` / `test-`, stems ending in
`_test`, `.test`, `-test`, `_spec`, `.spec`, `-spec` (also plural), CamelCase
`Test` / `Tests` / `Spec` / `Specs` suffixes, and `conftest.py` are excluded.
Tests embedded in production files remain in scope. Existing source extension,
generated-code and binary exclusions apply to both modes. Commit counts still
cover all reachable commits.

Both scopes exclude generated outputs and checked-in upstream distributions,
including their historical paths, edits and deletions:

- OpenAPI clients in `lib/core/api_client/` and the former
  `packages/luotopia_course_api/` directory.
- Generated Web API declarations (`lib/schema.d.ts`), locale imports
  (`locales/catalogs.ts`) and CLI capabilities (`internal/cli/capabilities_generated.go`).
- Translation resources including Android `res/values*/strings.xml` and
  `*_strings.xml`. JSON, ARB and Apple `.strings` catalogs already fall outside
  the extension list. Handwritten locale loaders and providers count as source.
- Dart `.g.dart` / `.freezed.dart` outputs, `oss_licenses.dart`, and Flutter
  `GeneratedPluginRegistrant` / `generated_plugin_registrant` outputs.
- Hvigor distributions named `hvigorw.js` or `hvigor-wrapper.js`.
- The vendored `packages/zikzak_inappwebview_macos/` plugin, subsequently
  replaced by an upstream Git dependency.
- Third-party `jsencrypt.js`, `crypto-js.min.js` and `tac.min.js` under
  `assets/webview/tianai/`.

These are source-origin exclusions, independent of author and file size.
Generators, API schema definitions, first-party adapters, platform integrations,
database migrations and CI/build scripts remain eligible when their extension
is in the source list. Local changes inside an excluded upstream distribution
are also excluded; the metric does not separate an upstream baseline from local
patches. `--include-tests` restores only tests, not these generated/upstream paths.

Every release publishes both scopes from the same repository HEADs:
`contributor-sloc-no-tests.*` (default, excludes tests) and `contributor-sloc.*`
(includes tests), each in JSON/CSV/NDJSON and gzip. JSON carries `exclude_tests`.
The release summary uses the default scope. App and homepage select the scope
through `/api/contributors?excludeTests=true|false` (default `true`).

Behavior checks create isolated Git histories (branches, merge inheritance,
duplicate content, line deletion and renames) and run the production scanner:

```sh
python3 -B -m unittest discover -s tool -p 'test_*.py' -v
```
