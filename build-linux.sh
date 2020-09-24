#!/bin/bash
rm -rf build dist
source env/bin/activate

mv modules ..
if [ ! -f ryztart.spec ]
then
	pyinstaller --clean ryztart.py
else
	echo "Using SPEC"
	pyinstaller --clean ryztart.spec
fi
mv ../modules .

deactivate
cd dist/ryztart
./ryztart
