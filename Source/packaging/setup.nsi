Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
!include "LogicLib.nsh"
Name "@NAME@"
OutFile "@OUT@"
InstallDir "$LOCALAPPDATA\Programs\@NAME@"
RequestExecutionLevel user
SetCompressor /SOLID lzma
SetCompressorDictSize 16
SetOverwrite on
ShowInstDetails show
ShowUninstDetails show
BrandingText "@NAME@  /  Windows x64"
VIProductVersion "1.1.3.0"
VIAddVersionKey "ProductName" "@NAME@"
VIAddVersionKey "FileDescription" "@NAME@ Installer"
VIAddVersionKey "FileVersion" "1.1.3"
VIAddVersionKey "LegalCopyright" "Local project build"
!define MUI_ICON "@STAGE@/icon.ico"
!define MUI_UNICON "@STAGE@/icon.ico"
!define MUI_WELCOMEPAGE_TITLE "Install @NAME@"
!define MUI_WELCOMEPAGE_TEXT "Install @NAME@ for the current Windows user.$\r$\n$\r$\nPython and the compiled Rust engine are included. No separate developer tools are required.$\r$\n$\r$\nClose any running copy before you continue."
!define MUI_FINISHPAGE_RUN "$INSTDIR\@NAME@.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Start @NAME@"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_OK|MB_ICONSTOP "This build requires 64-bit Windows."
    Abort
  ${EndIf}
  StrCpy $INSTDIR "$LOCALAPPDATA\Programs\@NAME@"
FunctionEnd

Section "Install"
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  File /r "@STAGE@/*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateDirectory "$SMPROGRAMS\@NAME@"
  CreateShortcut "$SMPROGRAMS\@NAME@\@NAME@.lnk" "$INSTDIR\@NAME@.exe"
  CreateShortcut "$SMPROGRAMS\@NAME@\@NAME@ in browser.lnk" "$INSTDIR\@NAME@.exe" "--browser"
  CreateShortcut "$DESKTOP\@NAME@.lnk" "$INSTDIR\@NAME@.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\@NAME@" "DisplayName" "@NAME@"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\@NAME@" "DisplayVersion" "1.1.3"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\@NAME@" "DisplayIcon" "$INSTDIR\@NAME@.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\@NAME@" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\@NAME@" "NoModify" 1
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\@NAME@" "NoRepair" 1
SectionEnd

Section "Uninstall"
  SetShellVarContext current
  Delete "$SMPROGRAMS\@NAME@\@NAME@.lnk"
  Delete "$SMPROGRAMS\@NAME@\@NAME@ in browser.lnk"
  RMDir "$SMPROGRAMS\@NAME@"
  Delete "$DESKTOP\@NAME@.lnk"
  Delete "$INSTDIR\@NAME@.exe"
  Delete "$INSTDIR\icon.ico"
  Delete "$INSTDIR\WebView2Loader.dll"
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\runtime"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\@NAME@"
SectionEnd
