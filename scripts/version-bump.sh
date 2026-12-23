#!/usr/bin/env bash
# Sets the version: ./scripts/version-bump.sh X.Y.Z
#
# VERSION holds it, and cyrius.cyml reads it from there. CLAUDE.md, docs/development/state.md, the `tag` a reader of the
# README or the migration guide copies, and the bundle's header name it too: the script writes all of them, or none when
# one of the lines is not there. CHANGELOG.md is written by hand. scripts/gates.sh fails while any of them differs.
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION="${1:?usage: ./scripts/version-bump.sh X.Y.Z}"
NUMBER='[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z]+(\.[0-9A-Za-z]+)*)?'
[[ "$VERSION" =~ ^$NUMBER$ ]] || { echo "not a version: $VERSION"; exit 2; }
PLACES=( # a file, and how its line begins, up to the number
    'CLAUDE.md' '- \*\*Version\*\*: '
    'docs/development/state.md' '- \*\*Version\*\*: '
    'README.md' 'tag = "'
    'docs/guides/migration-from-rust.md' 'tag = "'
)

once() { # once <file> <regular expression> : it begins one line of the file, no more and no fewer
    local lines
    lines=$(grep -cE "^$2" "$1") || true
    [ "$lines" = 1 ] || { echo "version-bump.sh: $1 has ${lines:-no} lines that begin with /$2/, not one"; exit 1; }
}
once cyrius.cyml 'version = "\$\{file:VERSION\}"$'
for ((i = 0; i < ${#PLACES[@]}; i += 2)); do once "${PLACES[i]}" "${PLACES[i + 1]}$NUMBER"; done

echo "$VERSION" > VERSION
for ((i = 0; i < ${#PLACES[@]}; i += 2)); do
    sed -i -E "s/^(${PLACES[i + 1]})$NUMBER/\\1$VERSION/" "${PLACES[i]}"
    once "${PLACES[i]}" "${PLACES[i + 1]}${VERSION//./\\.}"
done
cyrius distlib
grep -q "^## \[${VERSION//./\\.}\]" CHANGELOG.md || echo "CHANGELOG.md has no section [$VERSION] yet: write it by hand"
