#!/bin/bash
# blender/pack-seated.sh <dir> : makes public/3d/seated.glb, yogi and cloth textures (organs use the texture from pack-body.sh)
set -e; B=$1; O=public/3d; G="npx -y @gltf-transform/cli@4.5.1"
$G weld $B/raw.glb $B/w.glb >/dev/null 2>&1; $G meshopt $B/w.glb $O/seated.glb --level high >/dev/null 2>&1
cwebp -quiet -q 84 -m 6 $B/yogi.png -o $O/yogi.webp; cwebp -quiet -q 82 -m 6 -resize 1024 1024 $B/yogi.png -o $O/yogi-m.webp
cwebp -quiet -q 80 -m 6 $B/cloth.png -o $O/cloth.webp; cwebp -quiet -q 78 -m 6 -resize 512 512 $B/cloth.png -o $O/cloth-m.webp; ls -la $O | grep -E 'seated|yogi|cloth'
