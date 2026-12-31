#!/bin/sh
# pt.sh RUN : read "STATE OUT KEYS" lines from stdin, play each (tools/session.py), join the frames of all in RUN/sheet.png
# Lines run at the same time, so a line may not start from the OUT state of another line in the same call.
cd "$(dirname "$0")/.."; export PYTHONIOENCODING=utf8 PYTHONUTF8=1; L=""
while read -r a b c; do [ -z "$a" ] && continue; (x=$(timeout 100 py -3.11 tools/session.py "$1" $a $b "$c" 2>&1 | tail -1); echo "$b: $x") & L="$L $b"; done <<EOF
$(cat)
EOF
wait
py -3.11 - "work/playtests/$1" $L <<'P'
import sys,json
from PIL import Image,ImageDraw
R=sys.argv[1]; C=9; W,H=244,176; rows=[]
for n in sys.argv[2:]:
    k=len(json.load(open(R+'/frames/%s.json'%n))['route'])
    for i in range(0,k,C): rows.append([(n,j) for j in range(i,min(k,i+C))])
o=Image.new('RGB',(C*W,len(rows)*H),(255,0,255)); g=ImageDraw.Draw(o)
for y,r in enumerate(rows):
    for x,(n,j) in enumerate(r):
        o.paste(Image.open(R+'/frames/%s_%02d.png'%(n,j)),(x*W,y*H+12)); g.text((x*W+2,y*H),'%s %d'%(n,j),fill=(255,255,255))
o.save(R+'/sheet.png')
P
