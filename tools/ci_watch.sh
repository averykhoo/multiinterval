#!/usr/bin/env bash
# the babysitter's watch after a push: waits until every workflow run of a commit on GitHub has
# finished, prints one line per run, and for a red run saves what a local fix needs to
# .scratch/ci/<run id>/: failed.log (`gh run view --log-failed`), and the run's artifact if it has
# one (the fuzz job uploads fuzz.log and .hypothesis/). it prints the failing tests, hypothesis's
# falsifying examples and @reproduce_failure lines. exits 0 if all green, 1 if any run was not, 3 if a wanted run never appeared.
#
#   tools/ci_watch.sh                # origin/master's commit
#   tools/ci_watch.sh <sha> [n]      # wait for at least n runs (default 2 on master: ci, fuzz)
#
# every poll prints a line; a failing gh is reported, and 5 failed polls in a row end the watch (exit 2).
# the token comes from the git credential store per call (gh is not logged in on this machine).
set -u
poll=${CI_WATCH_POLL:-60}        # seconds between polls
grace=${CI_WATCH_GRACE:-600}     # seconds to wait for a run that never appeared, once the others finished
maxfail=${CI_WATCH_MAXFAIL:-5}   # consecutive failed polls before giving up (exit 2)
cd "$(git rev-parse --show-toplevel)" || exit 2
sha=$(git rev-parse "${1:-origin/master}")
want=${2:-2}
# GH_TOKEN, when set, is used as is (tests, CI); else the git credential store, bounded in time
token() {
    if [ -n "${GH_TOKEN:-}" ]; then printf '%s\n' "$GH_TOKEN"; return; fi
    printf 'protocol=https\nhost=github.com\n\n' \
        | GIT_TERMINAL_PROMPT=0 timeout 60 git credential fill | sed -n 's/^password=//p'
}
runs() {
    GH_TOKEN=$(token) timeout 60 gh run list --commit "$sha" --limit 20 \
        --json databaseId,workflowName,status,conclusion \
        --jq '.[] | "\(.databaseId) \(.workflowName) \(.status) \(.conclusion)"'
}
# IV-27: fuzz.yml has paths-ignore (keep in step with it and tools/gate.py::SRC_IGNORED): a commit
# whose files all match starts no fuzz run, so only ci is waited for. github judges the whole push
# range, not one commit, so the grace backstop below covers the rest.
skipped_by_fuzz() {
    local files f
    files=$(git diff-tree --root --no-commit-id --name-only -r "$sha" 2>/dev/null) || return 1
    [ -n "$files" ] || return 1
    while IFS= read -r f; do
        case "$f" in
            *.md | references/* | context.toml | docs/ledger/* | docs/archive/*) ;;
            *) return 1 ;;
        esac
    done <<< "$files"
    return 0
}
if [ -n "${2:-}" ]; then
    want=$2
elif skipped_by_fuzz; then
    want=1
    echo "ci_watch: every changed file is in fuzz.yml's paths-ignore: no fuzz run expected"
else
    want=2
fi
echo "ci_watch: ${sha:0:7}, waiting for $want run(s) to finish ($(date '+%Y-%m-%d %H:%M'))"
fails=0
short_since=""
while true; do
    err=$(mktemp)
    if list=$(runs 2>"$err"); then
        fails=0
    else
        rc=$?
        fails=$((fails + 1))
        echo "ci_watch: $(date '+%H:%M') gh failed (rc $rc, $fails in a row): $(head -n 1 "$err")"
        rm -f "$err"
        if [ "$fails" -ge "$maxfail" ]; then
            echo "ci_watch: giving up after $fails failed polls"
            exit 2
        fi
        sleep "$poll"
        continue
    fi
    rm -f "$err"
    total=$(printf '%s\n' "$list" | grep -c . || true)
    open=$(printf '%s\n' "$list" | awk 'NF && $3 != "completed"' | grep -c . || true)
    echo "ci_watch: $(date '+%H:%M') $total run(s) seen, $open open"
    if [ "$total" -ge "$want" ] && [ "$open" -eq 0 ]; then
        break
    fi
    # IV-27 backstop: everything seen has finished but a wanted run never appeared (skipped)
    if [ "$total" -ge 1 ] && [ "$open" -eq 0 ]; then
        [ -n "$short_since" ] || short_since=$SECONDS
        if [ $((SECONDS - short_since)) -ge "$grace" ]; then
            echo "ci_watch: only $total of $want run(s) appeared ${grace}s after the last finished (skipped by paths-ignore?)"
            missing=1
            break
        fi
    else
        short_since=""
    fi
    sleep "$poll"
done
status=${missing:+3}
status=${status:-0}
while read -r id name state conclusion; do
    echo "ci_watch: $name run $id: $conclusion"
    [ "$conclusion" = success ] && continue
    status=1
    dir=.scratch/ci/$id
    mkdir -p "$dir"
    GH_TOKEN=$(token) gh run view "$id" --log-failed > "$dir/failed.log" 2>&1
    GH_TOKEN=$(token) gh run download "$id" -D "$dir" > /dev/null 2>&1 || true
    # gh prefixes each log line with job, step and timestamp; the pytest text follows the timestamp
    sed -E 's/^[^\t]*\t[^\t]*\t[0-9TZ:.-]+ //' "$dir/failed.log" \
        | grep -E '^FAILED|passed in|failed in|Falsifying example|Failing test case|@reproduce_failure|^E +[a-z_]+ ?=' \
        | head -n 40
    echo "ci_watch: saved $dir"
done <<< "$list"
exit $status
