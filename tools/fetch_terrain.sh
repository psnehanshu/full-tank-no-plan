#!/bin/bash
# usage: fetch_terrain.sh <out dir>   elevation tiles (Terrarium, AWS open data) for the current area
mkdir -p "$1"; for x in 12363 12364 12365 12366; do for y in 6957 6958 6959 6960 6961; do
curl -sf -o "$1/${x}_$y.png" "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/14/$x/$y.png" || echo "failed $x $y"; done; done
