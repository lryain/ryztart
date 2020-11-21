#!/bin/sh

REVISION=$(git rev-list HEAD --count)
sed -i "s/version_minor = .*/version_minor = $REVISION/" app.ini

rm -rf modules/*/__pycache__
rm files.info
rm files.sha1

BRANCH=$(git branch --show-current)

FILES=$(git ls-tree -r $BRANCH --name-only  modules/ | sort)
for file in $FILES
do
	stat --format='%n %s %Y' $file >> files.info
	sha1sum $file >> files.sha1
done

FILES=$(git ls-tree -r $BRANCH --name-only  data/ | sort)
for file in $FILES
do
	stat --format='%n %s %Y' $file >> files.info
	sha1sum $file >> files.sha1
done

git add app.ini
git add files.info
git add files.sha1

