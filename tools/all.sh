#!/bin/bash
# Builds and runs all checks at once (about 3 minutes). Run from the project root: bash mil_the_mi4/tools/all.sh
export PYTHONPATH=.pydeps:tools_ext/pr_portable_map_editor:mil_the_mi4/tools; T=mil_the_mi4/tools; mkdir -p work/mi4log
python3 $T/build.py || exit 1
python3 $T/cas.py || exit 1
python3 $T/hud.py || exit 1
python3 $T/nva.py || exit 1
for t in check overlap cas_check ubt_check holes stick solid shade preview gallery wire closeups headview; do python3 $T/$t.py > work/mi4log/$t.txt 2>&1 & done; wait
for t in check overlap cas_check ubt_check holes stick solid shade preview gallery wire closeups headview; do echo "== $t"; cut -c1-210 work/mi4log/$t.txt; done
