#!/bin/bash

PYTHON_MAJOR_VERSION=3
PYTHON_MINOR_VERSION=7
PYTHON_SUB_VERSION=9

rm -rf build
mkdir build

cd build
curl https://www.python.org/ftp/python/$PYTHON_MAJOR_VERSION.$PYTHON_MINOR_VERSION.$PYTHON_SUB_VERSION/python-$PYTHON_MAJOR_VERSION.$PYTHON_MINOR_VERSION.$PYTHON_SUB_VERSION-embed-amd64.zip --output python.zip

mkdir python
cd python
unzip ../python.zip
echo "python$PYTHON_MAJOR_VERSION$PYTHON_MINOR_VERSION.zip
.

# Uncomment to run site.main() automatically
import site
" > python$PYTHON_MAJOR_VERSION$PYTHON_MINOR_VERSION._pth

curl https://bootstrap.pypa.io/get-pip.py -o get-pip.py

wine python.exe get-pip.py

CURRENT_PATH=$(pwd)
wine python.exe -m pip install --target $CURRENT_PATH/Lib/site-packages -r ../../../requirements.txt

cd ..
mkdir RyZtart
mv python RyZtart/python
cp -r ../../modules RyZtart
cp -r ../../data RyZtart
cp ../../ryztart.py RyZtart
cp ../../self_updater.py RyZtart
cp ../../app.ini RyZtart
cp ../win-tools/zenity.exe RyZtart

cd RyZtart
makensis ../../nsis/start.nsi
mv ../../nsis/RyZtart.exe .
7z a -m0=lzma ../Installer.7z *
cd ..

cat ../win-tools/7zsd_LZMA_Dialogs.sfx ../nsis/config.txt Installer.7z > ryztart_installer.exe

cp ryztart_installer.exe ~/Cloud
