#!/bin/bash
# blender/pack-body.sh <dir> : makes public/3d/body.glb and its scans textures (organs*.webp is the older set, still used by seated.glb on the Pranayama page: leave it)
set -e; B=$1; O=public/3d
npx -y @gltf-transform/cli@4.5.1 weld $B/raw.glb $B/w.glb >/dev/null 2>&1; npx -y @gltf-transform/cli@4.5.1 meshopt $B/w.glb $O/body.glb --level high >/dev/null 2>&1
cwebp -quiet -q 84 -m 6 $B/organs.png -o $O/scans.webp; cwebp -quiet -q 82 -m 6 -resize 1024 1024 $B/organs.png -o $O/scans-m.webp; ls -la $O | grep -E 'body|scans'
