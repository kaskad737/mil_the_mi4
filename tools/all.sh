#!/bin/bash
# Сборка и все проверки сразу (около 40 с). Запускать из корня проекта: bash mil_the_mi4/tools/all.sh
export PYTHONPATH=.pydeps:tools_ext/pr_portable_map_editor:mil_the_mi4/tools; T=mil_the_mi4/tools; mkdir -p work/mi4log
python3 $T/build.py || exit 1
for t in check holes stick solid preview; do python3 $T/$t.py > work/mi4log/$t.txt 2>&1 & done; wait
for t in check holes stick solid preview; do echo "== $t"; cut -c1-210 work/mi4log/$t.txt; done
