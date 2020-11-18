#!/bin/sh

REVISION=$(git rev-list HEAD --count)
sed -i "s/version_minor = .*/version_minor = $REVISION/" app.ini

rm -rf modules/*/__pycache__
find modules -type f -exec stat --format='%n %s %Y' '{}' + > files.info
find data -type f -exec stat --format='%n %s %Y' '{}' + >> files.info

find modules -type f -exec sha1sum '{}' + > files.sha1
find data -type f -exec sha1sum '{}' + >> files.sha1

git add app.ini
git add files.info
git add files.sha1

