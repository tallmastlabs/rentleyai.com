# balance in one go: bash all.sh "k=v,k=v"
cd "$(dirname "$0")"; T=$(mktemp -d); for i in 0 1; do node stroke.cjs $i "$1" >$T/a$i & V=1 node stroke.cjs $i "$1" >$T/v$i & done; for n in 1 3 5 7 9 11 13; do node ceil.cjs $n "$1" >$T/c$(printf %02d $n) & done; wait
echo "== ${1:-now}"; echo blind any; cut -c1-130 $T/a*; echo blind vertical; cut -c1-130 $T/v*; echo learned; cut -c1-90 $T/c*
