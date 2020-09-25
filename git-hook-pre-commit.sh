#!/bin/sh

REVISION=$(git rev-list HEAD --count)
echo "$REVISION" > VERSION
find modules -type f -exec stat --format='%n %s %Y' '{}' + > files.info
find data -type f -exec stat --format='%n %s %Y' '{}' + >> files.info

git add VERSION
git add files.info

#git status -s --porcelain=1 -uno > .last_commited_files
#git add .last_commited_files

