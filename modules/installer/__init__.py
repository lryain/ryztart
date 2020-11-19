import platform
from .installer import Installer
if platform.system() == "Linux":
	from .window import InstallerWindow

