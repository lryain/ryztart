from .installer import KyssInstaller
try:
	from .window import KyssTkWindow, KyssProgressBar
except Exception as e:
	print(e)
	KyssTkWindow = None
	KyssProgressBar = None

