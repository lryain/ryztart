Name "RyZtart"
Icon "icon.ico"
OutFile "..\RyZtart\RyZtart.exe"

ShowInstDetails hide
SilentInstall silent
ShowUninstDetails hide
SilentUnInstall silent

RequestExecutionLevel user


!define MUI_ICON "icon.ico"
!define MUI_UNICON "icon.ico"


Section 
  SetOutPath "$R0"
  ExecWait 'python\python -X pycache_prefix=cache ryztart.py'
SectionEnd
