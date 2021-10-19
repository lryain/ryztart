#!/bin/bash

source kyss/dev/unix/utils.sh

cn $Cyan "Cleaning previous python venv..."
rm -rf env
c $Green "OK"

cn $Cyan "Installing python venv..."
python3 -m venv env
source env/bin/activate
c $Green "OK"

cn $Cyan "Updating pip..."
pip install -U pip > /dev/null
c $Green "OK"

c $Cyan "Installaing generic dev packages..."

for package in $(cat kyss/dist/requirements-dev.txt)
do
	c $Green "  $package"
	pip install -U $package > /dev/null
done

if [[ "$OSTYPE" == "darwin"* ]]
then
	c $Cyan "Installing MacOS dev packages..."

	for package in $(cat kyss/dist/macos/requirements-dev.txt)
	do
		c $Green "  $package"
		pip install -U $package > /dev/null
	done
fi
else
	c $Cyan "Installing linux dev packages..."

	for package in $(cat kyss/dist/linux/requirements-dev.txt)
	do
		c $Green "  $package"
		pip install -U $package > /dev/null
	done
fi
echo ""
c $Purple "Yeah! You are ready to run the app using" $White "./dev.sh run"