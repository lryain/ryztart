#!/bin/bash

rm -rf RyZtart
mkdir RyZtart

cp -r win-python3.8 RyZtart/python
cp -r ../modules RyZtart
cp -r ../data RyZtart
cp ../ryztart.py RyZtart
cp ../VERSION RyZtart

makensis nsis/install.nsi
makensis nsis/start.nsi

rm Installer.7z
cd RyZtart
7z a ../Installer.7z *
cd ..

cat win-sfx/7zSD.sfx nsis/config.txt Installer.7z > ryztart.exe
