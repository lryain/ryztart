#!/usr/bin/env bash

source kyss/dev/linux/utils.sh

header

action=$1
option=$2

function display_action_help {
	c $Black$OnYellow "Usage: $0 $action <option>"
	c $Yellow "List of actions for $action:"
}

if [[ ! -e config.sh ]]
then
	c $Black$OnRed"Warning!!! Missing config.sh. Please answer the questions to generate them"
	echo ""
	c $Cyan "What the name of your app (default are kyssapp.py)?"
	read appname
	echo "#!/bin/bash" > config.sh
	echo "" >> config.sh
	echo "APPNAME="${appname} >> config.sh
	echo ""
	c $Green "config.sh successfuly generated!"
	exit 0
fi

source config.sh

if [[ $action == "run" ]]
then
	source env/bin/activate
	shift
	python -OO -X pycache_prefix=.cache ${APPNAME}.py $*

elif [[ $action == "build" ]]
then
	
	if [[ $option == "linux" ]]
	then
		bash kyss/dist/linux/build.sh x86_64
		#bash kyss/dist/linux/build.sh i686
	elif [[ $option == "windows" ]]
	then
		bash kyss/dist/windows/build.sh amd64
		#bash kyss/dist/windows/build.sh win32
	else
		display_action_help
		c $Cyan " - linux  " $White "Build a package for Linux (.zip)"
		c $Cyan " - windows" $White "Build a package for Windows (.exe)"
	fi

elif [[ $action == "env" ]]
then
	#bash kyss/dev/linux/prepare_env.sh
	bash kyss/dev/linux/create_env.sh
else
	c $Black$OnYellow  "Usage: $0 <action> <option>"
	c $Yellow "List of actions :"
	c $Cyan  " - run  " $White "Start the app (Only works if you have installed venv with '$0 env')"
	c $Cyan  " - env  " $White "Create a python virtualenv and install all required packages"
	c $Cyan  " - build" $White "Build packages for distribution of your app"
	echo  ""
	c $Green  "Use $0 <action> without option to get the list of possibles options for the action"
fi
