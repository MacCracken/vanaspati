#!/usr/bin/env bash
# Sets the version: ./scripts/version-bump.sh X.Y.Z
#
# VERSION holds it, and cyrius.cyml reads it from there. The bundle's header and CLAUDE.md name it too, so the bundle is
# built again. CHANGELOG.md is written by hand.
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION="${1:?usage: ./scripts/version-bump.sh X.Y.Z}"
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.]+)?$ ]] || { echo "not a version: $VERSION"; exit 2; }
echo "$VERSION" > VERSION
sed -i "s/^- \*\*Version\*\*: .*/- **Version**: $VERSION/" CLAUDE.md
cyrius distlib
