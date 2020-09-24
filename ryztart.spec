# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

import sys
sys.modules['FixTk'] = None

import platform
if platform.system() == "Darwin":
	base_path = '/home/ulukyn/MyCloud/Projets/Ryzom/ryztart'
elif platform.system() == "Linux":
	base_path = '/home/ulukyn/MyCloud/Projets/Ryzom/ryztart'
else:
	base_path = 'E:\\RyzomGame\\Ryzom\\ryztart'

a = Analysis(['ryztart.py'],
			 pathex=[base_path],
			 binaries=[],
			 datas=[
				('data/*', 'data'),
				('VERSION', '.'),
				('../modules/__init__.py', 'modules'),
				('../modules/module.py', 'modules'),
				('../modules/api/*', 'modules/api/'),
				('../modules/app/*', 'modules/app/'),
				('../modules/args_parser/*', 'modules/args_parser/'),
				('../modules/installer/*', 'modules/installer/'),
				('../modules/news/*', 'modules/news/'),
				('../modules/ryzomcfg/*', 'modules/ryzomcfg/'),
				('../modules/updater/*', 'modules/updater/'),
			],
			 hiddenimports=['pyquery', 'gitlab', 'gitlab.v4', 'gitlab.v4.objects', 'Crypto',
				'Crypto.Hash', 'Crypto.Signature', 'Crypto.Signature.PKCS1_v1_5',  'Crypto.PublicKey.RSA', 'Crypto.Hash.SHA256', 'appdirs'],
			 hookspath=[],
			 runtime_hooks=[],
			 excludes=['cef', 'FixTk', 'tcl', 'tk', '_tkinter', 'tkinter', 'Tkinter'],
			 win_no_prefer_redirects=False,
			 win_private_assemblies=False,
			 cipher=block_cipher,
			 noarchive=False)
pyz = PYZ(a.pure, a.zipped_data,
			 cipher=block_cipher)
exe = EXE(pyz,
		  a.scripts,
		  [],
		  exclude_binaries=True,
		  name='ryztart',
		  debug=False,
		  bootloader_ignore_signals=False,
		  strip=False,
		  upx=True,
		  console=False )
coll = COLLECT(exe,
			   a.binaries,
			   a.zipfiles,
			   a.datas,
			   strip=False,
			   upx=True,
			   upx_exclude=[],
			   name='ryztart')
