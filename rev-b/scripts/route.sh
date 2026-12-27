#!/bin/bash
# usage: route.sh <module> <outdir-in-chroot> <passes>
set -eo pipefail
M=$1; D=$2; N=${3:-30}
chroot /root/.cache/ubu bash -c "cd /work/gen && python3 pcb.py $M $D place && python3 pcb.py $M $D dsn" 2>&1 | grep -v setlocale
NAME=$(ls /root/.cache/ubu$D/*.dsn | head -1); BASE=${NAME%.dsn}
mkdir -p /root/.cache/frhome
HOME=/root/.cache/frhome XDG_STATE_HOME=/root/.cache/frhome XDG_CONFIG_HOME=/root/.cache/frhome timeout 1500 java -Duser.home=/root/.cache/frhome -jar /root/.cache/freerouting21.jar -de "$NAME" -do "$BASE.ses" -mp $N -mt 4 --gui.enabled=false > /root/.cache/fr_$M.log 2>&1 || echo "freerouting rc=$?"
grep -iE "unrouted|completed|error|score" /root/.cache/fr_$M.log | tail -5
ls -la "$BASE.ses"
chroot /root/.cache/ubu bash -c "cd /work/gen && python3 pcb.py $M $D import" 2>&1 | grep -v setlocale
