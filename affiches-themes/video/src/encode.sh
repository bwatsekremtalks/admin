#!/bin/bash
# usage: SUB=8 ./encode.sh <samplesDir> <out.mp4> [crf=17] [noise=4]
# blends the SUB motion-blur samples of each frame, adds a light dither grain, muxes the music
cd "$(dirname "$0")"
DIR=$1; OUT=$2; CRF=${3:-17}; NS=${4:-4}; SUB=${SUB:-8}
W=$(printf '1 %.0s' $(seq $SUB)); W=${W% }
ffmpeg -y -hide_banner -loglevel error -nostats -framerate $((30*SUB)) -start_number 0 -i "$DIR/s_%06d.jpg" -i audio/music.flac \
 -filter_complex "[0:v]tmix=frames=${SUB}:weights='${W}',select='not(mod(n-$((SUB-1))\,${SUB}))',setpts=N/(30*TB),scale=in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv,format=yuv420p,noise=c0s=${NS}:c0f=t+u[v]" \
 -map "[v]" -map 1:a -r 30 -c:v libx264 -preset slow -crf "$CRF" -profile:v high -pix_fmt yuv420p \
 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
 -c:a aac -b:a 256k -ar 48000 -movflags +faststart -t 58 "$OUT"
