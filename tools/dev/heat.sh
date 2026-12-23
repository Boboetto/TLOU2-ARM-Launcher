#!/bin/bash
# heat.sh <seconds>: temperature guard of the tests, see heat.py (the old one, which put everything into Eco: heat-old.sh)
exec python3 -I ${TLOU2_SCRATCH:-$HOME/Progetti/TLOU2-ARM/work/s}/heat.py "$1"
