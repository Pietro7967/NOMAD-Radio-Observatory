#!/usr/bin/env bash
# Synthetic end-to-end demo: no hardware needed.
set -e
python -m nomad_hi.cli simulate on.cu8  --duration 20 --v 0 --fwhm 12 --line-ratio 0.3 --seed 1
python -m nomad_hi.cli simulate off.cu8 --duration 20 --line-ratio 0 --seed 2
python -m nomad_hi.cli spectrum on.cu8  on.csv  --fs 480e3 --fc 1420.4058e6 --nfft 1024
python -m nomad_hi.cli spectrum off.cu8 off.csv --fs 480e3 --fc 1420.4058e6 --nfft 1024
python -m nomad_hi.cli analyze on.csv off.csv --tsys 100 --vmin -45 --vmax 45 --line-lo -25 --line-hi 25 --order 2 --plot demo.png
