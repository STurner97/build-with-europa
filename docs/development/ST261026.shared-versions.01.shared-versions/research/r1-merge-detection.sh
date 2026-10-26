#!/usr/bin/env bash
# R1: after each merge style, which signals still show that build B's reviewed code is on main?
#   branch      -- git branch --merged main lists the build's branch
#   ancestry    -- the accepted commit is an ancestor of main
#   state file  -- main holds B's state file, and it records 4-review signed off
set -u
for style in merge squash rebase; do
  repo=$(mktemp -d)
  cd "$repo"
  git init -q -b main
  git config user.name t; git config user.email t@t
  mkdir -p docs/development/A && echo 'signed_off: 1-requirements' > docs/development/A/0-build.md
  git add -A && git commit -qm base
  git checkout -qb feature
  mkdir -p docs/development/B && echo 'code v1' > app.txt
  echo 'signed_off: 1-requirements' > docs/development/B/0-build.md
  git add -A && git commit -qm 'B develops'
  accepted=$(git rev-parse HEAD)
  echo 'signed_off: 1-requirements, 2-design, 3-development, 4-review' > docs/development/B/0-build.md
  git commit -qam 'B review signed off'
  git checkout -q main
  echo 'other work' > other.txt && git add -A && git commit -qm 'main moves on'
  case $style in
    merge)  git merge -q --no-ff feature -m 'merge B' ;;
    squash) git merge -q --squash feature && git commit -qm 'B squashed' ;;
    rebase) git checkout -q feature && git rebase -q main && git checkout -q main \
              && git merge -q --ff-only feature ;;
  esac
  [ "$style" = squash ] || [ "$style" = rebase ] && git branch -qD feature 2>/dev/null
  branch=$(git branch --merged main | grep -c feature)
  git merge-base --is-ancestor "$accepted" main 2>/dev/null && anc=yes || anc=no
  sf=$(git show main:docs/development/B/0-build.md 2>/dev/null | grep -c 4-review)
  printf '%-7s branch-merged=%s  accepted-is-ancestor=%s  state-file-on-main-shows-review=%s\n' \
    "$style" "$branch" "$anc" "$sf"
  rm -rf "$repo"
done
