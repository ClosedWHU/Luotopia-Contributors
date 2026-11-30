#!/usr/bin/env python3
"""Publish the report, then retain the newest report releases and workflow runs."""

import gzip
import json
import os
from pathlib import Path
import subprocess
from datetime import datetime, timedelta, timezone

RETAIN = 10
WORKFLOW = 'contributors.yml'


def gh(*arguments):
    return subprocess.check_output(['gh', *arguments], text=True, encoding='utf-8')


def release_metadata(report, now, run_id):
    local = now.astimezone(timezone(timedelta(hours=8)))
    stamp = local.strftime('%Y-%m-%d %H:%M:%S')
    humans = len(report['human_contributors'])
    bots = len(report['bot_contributors'])
    repositories = report['repo_summary']
    retained = sum(row['add'] for row in repositories)
    introduced = sum(row['introduced_lines'] for row in repositories)
    canceled = introduced - retained
    commits = sum(row['commits'] for row in repositories)
    added = sum(row['cumulative_added_lines'] for row in repositories)
    modified = sum(row['cumulative_modified_lines'] for row in repositories)
    deleted = sum(row['cumulative_removed_lines'] for row in repositories)
    title = (f'{stamp} UTC+8 | {humans} humans + {bots} bots | '
             f'+{added:,} ~{modified:,} -{deleted:,} SLOC | {retained:,} retained')
    notes = f'''## Contributor source-line report

Generated **{stamp} UTC+8** from {len(repositories)} repositories.

The totals below exclude test source paths. `contributor-sloc-no-tests.*` contains
this default scope; `contributor-sloc.*` includes tests. Both use the same recorded
repository HEADs and metric v3 rules. Each scope has JSON, CSV and NDJSON exports.
Both scopes exclude generated outputs and checked-in upstream distributions
throughout Git history; see the README for the source-path rules.

| Metric | Total |
| --- | ---: |
| Contributors (human + automation) | {humans + bots:,} |
| Human contributors | {humans:,} |
| Automation identities | {bots:,} |
| Reachable commits across repositories | {commits:,} |
| Cumulative added lines (non-merge commits) | {added:,} |
| Cumulative modified lines (non-merge commits) | {modified:,} |
| Cumulative removed lines (non-merge commits) | {deleted:,} |
| Source lines retained at recorded HEADs | {retained:,} |
| Source lines introduced over history | {introduced:,} |
| Introduced lines no longer retained | {canceled:,} |

Metric v3 pairs old/new lines in each contiguous zero-context diff block:
modified = min(old, new), with surplus lines counted as additions or removals.
These cumulative activity counts include root commits and repeated edits, but
exclude merge commits to avoid double-counting branch work. Merge-only conflict
resolutions remain visible in provenance. Pairing is syntactic, not semantic.
Ranking still uses retained lines, not a sum of activity counts.

Git line provenance is unchanged. Introduced and canceled lines are
historical occurrence counts, not gross edits or a code-quality score. Canceled
additions and deletions are two attributions of the same removed lines and must
not be added together. See the JSON report for per-repository HEADs and details.

Workflow run: {run_id}. Retention: newest {RETAIN} report releases and workflow runs.
'''
    return f'report-{local:%Y%m%d-%H%M%S}-{run_id}', title, notes


def obsolete_releases(releases):
    reports = sorted(
        (row for row in releases
         if row['tag_name'].startswith('report-') and not row['draft'] and not row['prerelease']),
        key=lambda row: (row['published_at'], row['id']), reverse=True,
    )
    return reports[RETAIN:]


def obsolete_runs(runs, current_run_id):
    ordered = sorted(runs, key=lambda row: (row['created_at'], row['id']), reverse=True)
    # Keep active runs even outside the window; never cancel work to prune logs.
    return [row for row in ordered[RETAIN:]
            if row['status'] == 'completed' and str(row['id']) != str(current_run_id)]


def main():
    repo = os.environ['GITHUB_REPOSITORY']
    run_id = os.environ['GITHUB_RUN_ID']
    report = json.loads(Path('contributor-sloc-no-tests.json').read_text(encoding='utf-8'))
    tag, title, notes = release_metadata(report, datetime.now(timezone.utc), run_id)
    notes_path = Path('release-notes.md')
    notes_path.write_text(notes, encoding='utf-8')
    assets = [Path(f'{stem}.{extension}')
              for stem in ('contributor-sloc-no-tests', 'contributor-sloc')
              for extension in ('json', 'csv', 'ndjson')]
    for asset in assets.copy():
        compressed = Path(f'{asset}.gz')
        compressed.write_bytes(gzip.compress(asset.read_bytes()))
        assets.append(compressed)
    print(gh('release', 'create', tag, *(str(asset) for asset in assets),
             '--repo', repo, '--title', title, '--notes-file', str(notes_path), '--latest'))
    # All assets must be published successfully before any history is pruned.
    pages = json.loads(gh('api', '--paginate', '--slurp', f'repos/{repo}/releases?per_page=100'))
    releases = [row for page in pages for row in page]
    for release in obsolete_releases(releases):
        print(f"Deleting old report: {release['tag_name']}", flush=True)
        gh('release', 'delete', release['tag_name'], '--repo', repo, '--yes', '--cleanup-tag')
    pages = json.loads(gh('api', '--paginate', '--slurp',
                         f'repos/{repo}/actions/workflows/{WORKFLOW}/runs?per_page=100'))
    runs = [row for page in pages for row in page['workflow_runs']]
    for run in obsolete_runs(runs, run_id):
        print(f"Deleting old workflow run: {run['id']}", flush=True)
        gh('api', '--method', 'DELETE', f"repos/{repo}/actions/runs/{run['id']}")
    print(title)


if __name__ == '__main__':
    main()
