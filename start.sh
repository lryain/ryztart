#!/bin/bash
source env/bin/activate
python -X pycache_prefix=cache ryztart.py --skip-update 1 $*
