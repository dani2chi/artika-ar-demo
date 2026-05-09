#!/usr/bin/env bash
# Convert a GLB to a USDZ that AR Quick Look will place on a wall.
#
# Requires one of (in priority order):
#   1. Apple's `usdzconvert` from Reality Converter / USDPython tools (macOS)
#   2. `xcrun reality convert` (Xcode 15+, macOS)
#   3. Khronos `gltf2usd` (cross-platform fallback, no Apple metadata)
#
# Usage:  ./pipeline/glb_to_usdz.sh assets/sample.glb assets/sample.usdz

set -euo pipefail

INPUT="${1:?usage: $0 input.glb output.usdz}"
OUTPUT="${2:?usage: $0 input.glb output.usdz}"

if command -v usdzconvert >/dev/null 2>&1; then
  echo "[usdzconvert] $INPUT -> $OUTPUT"
  # --metersPerUnit 1 because our GLB is exported in metres
  # --url is what AR Quick Look uses for "Add to Cart" deep-link if you want it later
  usdzconvert "$INPUT" "$OUTPUT" --metersPerUnit 1
  exit 0
fi

if xcrun --find reality >/dev/null 2>&1; then
  echo "[xcrun reality convert] $INPUT -> $OUTPUT"
  xcrun reality convert -o "$OUTPUT" "$INPUT"
  exit 0
fi

if command -v gltf2usd >/dev/null 2>&1; then
  echo "[gltf2usd fallback] $INPUT -> $OUTPUT"
  gltf2usd -i "$INPUT" -o "$OUTPUT"
  exit 0
fi

cat >&2 <<EOF
[error] No GLB->USDZ converter found. Install one of:

  1. Apple usdzconvert (recommended, macOS):
       https://developer.apple.com/augmented-reality/tools/
       (download Reality Converter, or USDPython)

  2. Xcode command-line tools (macOS):
       xcode-select --install   # provides 'xcrun reality convert'

  3. Khronos gltf2usd (cross-platform):
       pip install gltf2usd
EOF
exit 1
