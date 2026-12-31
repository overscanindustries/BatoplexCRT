#!/bin/sh
# Keep the required test job on every pull request. Only skip the expensive steps.
set -eu

docs_only() {
    git diff --quiet --no-renames --ignore-submodules=none "$1" HEAD -- . \
        ':(exclude,glob)**/*.md' ':(exclude,glob)docs/images/**/*.png' \
        ':(exclude,glob)docs/images/**/*.jpg' ':(exclude,glob)docs/images/**/*.jpeg' \
        ':(exclude,glob)docs/images/**/*.gif' ':(exclude,glob)docs/images/**/*.webp'
}

previous_test_passed() {
    # A documentation update to an open PR can arrive while the code is still in CI.
    # Only use that result if the previous head already included the current base.
    [ -n "$PR_NUMBER" ] && [ -n "$PREVIOUS" ] || return 1
    git merge-base --is-ancestor "$BASE" "$PREVIOUS" || return 1
    docs_only "$PREVIOUS" || return 1
    runs="repos/$GITHUB_REPOSITORY/actions/workflows/ci.yml/runs"
    run=$(gh api "$runs?event=pull_request&head_sha=$PREVIOUS&per_page=1" \
        --jq ".workflow_runs[0] | select(any(.pull_requests[]; .number == $PR_NUMBER and .base.sha == \"$BASE\")) | .id") || return 1
    [ -n "$run" ] || return 1
    echo "Only documentation changed since run $run. Checking its result."
    # Only a successful run counts. A failed lookup or timeout runs the full suite.
    for _ in $(seq 40); do
        result=$(gh api "repos/$GITHUB_REPOSITORY/actions/runs/$run" \
            --jq '.conclusion // .status') || return 1
        case "$result" in
            success) return 0 ;;
            queued|in_progress|waiting|pending) sleep 30 ;;
            *) return 1 ;;
        esac
    done
    return 1
}

case "$GITHUB_REF" in
    refs/tags/*) exit 0 ;;
esac
if docs_only "$BASE" || previous_test_passed; then
    # Some Markdown files ship in the installer. Catch missing files and symlinks.
    python3 -c 'from tools.bundle import sources; sources()'
    echo "Documentation only. Skipping the installer and playback tests."
    echo "docs_only=true" >> "$GITHUB_OUTPUT"
fi
