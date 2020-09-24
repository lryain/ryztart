rmdir /s /q build
rmdir /s /q dist
move modules ..
pyinstaller --noconsole --clean ryztart.spec

move ../modules .

cd dist/ryztart
./ryztart

pause
