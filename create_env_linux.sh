echo "Please install gobject-introspection"
python3 -m venv env
source env/bin/activate
pip install --upgrade pip
pip install wheel
pip install appdirs
pip install psutil
pip install pyquery
pip install pycrypto
pip install python-gitlab
pip install PyGObject
pip install pywebview[gtk]

# Linux specific
pip install pyinstaller
