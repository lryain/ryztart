#!/bin/bash

APPIMAGE="python3.8.6-cp38-cp38-manylinux2014_x86_64.AppImage"

rm -rf RyZtart
mkdir RyZtart

if [ ! -f $APPIMAGE ]
then
	wget https://github.com/niess/python-appimage/releases/download/python$PYTHON_VERSION/$APPIMAGE
	chmod a+x $APPIMAGE
fi

./$APPIMAGE --appimage-extract 
mv squashfs-root RyZtart/python

PYTHONHOME="python$PYTHON_VERSION/opt/python$PYTHON_VERSION"
PIP="./python$PYTHON_VERSION/opt/python$PYTHON_VERSION/bin/pip$PYTHON_VERSION"


echo "#!/bin/bash" > RyZtart/ryztart
echo "LD_LIBRARY_PATH=. python$PYTHON_VERSION/AppRun -X pycache_prefix=cache ryztart.py $*" >> RyZtart/ryztart
chmod a+x RyZtart.mojo/data/noarch/ryztart

cp -r ../modules RyZtart
cp -r ../data RyZtart
cp ../ryztart.py RyZtart
cp ../VERSION RyZtart
cp libffi.so.6 RyZtart

cd RyZtart
$PIP install -U pip
$PIP install -r ../../requirements.txt
$PIP install ../whl/*linux_x86_64.whl
$PIP install -r ../../requirements-linux.txt
cd ..

chmod a+x RyZtart/ryztart
makeself RyZtart ryztart.bin "RyZtart Ryzom Launcher" ./ryztart 
rm -rf ~/.cache/pip/
./ryztart.bin
