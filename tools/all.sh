#!/bin/bash
# Builds, runs all checks, then draws all pictures and writes the documents (about 5 minutes). Run from the project root: bash mil_the_mi4/tools/all.sh
export SS=2 PYTHONPATH=.pydeps:tools_ext/pr_portable_map_editor:mil_the_mi4/tools; T=mil_the_mi4/tools; L=work/mi4log; mkdir -p $L
for t in build cas hud nva; do python3 $T/$t.py 2>&1 | tee $L/$t.txt; [ ${PIPESTATUS[0]} = 0 ] || exit 1; done
together() { for t in "$@"; do python3 $T/$t.py > $L/$t.txt 2>&1 & done; wait; for t in "$@"; do echo "== $t"; cut -c1-210 $L/$t.txt; done; }
together check overlap touch cas_check ubt_check holes stick solid shade
together uvmatch uvself camo bent audit colfit lods flicker slits
together preview gallery wire closeups headview tour uvmap
together sheet export
python3 $T/readme.py          # puts the numbers of this build into README.md
# only by hand: photofit.py (outline against photos), look.py (any place from any side), everypart.py (every part on a picture of its own)
# one line at the very end: a check that is not clean gets lost in five hundred lines of output
C="nva check overlap touch cas_check ubt_check stick solid uvmatch uvself camo bent colfit lods flicker slits export"; BAD=$(for t in $C; do grep -HE "RESULT|SOLIDITY" $L/$t.txt || echo "$t: no result line"; done | grep -vE "clean|no holes")
if [ -z "$BAD" ]; then echo "ALL $(echo $C | wc -w) CHECKS CLEAN"; else echo "NOT CLEAN:"; echo "$BAD"; exit 1; fi
