#!/bin/sh

REVISION=$(git rev-list HEAD --count)
echo "0.$REVISION" > VERSION
git add VERSION
git status -s --porcelain=1 -uno > .last_commited_files
git add .last_commited_files

