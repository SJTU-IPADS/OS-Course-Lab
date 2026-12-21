#!/bin/sh
# Render every diagram source in this directory into ../assets/.
#   *.dot            -> graphviz
#   *.py             -> hand-laid SVG, writes its own output
# Modules (svgkit.py, *_kit.py) and the checks (check_bounds.py, margins.py) are skipped.
# Then check_bounds.py verifies no label ran off its own canvas.
# Run from anywhere; paths are resolved against this script.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
assets=$here/../assets

for dot in "$here"/*.dot; do
    [ -e "$dot" ] || continue
    name=$(basename "$dot" .dot)
    dot -Tsvg "$dot" -o "$assets/$name.svg"
    echo "$assets/$name.svg"
done

for py in "$here"/*.py; do
    [ -e "$py" ] || continue
    case $(basename "$py") in svgkit.py|check_bounds.py|margins.py|*_kit.py) continue ;; esac
    python3 "$py"
done

python3 "$here"/check_bounds.py
