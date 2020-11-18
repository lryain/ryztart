#!/bin/bash
REVISION=$(git rev-list HEAD --count)
sed -i "s/version_minor = .*/version_minor = $REVISION/" app.ini

rsync -a --exclude build --exclude __pycache__ --exclude builds/RyZtart --exclude dist --exclude env  --exclude .git --exclude t.py ../ryztart-dev/ .
source env/bin/activate
python -X pycache_prefix=cache ryztart.py $*
