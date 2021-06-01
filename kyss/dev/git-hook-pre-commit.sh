#!/bin/sh

REVISION=$(git rev-list HEAD --count)
sed -i "s/version_minor = .*/version_minor = $REVISION/" data/app.ini
git add data/app.ini

rm -rf modules/*/__pycache__
mv files.info files.info.last
mv files.sha1 files.sha1.last

BRANCH=$(git branch --show-current)

CHECK=$(git status -s ryztart.py)
if [[ ${CHECK:0:1} == "M" ]]
then
	echo $REVISION > data/update/ryztart.pyv
	cp ryztart.py data/update/ryztart.py
fi

CHECK=$(git status -s self_updater.py)
if [[ ${CHECK:0:1} == "M" ]]
then
	echo $REVISION > data/update/self_updater.pyv
	cp self_updater.py data/update/self_updater.py
fi

CHECK=$(git status -s kyss.py)
if [[ ${CHECK:0:1} == "M" ]]
then
	echo $REVISION > data/update/kyss.pyv
	cp kyss.py data/update/kyss.py
fi

git add data/update/*


FILES=$(find modules/ | sort)
for file in $FILES
do
	if [[ -f  $file ]]
	then
		CHECK=$(git status -s $file)
		if [[ ${CHECK:0:2} == " M" ]] || [[ ${CHECK:0:2} == "A " ]]
		then
			grep $file files.info.last >> files.info
			grep $file files.sha1.last >> files.sha1
		elif [[ ${CHECK:0:2} != "??" ]]
		then
			echo "$file - ${CHECK:0:2}" 
			stat --format="%n %s %Y" $file >> files.info
			sha1sum $file >> files.sha1
		fi
	fi
done

FILES=$(find data/ | sort)
for file in $FILES
do
	if [[ -f  $file ]]
	then
		CHECK=$(git status -s $file)
		if [[ ${CHECK:0:2} == " M" ]] || [[ ${CHECK:0:2} == "A " ]]
		then
			grep $file files.info.last >> files.info
			grep $file files.sha1.last >> files.sha1
		elif [[ ${CHECK:0:2} != "??" ]]
		then
			echo "$file - ${CHECK:0:2}" 
			stat --format="%n %s %Y" $file >> files.info
			sha1sum $file >> files.sha1
		fi
	fi
done

git add files.info
git add files.sha1
rm files.info.last
rm files.sha1.last

