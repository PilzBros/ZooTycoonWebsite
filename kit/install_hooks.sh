#!/usr/bin/env bash
#
# install_hooks.sh: use the kit's commit hook in this clone.
#
# Run it from the repo root (a site repo, or the kit repo itself):
#     bash kit/install_hooks.sh      # site repo
#     bash install_hooks.sh          # kit repo
#
# It sets core.hooksPath to the kit's hooks/ folder. Git does not copy this
# setting with a clone, so do it again in each new clone.
set -euo pipefail
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOP="$(git rev-parse --show-toplevel)"
REL="$(python3 -c 'import os,sys; print(os.path.relpath(sys.argv[1], sys.argv[2]))' "$KIT/hooks" "$TOP")"
chmod +x "$KIT/hooks/"*
git -C "$TOP" config core.hooksPath "$REL"
echo "core.hooksPath = $REL"
[ -f "$TOP/.commit-identity" ] || echo "WARNING: put the allowed 'Name <email>' in $TOP/.commit-identity"
