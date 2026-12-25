#!/bin/sh
# Builds the online version from the last commit on main and publishes it to GitHub Pages (the gh-pages branch).
set -e
cd "$(dirname "$0")/.."
[ -z "$(git status --porcelain)" ] || { echo "Commit your changes first."; exit 1; }
out=$(mktemp -d)
(cd dev/vite-project && npm ci --no-audit --no-fund && npm run build:online -- --outDir "$out" --emptyOutDir)
touch "$out/.nojekyll"
version=$(git rev-parse --short HEAD)
remote=$(git remote get-url origin)
cd "$out"
git init -q -b gh-pages
git add -A
git -c user.name="$(git -C "$OLDPWD" config user.name)" -c user.email="$(git -C "$OLDPWD" config user.email)" commit -q -m "Online version of $version"
git push -f "$remote" gh-pages
rm -rf "$out"
