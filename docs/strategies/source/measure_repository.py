#!/usr/bin/env python3
"""Reproduce local Git activity evidence for the December 3, 2026 strategies.

Run from any directory: python3 docs/strategies/source/measure_repository.py
This uses only Python's standard library and Git; it does not fetch or contact
GitHub, inspect configuration secrets, or infer review response times.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import subprocess
from zoneinfo import ZoneInfo


SOURCE_DIR = Path(__file__).resolve().parent
REPOSITORY = SOURCE_DIR.parents[2]
OUTPUT = SOURCE_DIR / "repository_metrics.json"
TIMEZONE = ZoneInfo("America/Chicago")
RECENT_START = datetime(2026, 9, 5, tzinfo=TIMEZONE)
LAST_30_START = datetime(2026, 11, 4, tzinfo=TIMEZONE)
CUTOFF_EXCLUSIVE = datetime(2026, 12, 4, tzinfo=TIMEZONE)
CONVENTIONAL_BOT_NAMES = {
    "dependabot",
    "dependabot-preview",
    "github-actions",
    "web-flow",
}


def git(*arguments: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(REPOSITORY), *arguments], text=True
    ).rstrip("\n")


def is_bot(author_name: str) -> bool:
    name = author_name.casefold()
    return "[bot]" in name or name in CONVENTIONAL_BOT_NAMES


def local_timestamp(epoch: int) -> str:
    return datetime.fromtimestamp(epoch, TIMEZONE).isoformat()


def summarize(commits: list[dict]) -> dict:
    nonmerge = [commit for commit in commits if commit["parent_count"] < 2]
    human = [commit for commit in nonmerge if not is_bot(commit["author_name"])]
    bot = [commit for commit in nonmerge if is_bot(commit["author_name"])]
    human_counts = Counter(commit["author_name"] for commit in human)
    bot_counts = Counter(commit["author_name"] for commit in bot)
    epochs = [commit["committer_epoch"] for commit in commits]
    return {
        "all_commits": len(commits),
        "merge_commits": len(commits) - len(nonmerge),
        "nonmerge_commits": len(nonmerge),
        "human_name_nonmerge_commits": len(human),
        "bot_nonmerge_commits": len(bot),
        "human_author_name_string_count": len(human_counts),
        "human_author_name_strings": dict(sorted(human_counts.items())),
        "bot_author_name_strings": dict(sorted(bot_counts.items())),
        "bot_share_of_nonmerge_percent": round(100 * len(bot) / len(nonmerge), 2)
        if nonmerge
        else None,
        "earliest_committer_time": local_timestamp(min(epochs)) if epochs else None,
        "latest_committer_time": local_timestamp(max(epochs)) if epochs else None,
    }


def main() -> None:
    rows = git("log", "HEAD", "--format=%H%x09%ct%x09%an%x09%P")
    commits = []
    for row in rows.splitlines():
        commit_hash, epoch, author_name, parents = row.split("\t", 3)
        commits.append(
            {
                "sha": commit_hash,
                "committer_epoch": int(epoch),
                "author_name": author_name,
                "parent_count": len(parents.split()),
            }
        )
    cutoff = int(CUTOFF_EXCLUSIVE.timestamp())
    recent_start = int(RECENT_START.timestamp())
    through_cutoff = [commit for commit in commits if commit["committer_epoch"] < cutoff]
    recent = [
        commit
        for commit in through_cutoff
        if commit["committer_epoch"] >= recent_start
    ]
    head_epoch = int(git("show", "-s", "--format=%ct", "HEAD"))
    result = {
        "assessment_date": "2026-12-03",
        "timezone": "America/Chicago",
        "head_sha": git("rev-parse", "HEAD"),
        "head_committer_time": local_timestamp(head_epoch),
        "is_shallow_repository": git("rev-parse", "--is-shallow-repository") == "true",
        "recent_start_inclusive": RECENT_START.isoformat(),
        "last_30_start_inclusive": LAST_30_START.isoformat(),
        "cutoff_exclusive": CUTOFF_EXCLUSIVE.isoformat(),
        "method": {
            "scope": "All commits reachable from local HEAD, filtered by committer timestamp",
            "command": "git log HEAD --format=%H%x09%ct%x09%an%x09%P",
            "merge_definition": "Two or more parents; excluded from author activity counts",
            "bot_definition": "Case-insensitive [bot] in author name, or a listed conventional name",
            "conventional_bot_names": sorted(CONVENTIONAL_BOT_NAMES),
            "identity_normalization": "None; author-name strings are not unique people",
        },
        "all_history_through_cutoff": summarize(through_cutoff),
        "recent_90_calendar_days": summarize(recent),
        "recent_30_calendar_days": summarize([
            commit for commit in through_cutoff
            if commit["committer_epoch"] >= int(LAST_30_START.timestamp())
        ]),
        "commits_excluded_after_cutoff": len(commits) - len(through_cutoff),
        "live_response_metrics": None,
        "warnings": [
            "Aliases can represent the same person; do not label author-name counts as unique contributors.",
            "Local HEAD can be stale and does not represent current remote activity; no fetch is performed.",
            "Commits are not PRs, reviews, issue responses, membership, or measures of community inclusion.",
            "No live response or merge-duration metrics are computed by this script; GitHub timestamps are required.",
            "Dates refer to committer times, which can differ from author times or original contribution dates.",
            "The recent period covers 90 Chicago calendar dates; daylight-saving transitions affect elapsed hours.",
        ],
    }
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(REPOSITORY)}")
    print(json.dumps({"head_sha": result["head_sha"], "all_history": result["all_history_through_cutoff"], "recent": result["recent_90_calendar_days"]}, ensure_ascii=False, indent=4))


if __name__ == "__main__":
    main()
