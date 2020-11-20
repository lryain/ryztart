#!/bin/bash
REVISION=$(git rev-list HEAD --count)
sed -i "s/version_minor = .*/version_minor = $REVISION/" app.ini

source env/bin/activate
python -X pycache_prefix=cache ryztart.py $*
