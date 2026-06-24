#!/usr/bin/env bash
########################################################################
#     ┏┓┏━┓━━━━━━━━━━━━━
#     ┃┃┃┏┛━━━━━━━━━━━━━
#     ┃┗┛┛━┏┓━┏┓┏━━┓┏━━┓
#     ┃┏┓┃━┃┃━┃┃┃━━┫┃━━┫
#     ┃┃┃┗┓┃┗━┛┃┣━━┃┣━━┃
#     ┗┛┗━┛┗━┓┏┛┗━━┛┗━━┛
#     ━━━━━┏━┛┃━━━━━━━━━
#     ━━━━━┗━━┛━━━━━━━━━
#
# This file is part of the Kyss project (https://gitlab.com/ulukyn/kyss).
# Copyright (c) 2020 Nuno Gonçalves (Ulukyn).
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, version 3.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
# General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <http://www.gnu.org/licenses/>.
#

action=$1
option=$2

if [[ ! -d "env" ]]
then
	action="env"
fi

if [[ $action == "run" ]]
then
	. env/bin/activate
	shift
	kyss run $*
elif [[ $action == "env" ]]
then
	if [[ ! -d "env" ]]
	then
		echo "Creating Python Virtual env:"
		python -m venv env/
		echo "DONE"
	fi
	echo "Upgrading Pip:"
	. env/bin/activate
	pip install -U pip
	echo "Installing Kyss:"
	if [[ -d "../kyss/" ]]
	then
		pip install -e ../kyss[DIST]
	else
		pip install  'git+https://gitlab.com/ulukyn/kyss.git#egg=kyss[DIST]'
	fi
	kyss env packages
fi
