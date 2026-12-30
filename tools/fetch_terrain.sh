#!/bin/bash
# usage: fetch_terrain.sh <out dir>   elevation tiles (Terrarium, AWS open data) for the current area
mkdir -p "$1"; for x in $(seq 12362 12372); do for y in $(seq 6954 6962); do
curl -sf -o "$1/${x}_$y.png" "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/14/$x/$y.png" || echo "failed $x $y"; done; done
mkdir -p "${1}11"; for x in $(seq 1543 1547); do for y in $(seq 865 871); do   # coarse ones for the hills on the horizon
curl -sf -o "${1}11/${x}_$y.png" "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/11/$x/$y.png" || echo "failed $x $y"; done; done
