#!/bin/bash
# blender/pack-food.sh <dir> : makes public/3d/food.glb (colour is in the vertices, no textures)
set -e; B=$1; G="npx -y @gltf-transform/cli@4.5.1"
$G weld $B/raw.glb $B/w.glb >/dev/null 2>&1; $G meshopt $B/w.glb public/3d/food.glb --level high >/dev/null 2>&1; ls -la public/3d/food.glb
