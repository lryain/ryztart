# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

import sys,os
import certifi
import platform
import shutil

# Linux only
if platform.system() == "Linux":
	shutil.copy(certifi.where(), "cacert.pem")

sys.modules['FixTk'] = None

os.environ['REQUESTS_CA_BUNDLE'] = "certifi/cacert.pem"

if platform.system() == "Darwin":
	base_path = ''
elif platform.system() == "Linux":
	base_path = '/home/ulukyn/repos/ryztart-dev'
else:
	base_path = 'E:\\RyzomGame\\Ryzom\\ryztart'

a = Analysis(['ryztart.py'],
	pathex=[base_path],
	binaries=[],
	datas=[],
	hiddenimports=['chevron', 'humanize', 'xml.etree', 'xml.etree.ElementTree', 'pyquery', 'gitlab', 'gitlab.v4', 'gitlab.v4.objects', 'Crypto',
		'Crypto.Hash', 'Crypto.Signature', 'Crypto.Signature.PKCS1_v1_5',  'Crypto.PublicKey.RSA', 'Crypto.Hash.SHA256', 'appdirs'],
	hookspath=[],
	runtime_hooks=[],
	excludes=['cef', 'FixTk', 'tcl', 'tk', '_tkinter', 'tkinter', 'Tkinter'],
	win_no_prefer_redirects=False,
	win_private_assemblies=False,
	cipher=block_cipher,
	noarchive=False)
	
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(pyz,
	a.scripts,
	[],
	exclude_binaries=True,
	name='ryztart',
	debug=False,
	bootloader_ignore_signals=False,
	strip=False,
	upx=True,
	console=False)

coll = COLLECT(exe,
	a.binaries,
	a.zipfiles,
	a.datas,
	strip=False,
	upx=True,
	upx_exclude=[],
	name='ryztart')




