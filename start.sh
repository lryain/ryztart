#!/bin/sh
cp ~/MyCloud/Projets/Ryzom/ryztart/ryztart.py .
source env/bin/activate
python -X pycache_prefix=cache ryztart.py --skip-update 1 $*
