#!/bin/bash
# blender/pack.sh <bakedir> : makes the files the site loads (public/3d)
set -e; B=$1; O=public/3d; mkdir -p $O
npx -y @gltf-transform/cli@4.5.1 weld $B/raw.glb $B/w.glb >/dev/null
npx -y @gltf-transform/cli@4.5.1 meshopt $B/w.glb $O/pavilion.glb --level high >/dev/null
for f in $B/*_evening.png $B/*_morning.png; do n=$(basename $f .png)
  cwebp -quiet -q 82 -m 6 -sharp_yuv $f -o $O/$n.webp &
  s=1024; [[ $n == ground* ]] && s=512
  cwebp -quiet -q 80 -m 6 -sharp_yuv -resize $s $s $f -o $O/$n-m.webp &
done; wait; ls -la $O; echo "phone:"; cat $O/*-m.webp $O/pavilion.glb | wc -c
