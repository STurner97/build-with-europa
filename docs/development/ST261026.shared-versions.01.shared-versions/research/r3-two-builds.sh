#!/usr/bin/env bash
# R3: with one build waiting in publish and a second build started, can a command that guesses
# the build (no build named) still find it? Uses the live dispatcher in a throwaway repo.
set -u
P=$HOME/.claude/skills/pipeline/scripts/pipeline
repo=$(mktemp -d)
cd "$repo"
git init -q -b main
git config user.name 'Test Dev'; git config user.email t@t
git commit -q --allow-empty -m base
$P new waiting-build >/dev/null
first=$(ls docs/development | grep waiting-build)
# stand the first build in publish, as a build waiting for its go-live would be
sed -i '' -e 's/^phase: .*/phase: 5-publish/' \
  -e 's/^signed_off: .*/signed_off: 1-requirements, 2-design, 3-development, 4-review/' \
  "docs/development/$first/0-build.md"
$P new next-build >/dev/null
$P next "carry on" 2>&1; echo "exit $?"
rm -rf "$repo"
