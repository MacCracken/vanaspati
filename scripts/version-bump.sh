#!/usr/bin/env bash
# Sets the version: ./scripts/version-bump.sh X.Y.Z
#
# VERSION holds it, and cyrius.cyml reads it from there. CLAUDE.md, docs/development/state.md, the `tag` a reader of the
# README or of a guide copies, and the bundles' headers name it too: the script writes all of them, or none when one of
# the lines is not there. CHANGELOG.md and the line X.Y.x in SECURITY.md are written by hand. scripts/gates.sh
# fails while any of them differs.
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION="${1:?usage: ./scripts/version-bump.sh X.Y.Z}"
NUMBER='[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z]+(\.[0-9A-Za-z]+)*)?'
[[ "$VERSION" =~ ^$NUMBER$ ]] || { echo "not a version: $VERSION"; exit 2; }
PLACES=( # a file, and how its line begins, up to the number
    'CLAUDE.md' '- \*\*Version\*\*: '
    'docs/development/state.md' '- \*\*Version\*\*: '
)
MANIFESTS=(README.md docs/guides/migration-from-rust.md docs/guides/bridges.md) # each has cyrius.cyml's for a reader
OURS='/^\[deps\.vanaspati\]$/,/^modules/'                                       # vanaspati's own part of one

once() { # once <file> <regular expression> : it begins one line of the file, no more and no fewer
    local lines
    lines=$(grep -cE "^$2" "$1") || true
    [ "$lines" = 1 ] || { echo "version-bump.sh: $1 has ${lines:-no} lines that begin with /$2/, not one"; exit 1; }
}
once cyrius.cyml 'version = "\$\{file:VERSION\}"$'
tags() { # tags <regular expression> : every manifest's part for vanaspati has one tag that matches it
    local name
    for name in "${MANIFESTS[@]}"; do
        [ "$(grep -c '^\[deps\.vanaspati\]$' "$name")" = "$(sed -nE "$OURS p" "$name" | grep -cE "^tag = \"$1\"$")" ] \
            || { echo "version-bump.sh: $name has a [deps.vanaspati] without a tag that matches $1"; exit 1; }
    done
}
for ((i = 0; i < ${#PLACES[@]}; i += 2)); do once "${PLACES[i]}" "${PLACES[i + 1]}$NUMBER"; done
tags "$NUMBER"

echo "$VERSION" > VERSION
for ((i = 0; i < ${#PLACES[@]}; i += 2)); do
    sed -i -E "s/^(${PLACES[i + 1]})$NUMBER/\\1$VERSION/" "${PLACES[i]}"
    once "${PLACES[i]}" "${PLACES[i + 1]}${VERSION//./\\.}"
done
sed -i -E "$OURS s/^tag = \"$NUMBER\"$/tag = \"$VERSION\"/" "${MANIFESTS[@]}"
tags "${VERSION//./\\.}"
cyrius distlib --all > /dev/null 2>&1 || true # a bridge does not compile alone, and is written all the same
mkdir -p build
cyrius distlib --check > build/distlib.txt 2>&1 || { grep 'error' build/distlib.txt; exit 1; }
grep 'current: ' build/distlib.txt
cyrius build tests/bundles.cyr build/bundles > build/bundles.txt 2>&1 || { grep 'error' build/bundles.txt; exit 1; }
grep -q "^## \[${VERSION//./\\.}\]" CHANGELOG.md || echo "CHANGELOG.md has no section [$VERSION] yet: write it by hand"
