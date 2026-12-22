#!/bin/bash
# blender/pack-seated.sh <dir> : makes public/3d/seated.glb (its organs use the texture from pack-body.sh)
set -e; B=$1
npx -y @gltf-transform/cli@4.5.1 weld $B/raw.glb $B/w.glb >/dev/null 2>&1; npx -y @gltf-transform/cli@4.5.1 meshopt $B/w.glb public/3d/seated.glb --level high >/dev/null 2>&1; ls -la public/3d/seated.glb
