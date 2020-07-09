# -*- mode: python ; coding: utf-8 -*-

block_cipher = None


a = Analysis(['ryztart.py'],
			 pathex=['/home/ulukyn/MyCloud/Projets/Ryzom/ryztart'],
			 binaries=[],
			 datas=[
				('data/*', 'data'),
				('../modules/__init__.py', 'modules'),
				('../modules/module.py', 'modules'),
				('../modules/app/__init__.py', 'modules/app/'),
				('../modules/api/__init__.py', 'modules/api/'),
				('../modules/updater/__init__.py', 'modules/updater/'),
				('../modules/args_parser/__init__.py', 'modules/args_parser/'),
			],
			 hiddenimports=['gitlab', 'gitlab.v4', 'gitlab.v4.objects', 'Crypto',
				'Crypto.Hash', 'Crypto.Signature', 'Crypto.Signature.PKCS1_v1_5',  'Crypto.PublicKey.RSA', 'Crypto.Hash.SHA256', 'appdirs'],
			 hookspath=[],
			 runtime_hooks=[],
			 excludes=[],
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
		  console=True )
coll = COLLECT(exe,
			   a.binaries,
			   a.zipfiles,
			   a.datas,
			   strip=False,
			   upx=True,
			   upx_exclude=[],
			   name='ryztart')
