#!/bin/bash
# usage: deploy.sh   -> puts what build.sh made on the gh-pages branch, which GitHub Pages serves. The branch only ever holds the latest build
set -e; cd "$(dirname "$0")/.."; [ -f build/index.pck ] || { echo "run tools/build.sh first"; exit 1; }
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; cp build/index.* build/credits.html build/w*.pck build/x.pck "$t"; touch "$t/.nojekyll"; export GIT_INDEX_FILE="$t.index"
git -C "$t" --git-dir="$PWD/.git" --work-tree="$t" add -A -f .; c=$(git commit-tree "$(git write-tree)" -m "Build of $(git rev-parse --short HEAD)"); rm -f "$t.index"
git show --stat --format=%s "$c" | cat; [ "$1" = dry ] || git push -f origin "$c:refs/heads/gh-pages"
