#!/bin/bash

PYTHON_VERSION="3.8"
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

PYTHONHOME="python/opt/python$PYTHON_VERSION"
PIP="./python/opt/python$PYTHON_VERSION/bin/pip$PYTHON_VERSION"

echo "#!/bin/bash" > RyZtart/install
echo "LD_LIBRARY_PATH=. python/AppRun -X pycache_prefix=cache ryztart.py --install 1" >> RyZtart/install
chmod a+x RyZtart/install

cp -r ../modules RyZtart
cp -r ../data RyZtart
cp ../ryztart.py RyZtart
cp ../self_updater.py RyZtart
cp ../app.ini RyZtart
cp libffi.so.6 RyZtart

cp linux-tools/Ryztart.desktop RyZtart

cd RyZtart

rm -rf modules/__pycache__/
rm -rf modules/*/__pycache__/

$PIP install -U pip
$PIP install -r ../../requirements.txt
$PIP install ../whl/*linux_x86_64.whl
$PIP install -r ../../requirements-linux.txt
cd ..

chmod a+x RyZtart/ryztart
rm ryztart_installer.run.gz
makeself RyZtart ryztart_installer.run "RyZtart Ryzom Launcher" ./install --install 1
rm -rf RyZtart
chmod a+x ryztart_installer.run
zip -0 ryztart_installer.zip ryztart_installer.run

