; Instalador de YT Descargador (Inno Setup 6)
; Compilar:  ISCC.exe /DMyAppVersion=1.1.0 installer.iss   (o usar build.ps1)

#ifndef MyAppVersion
  #define MyAppVersion "1.1.0"
#endif
#define MyAppName "YT Descargador"
#define MyAppExe "YT Descargador.exe"
#define MyAppURL "https://brandonyt1211.github.io/AppYoutube/"

[Setup]
AppId={{6F1E3C52-8A7B-4D3E-9C2A-5B7D1E0F4A21}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher=brandonyt1211
AppPublisherURL={#MyAppURL}
AppSupportURL=https://github.com/brandonyt1211/AppYoutube/issues
AppUpdatesURL=https://github.com/brandonyt1211/AppYoutube/releases
; Instalación por usuario: no pide permisos de administrador y el usuario elige la carpeta.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
DefaultDirName={autopf}\{#MyAppName}
DisableDirPage=no
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\{#MyAppExe}
UninstallDisplayName={#MyAppName}
SetupIconFile=assets\icon.ico
WizardStyle=modern
OutputDir=release
OutputBaseFilename=YT-Descargador-setup
Compression=lzma2/ultra64
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\YT Descargador\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExe}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM ""{#MyAppExe}"""; Flags: runhidden; RunOnceId: "KillApp"
