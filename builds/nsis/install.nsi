Name "RyZtart"
Icon "icon_install.ico"
OutFile "..\RyZtart\install.exe"

ShowInstDetails hide
SilentInstall silent
ShowUninstDetails hide
SilentUnInstall silent

RequestExecutionLevel user

!define MUI_ICON "icon_install.ico"
!define MUI_UNICON "icon_install.ico"


Section 
  SetOutPath "$R0"
  ExecWait 'python\python -X pycache_prefix=cache ryztart.py --install 1'
SectionEnd
