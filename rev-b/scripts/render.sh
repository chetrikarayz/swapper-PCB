#!/bin/bash
# usage (in chroot): render.sh <dir> <name> <out.svg>
cd $1 && kicad-cli pcb export svg --mode-single --fit-page-to-board --exclude-drawing-sheet --layers F.Cu,B.Cu,F.SilkS,Edge.Cuts,F.Fab -o $3 $2.kicad_pcb >/dev/null 2>&1; ls -la $3
