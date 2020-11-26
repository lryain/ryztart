#!/bin/sh

REVISION=$(git rev-list HEAD --count)
sed -i "s/version_minor = .*/version_minor = $REVISION/" data/app.ini

rm -rf modules/*/__pycache__
rm files.info
rm files.sha1

BRANCH=$(git branch --show-current)


CHECK=$(git status -s ryztart.py)
if [[ ${CHECK:0:1} == "M" ]]
then
	echo REVISION > data/update/ryztart.pyv
	cp ryztart.py data/update/ryztart.py
fi

CHECK=$(git status -s self_updater.py)
if [[ ${CHECK:0:1} == "M" ]]
then
	echo REVISION > data/update/self_updater.pyv
	cp self_updater.py data/update/self_updater.py
fi
git add data/update/*


FILES=$(git ls-tree -r $BRANCH --name-only  modules/ | sort)
for file in $FILES
do
	stat --format="%n %s %Y" $file >> files.info
	sha1sum $file >> files.sha1
done

FILES=$(git ls-tree -r $BRANCH --name-only  data/ | sort)
for file in $FILES
do
	stat --format="%n %s %Y" $file >> files.info
	sha1sum $file >> files.sha1
done

git add data/app.ini
git add files.info
git add files.sha1

