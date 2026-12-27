#!/bin/bash
# usage (in chroot): drc.sh <dir> <name>
cd $1 && kicad-cli pcb drc --schematic-parity --format json -o drc.json $2.kicad_pcb >/dev/null 2>&1
python3 - <<'PY'
import json,collections
d=json.load(open("drc.json"))
for k in ("violations","unconnected_items","schematic_parity"):
    v=d.get(k,[]); print(k,len(v), collections.Counter(x["type"] for x in v).most_common())
for x in d["violations"]+d["unconnected_items"]+d["schematic_parity"]:
    if x["type"] in ("silk_overlap",): continue
    print("  ",x["type"],"|",x["description"][:90],"|",[(i["description"][:45],i["pos"]["x"],i["pos"]["y"]) for i in x["items"]][:2])
PY
