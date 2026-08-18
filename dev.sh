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

# Resolve the script's real location, following symlinks, so it always
# runs from the project directory regardless of how it was invoked.
SOURCE="${BASH_SOURCE[0]}"
while [ -h "$SOURCE" ]; do
	DIR="$(cd -P "$(dirname "$SOURCE")" >/dev/null 2>&1 && pwd)"
	SOURCE="$(readlink "$SOURCE")"
	[[ $SOURCE != /* ]] && SOURCE="$DIR/$SOURCE"
done
DIR="$(cd -P "$(dirname "$SOURCE")" >/dev/null 2>&1 && pwd)"
cd "$DIR"

action=${1:-run}
option=$2

# Prefer python3 (the only name guaranteed to exist on macOS/most Linux
# distros), fall back to python if that's all there is.
if command -v python3 >/dev/null 2>&1
then
	PYTHON=python3
elif command -v python >/dev/null 2>&1
then
	PYTHON=python
else
	echo "Error: no python3 or python found in PATH" >&2
	exit 1
fi

setup_env() {
	if [[ ! -d ".env" ]]
	then
		echo "Creating Python Virtual env:"
		"$PYTHON" -m venv .env/
		echo "DONE"
	fi
	echo "Upgrading Pip:"
	. .env/bin/activate
	pip install -U pip
	echo "Installing Kyss:"
	if [[ -d "../kyss/" ]]
	then
		pip install -e ../kyss[DIST]
	else
		pip install 'git+https://gitlab.com/ulukyn/kyss.git#egg=kyss[DIST]'
	fi
	kyss env packages
}

if [[ ! -d ".env" ]]
then
	setup_env
fi

if [[ $action == "run" ]]
then
	. .env/bin/activate
	shift
	kyss run $*
elif [[ $action == "env" ]]
then
	setup_env
fi
