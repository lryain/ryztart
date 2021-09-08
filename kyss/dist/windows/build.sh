#!/bin/bash

# ###
# This script will generate the installation packages (an installer.exe) for Windows systems from Linux
# The only accepted parameter are : 32 or amd64
# ###

source kyss/dist/windows/config.sh
source dist/build-config.sh

MODE=$1
KYSS=kyss/dist/windows
Package_name=$(capitalize_first ${PACKAGE_NAME})

cd build 


# rm "/home/ulukyn/.wine/drive_c/users/ulukyn/Local Settings/Application Data/pip/" -rf
echo "Downloading https://www.python.org/ftp/python/${PYTHON_FULL_VERSION}/python-${PYTHON_FULL_VERSION}-embed-${MODE}.zip"
curl https://www.python.org/ftp/python/${PYTHON_FULL_VERSION}/python-${PYTHON_FULL_VERSION}-embed-${MODE}.zip --output python.zip

rm -rf python
mkdir python
cd python
ls ..
unzip ../python.zip
echo "python"${PYTHON_VERS}".zip
.

# Uncomment to run site.main() automatically
import site
" > python${PYTHON_VERS}._pth

curl https://bootstrap.pypa.io/get-pip.py -o get-pip.py

echo "wine python.exe get-pip.py"
#~/.PlayOnLinux/wine/linux-amd64/5.16/bin/wine python.exe get-pip.py
wine python.exe get-pip.py

CURRENT_PATH=$(pwd)
echo "wine python.exe -m pip install --target ${CURRENT_PATH}/Lib/site-packages -r ../../kyss/dist/requirements.txt"
#~/.PlayOnLinux/wine/linux-amd64/5.16/bin/wine python.exe -m pip install --target ${CURRENT_PATH}/Lib/site-packages --upgrade -r ../../kyss/dist/requirements.txt
wine python.exe -m pip install --target ${CURRENT_PATH}/Lib/site-packages --upgrade -r ../../kyss/dist/requirements.txt
#~/.PlayOnLinux/wine/linux-amd64/5.16/bin/wine python.exe -m pip install --target ${CURRENT_PATH}/Lib/site-packages --upgrade -r ../../kyss/dist/windows/requirements.txt
wine python.exe -m pip install --target ${CURRENT_PATH}/Lib/site-packages --upgrade -r ../../kyss/dist/windows/requirements.txt

cd ..
rm -rf APP
mkdir APP
mv python APP/python
cp -r ../app APP
cp ../${PACKAGE_NAME}.py APP
cp ../${KYSS}/bin/zenity.exe APP

makensis -NOCD -DGenericProduct=${Package_name} -DExecutable=${Package_name}.exe ../${KYSS}/nsis/start.nsi
mv ${Package_name}.exe APP
#cp ../${KYSS}/bin/MicrosoftEdgeWebview2Setup.exe APP
makensis -NOCD -DGenericProduct=${Package_name} -DExecutable=${Package_name} -DDataDir=../${KYSS}/nsis/ ../${KYSS}/nsis/install.nsi

### AD
#cd APP
#7z a -m0=lzma ../ryztart_installer.7z *
#cd ..

#cat ../${KYSS}/bin/7zsd_LZMA_Dialogs_i386.sfx ../${KYSS}/nsis/config.txt ryztart_installer.7z > ryztart_installer_${MODE}.exe

cp ${Package_name}Installer.exe ~/Cloud
cp ${Package_name}Installer.exe /media/WebMe/www/me/www/ryztart_installer_amd64.exe
