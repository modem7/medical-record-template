#!/usr/bin/env bash
set -euo pipefail
set +x
# Copy the blank starter record into place: starter/record to record/,
# and starter/documents/index.yaml to documents/index.yaml.
# Refuses to overwrite anything, and refuses in a repository that is not private.
# Never deletes anything it did not create itself.
# Works with macOS bash 3.2 and BSD tools.

# Use the repository start.sh is in, whatever the environment says.
unset GIT_DIR GIT_WORK_TREE GIT_COMMON_DIR

# Seconds to wait for GitHub before giving up on the privacy check.
GH_LIMIT=10

# Print each argument on its own line, then stop.
refuse() {
  printf '%s\n' "$@" >&2
  exit 1
}

# Added when the repository is not private.
COPY_HINT='Make your own private copy with "Use this template" on GitHub, clone that copy, and run ./start.sh there.'

dir=$(dirname "$0" 2>/dev/null) || dir=""
[ -n "$dir" ] || refuse "Could not find the folder that start.sh is in, so nothing was copied."
here=$(cd "$dir" 2>/dev/null && pwd -P) \
  || refuse "Could not find the folder that start.sh is in, so nothing was copied."
cd "$here" 2>/dev/null \
  || refuse "Could not find the folder that start.sh is in, so nothing was copied."

# Refuse if anything would be overwritten. Runs again just before writing.
check_targets() {
  if [ -e record ] || [ -L record ]; then
    refuse "A record already exists in the record folder, so nothing was copied."
  fi
  if [ -e documents/index.yaml ] || [ -L documents/index.yaml ]; then
    refuse "The file documents/index.yaml already exists, so nothing was copied."
  fi
  if [ -L documents ] || { [ -e documents ] && [ ! -d documents ]; }; then
    refuse "The name documents is in use but is not a normal folder, so nothing was copied."
  fi
}

check_targets
if [ ! -d starter/record ] || [ ! -f starter/documents/index.yaml ]; then
  refuse "The starter folder is missing or incomplete, so there is nothing to copy."
fi

# State for the clean-up trap.
stage=""
gh_pid=""
watch_pid=""
claimed_record=""
made_documents=""
finished=""

cleanup() {
  # A second signal must not stop the clean-up half way.
  trap '' HUP INT TERM
  if [ -n "$gh_pid" ]; then kill -9 "$gh_pid" 2>/dev/null || true; fi
  if [ -n "$watch_pid" ]; then kill "$watch_pid" 2>/dev/null || true; fi
  if [ -z "$finished" ]; then
    # Remove only what this run made.
    if [ -n "$stage" ] && [ documents/index.yaml -ef "$stage/index.yaml" ]; then
      rm -f documents/index.yaml
    fi
    if [ -n "$made_documents" ]; then
      rmdir documents 2>/dev/null || true
    fi
    if [ -n "$claimed_record" ]; then
      rm -rf record
    fi
  fi
  if [ -n "$stage" ]; then
    rm -rf "$stage"
  fi
}
trap cleanup EXIT
on_signals() {
  trap 'exit 129' HUP
  trap 'exit 130' INT
  trap 'exit 143' TERM
}
on_signals

stage=$(mktemp -d "$here/.start.XXXXXX" 2>/dev/null) || stage=""
[ -n "$stage" ] && [ -d "$stage" ] \
  || refuse "Could not create a temporary folder, so nothing was copied."

# Turn a remote URL into https://HOST/OWNER/REPO, or print nothing.
# Drops any user name, password or token, and the port.
normalise() {
  local url=$1 rest authority host path
  while :; do
    case $url in
      */) url=${url%/} ;;
      *.git) url=${url%.git} ;;
      *) break ;;
    esac
  done
  case $url in
    *://*)
      rest=${url#*://}
      case $rest in */*) ;; *) return 0 ;; esac
      authority=${rest%%/*}
      path=${rest#*/}
      ;;
    *:*)
      authority=${url%%:*}
      case $authority in "" | */*) return 0 ;; esac
      path=${url#*:}
      ;;
    *)
      return 0
      ;;
  esac
  # Only the authority part: everything up to the last "@" is credentials.
  host=${authority##*@}
  host=${host%%:*}
  host=$(printf '%s' "$host" | tr '[:upper:]' '[:lower:]')
  if [ "$host" = "ssh.github.com" ]; then
    host=github.com
  fi
  case $host in "" | *[!a-z0-9.-]*) return 0 ;; esac
  case $path in "" | /* | */*/* | *[!A-Za-z0-9._/-]*) return 0 ;; esac
  case $path in ?*/?*) ;; *) return 0 ;; esac
  printf 'https://%s/%s\n' "$host" "$path"
}

# Ask gh for the visibility of one repository, with a time limit.
# Sets answer to PUBLIC, PRIVATE, INTERNAL, another word, or nothing.
answer=""
ask_gh() {
  local out="$stage/gh.out"
  answer=""
  : >"$out"
  GH_PROMPT_DISABLED=1 GH_NO_UPDATE_NOTIFIER=1 \
    gh repo view "$1" --json visibility --jq .visibility </dev/null >"$out" 2>/dev/null &
  gh_pid=$!
  # Watchdog: TERM when time is up, then KILL if gh ignores TERM.
  (
    s=""
    trap 'if [ -n "$s" ]; then kill "$s" 2>/dev/null; fi; exit 0' TERM
    sleep "$GH_LIMIT" &
    s=$!
    wait "$s" || true
    kill "$gh_pid" 2>/dev/null || exit 0
    sleep 2 &
    s=$!
    wait "$s" || true
    kill -9 "$gh_pid" 2>/dev/null || true
  ) </dev/null >/dev/null 2>&1 &
  watch_pid=$!
  if wait "$gh_pid" 2>/dev/null; then
    answer=$(tr -d '[:space:]' <"$out" | tr '[:lower:]' '[:upper:]')
  fi
  gh_pid=""
  kill "$watch_pid" 2>/dev/null || true
  wait "$watch_pid" 2>/dev/null || true
  watch_pid=""
}

# Every fetch and push URL of one remote, one per line.
remote_urls() {
  git -C "$here" remote get-url --all "$1" 2>/dev/null || true
  git -C "$here" remote get-url --push --all "$1" 2>/dev/null || true
}

# The remote that a bare "git push" uses, if it is set and is not origin:
# branch.<b>.pushRemote, then remote.pushDefault, then branch.<b>.remote.
push_remote() {
  local branch name=""
  branch=$(git -C "$here" symbolic-ref -q --short HEAD 2>/dev/null) || branch=""
  if [ -n "$branch" ]; then
    name=$(git -C "$here" config --get "branch.$branch.pushRemote" 2>/dev/null) || name=""
  fi
  if [ -z "$name" ]; then
    name=$(git -C "$here" config --get remote.pushDefault 2>/dev/null) || name=""
  fi
  if [ -z "$name" ] && [ -n "$branch" ]; then
    name=$(git -C "$here" config --get "branch.$branch.remote" 2>/dev/null) || name=""
    # "." means the local repository itself.
    if [ "$name" = "." ]; then
      name=""
    fi
  fi
  if [ "$name" != "origin" ]; then
    printf '%s' "$name"
  fi
}

# Whether $1 is the name of a configured remote.
is_remote() {
  local name remotes
  remotes=$(git -C "$here" remote 2>/dev/null) || remotes=""
  while IFS= read -r name; do
    if [ "$name" = "$1" ]; then
      return 0
    fi
  done <<EOF
$remotes
EOF
  return 1
}

# Check origin, and the push remote if it differs. Never print a URL: it can hold a token.
unset GH_REPO
unknown=""
if command -v gh >/dev/null 2>&1; then
  urls=$(remote_urls origin)
  other=$(push_remote || true)
  if [ -n "$other" ]; then
    if is_remote "$other"; then
      urls="$urls
$(remote_urls "$other")"
    else
      # A push remote can also be a URL. It may hold a token, so it is never
      # passed to git; normalise strips the token in the shell.
      urls="$urls
$other"
    fi
  fi
  checked=" "
  while IFS= read -r raw; do
    [ -n "$raw" ] || continue
    repo=$(normalise "$raw")
    if [ -z "$repo" ]; then
      unknown=yes
      continue
    fi
    case $checked in *" $repo "*) continue ;; esac
    checked="$checked$repo "
    ask_gh "$repo"
    case $answer in
      PRIVATE) ;;
      PUBLIC) refuse "This repository is public on GitHub, so nothing was copied." "$COPY_HINT" ;;
      INTERNAL) refuse "This repository is not private on GitHub, so nothing was copied." "$COPY_HINT" ;;
      *) unknown=yes ;;
    esac
  done <<EOF
$urls
EOF
  if [ "$checked" = " " ]; then
    unknown=yes
  fi
else
  unknown=yes
fi
if [ -n "$unknown" ]; then
  printf '%s\n' "Warning: could not check that this repository is private. Check it on GitHub before you add real health details." >&2
fi

# Files may have appeared while gh was running.
check_targets

cp starter/documents/index.yaml "$stage/index.yaml" 2>/dev/null \
  || refuse "Could not copy the starter files, so nothing was copied."

# Claim record/: mkdir fails if it exists, so another program's folder is never used.
# Signals are ignored until the claim is recorded, so undo always knows about it.
trap '' HUP INT TERM
if mkdir record 2>/dev/null; then
  claimed_record=yes
fi
on_signals
if [ -z "$claimed_record" ]; then
  check_targets
  refuse "Could not create the record folder, so nothing was copied."
fi
cp -R starter/record/. record 2>/dev/null \
  || refuse "Could not copy the starter files, so nothing was copied."

if [ ! -d documents ]; then
  if ! mkdir documents 2>/dev/null; then
    refuse "Could not create the documents folder, so nothing was copied."
  fi
  made_documents=yes
fi
# ln never replaces an existing file.
if ! ln "$stage/index.yaml" documents/index.yaml 2>/dev/null; then
  if [ -e documents/index.yaml ] || [ -L documents/index.yaml ]; then
    refuse "The file documents/index.yaml already exists, so nothing was copied."
  fi
  refuse "Could not create documents/index.yaml, so nothing was copied."
fi
finished=yes

printf '%s\n' "Copied the starter record into record/ and documents/index.yaml."
printf '%s\n' "Next, open record/profile.yaml and fill it in."
