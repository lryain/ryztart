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

# Prefer 3.12, matching the python-build-standalone version players actually
# get from kyss's own bootstrap (step_update_base) -- some dependencies
# (Ryzom Forgery's assimp-py, pulled in as a MODULES package) only ship
# precompiled wheels up to 3.13, and a newer interpreter (e.g. a distro's
# bleeding-edge python3) silently falls back to building them from source,
# which fails outright for packages whose sdist doesn't bundle their native
# submodules. Falls back to whatever's available if 3.12/3.13 aren't found.
if command -v python3.12 >/dev/null 2>&1
then
	PYTHON=python3.12
elif command -v python3.13 >/dev/null 2>&1
then
	PYTHON=python3.13
elif command -v python3 >/dev/null 2>&1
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
	if [[ ! -d ".venv" ]]
	then
		echo "Creating Python Virtual env:"
		"$PYTHON" -m venv .venv/
		echo "DONE"
	fi
	echo "Upgrading Pip:"
	. .venv/bin/activate
	pip install -U pip
	echo "Installing Kyss:"
	if [[ -d "../kyss/" ]]
	then
		pip install -e '../kyss[DIST]'
	else
		pip install 'git+https://gitlab.com/ulukyn/kyss.git#egg=kyss[DIST]'
	fi
	kyss env packages
}

if [[ ! -d ".venv" ]]
then
	setup_env
fi

. .venv/bin/activate

if [[ $action == "run" ]]
then
	shift
	kyss run $*
else
	kyss $*
fi
