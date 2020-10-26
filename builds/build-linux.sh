#!/bin/bash

PYTHON_VERSION="3.8"
APPIMAGE="python3.8.6-cp38-cp38-manylinux2014_x86_64.AppImage"

rm -rf RyZtart.mojo/data/noarch/*

if [ ! -d "MojoSetup-Bins" ]
then
	git clone https://github.com/OutOfOrder/MojoSetup-Bins.git
	rm -rf MojoSetup-Bins/example
else
	cd MojoSetup-Bins
	git pull
	cd ..
fi


if [ ! -f $APPIMAGE ]
then
	wget https://github.com/niess/python-appimage/releases/download/python$PYTHON_VERSION/$APPIMAGE
	chmod a+x $APPIMAGE
fi

./$APPIMAGE --appimage-extract 
mv squashfs-root RyZtart.mojo/data/noarch/python$PYTHON_VERSION

echo "#!/bin/bash" > RyZtart.mojo/data/noarch/ryztart
echo "LD_LIBRARY_PATH=. python$PYTHON_VERSION/AppRun -X pycache_prefix=cache ryztart.py $*" >> RyZtart.mojo/data/noarch/ryztart
chmod a+x RyZtart.mojo/data/noarch/ryztart

cp -r ../modules RyZtart.mojo/data/noarch/
cp -r ../data RyZtart.mojo/data/noarch/
cp ../ryztart.py RyZtart.mojo/data/noarch/
cp ../VERSION RyZtart.mojo/data/noarch/
cp libffi.so.6 RyZtart.mojo/data/noarch/

cd RyZtart.mojo/data/noarch/
PYTHONHOME="python$PYTHON_VERSION/opt/python$PYTHON_VERSION"
PIP="./python$PYTHON_VERSION/opt/python$PYTHON_VERSION/bin/pip$PYTHON_VERSION"
$PIP install -U pip
$PIP install -r ../../../../requirements.txt
$PIP install ../../../whl/*linux_x86_64.whl
$PIP install -r ../../../../requirements-linux.txt

cd ../../../
MojoSetup-Bins/bin/mojosetup-package RyZtart.mojo

mv setup.sh RyZtart.bin
./RyZtart.bin

exit




 2199  wget https://github.com/niess/python-appimage/releases/download/\\npython3.8/python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage
 2201  wget https://github.com/niess/python-appimage/releases/download/\\npython3.8/python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage
 2202  ./python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage --appimage-extract
 2204  ./python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage --appimage-extract
 2305  wget https://github.com/niess/python-appimage/releases/download/\\npython3.8/python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage
 2308  ./python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage -appimage-extract
 2309  ./python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage --appimage-extract
 2454  wget https://github.com/niess/python-appimage/releases/download/\\npython3.8/python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage\nchmod +x python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage
 2455  ./python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage --appimage-extract\nmv squashfs-root python3.8\nrm -f python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage\n\nexport PATH="$(pwd)/python3.8/usr/bin:$PATH"
 2469  wget https://github.com/niess/python-appimage/releases/download/\\npython3.8/python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage
 2471  ./python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage --appimage-extract\nmv squashfs-root python3.8\nrm -f python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage\n\nexport PATH="$(pwd)/python3.8/usr/bin:$PATH"./python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage --appimage-extract\nmv squashfs-root python3.8\nrm -f python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage\n\nexport PATH="$(pwd)/python3.8/usr/bin:$PATH"
 2472  ./python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage --appimage-extract\nmv squashfs-root python3.8\nrm -f python3.8.5-cp38-cp38-manylinux1_x86_64.AppImage\n\nexport PATH="$(pwd)/python3.8/usr/bin:$PATH"
