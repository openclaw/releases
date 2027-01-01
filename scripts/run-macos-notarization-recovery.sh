#!/bin/bash
set -euo pipefail

# Run from the pinned source checkout; the workflow revision owns this selector.
# Historical sources still use Python. A selected helper failure must never retry.
helper=scripts/lib/mac-notarization-recovery
if [[ -f "$helper.mjs" ]]; then
  exec node "$helper.mjs" "$@"
fi
if [[ -f "$helper.py" ]]; then
  exec python3 "$helper.py" "$@"
fi

echo "Selected source has no notarization recovery helper (.mjs or .py). Refusing to rebuild; use source containing the recovery interface." >&2
exit 1
