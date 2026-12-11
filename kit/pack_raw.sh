#!/usr/bin/env bash
#
# pack_raw.sh <site> [label]: pack the raw store folder of one site into a 7z file.
#
# Output (in <store>/_packed/):
#   <site>-ia-raw-<date>.7z          the folder <site>/ and SHA256SUMS
#   <site>-ia-raw-<date>.7z.sha256   the SHA-256 of the 7z file
#
# The SHA256SUMS list goes into the 7z file. It is made in a temporary folder,
# so the store does not change. After packing, the script tests the 7z file
# (7z t), unpacks it to a temporary folder and checks each file against
# SHA256SUMS. Use a label (for example "phase2") for a second pack of a site.
#
# The store folder is WSK_RAW_STORE. WSK_7Z_THREADS sets the number of 7z
# threads (default: all cores). Use 1 or 2 on a host with little free memory:
# 7z -mx=9 needs about 700 MB for each 2 threads. The test unpack goes to
# TMPDIR; on a host where /tmp is in memory, set TMPDIR to a disk folder.
set -euo pipefail
SITE="${1:-}"
LABEL="${2:-}"
STORE="${WSK_RAW_STORE:-}"
if [ -z "$SITE" ] || [ -z "$STORE" ]; then
  echo "usage: WSK_RAW_STORE=/path/to/ia-raw bash kit/pack_raw.sh <site> [label]" >&2
  exit 2
fi
[ -d "$STORE/$SITE" ] || { echo "error: $STORE/$SITE not found" >&2; exit 2; }
command -v 7z >/dev/null || { echo "error: 7z not found" >&2; exit 2; }

DATE="$(date -u +%Y%m%d)"
NAME="$SITE-ia-raw-$DATE${LABEL:+-$LABEL}"
OUT="$STORE/_packed"
mkdir -p "$OUT"
ARCHIVE="$OUT/$NAME.7z"
if [ -e "$ARCHIVE" ]; then
  echo "error: $ARCHIVE is already there. Use a label." >&2
  exit 2
fi
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "==> SHA-256 list of $STORE/$SITE"
(cd "$STORE" && find "$SITE" -type f -print0 | sort -z | xargs -0 sha256sum) > "$TMP/SHA256SUMS"
COUNT="$(wc -l < "$TMP/SHA256SUMS")"
echo "    $COUNT files"

echo "==> Pack $ARCHIVE"
MT=()
if [ -n "${WSK_7Z_THREADS:-}" ]; then MT=("-mmt=$WSK_7Z_THREADS"); fi
(cd "$STORE" && 7z a -t7z -mx=9 "${MT[@]}" -bd -bso0 "$ARCHIVE" "$SITE")
(cd "$TMP" && 7z a -t7z -bd -bso0 "$ARCHIVE" SHA256SUMS)

echo "==> Test the 7z file"
7z t -bd -bso0 "$ARCHIVE"
mkdir "$TMP/x"
(cd "$TMP/x" && 7z x -bd -bso0 "$ARCHIVE" && sha256sum --quiet -c SHA256SUMS)
GOT="$(cd "$TMP/x" && find "$SITE" -type f | wc -l)"
if [ "$GOT" != "$COUNT" ]; then
  echo "error: the 7z file has $GOT files, the list has $COUNT" >&2
  exit 1
fi
(cd "$OUT" && sha256sum "$NAME.7z" > "$NAME.7z.sha256")
echo "==> OK: $ARCHIVE ($COUNT files, $(du -h "$ARCHIVE" | cut -f1))"
cat "$ARCHIVE.sha256"
