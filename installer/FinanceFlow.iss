#ifndef AppVersion
  #define AppVersion "2.0.0"
#endif

[Setup]
AppId={{E154FBB5-B371-4BCF-9AD8-8078BBF36872}
AppName=FinanceFlow
AppVersion={#AppVersion}
AppPublisher=vevivo
AppPublisherURL=https://github.com/popa-vevivo/FinanceFlow
AppSupportURL=https://github.com/popa-vevivo/FinanceFlow/issues
DefaultDirName={localappdata}\Programs\FinanceFlow
DefaultGroupName=FinanceFlow
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
WizardStyle=modern
LicenseFile=..\LICENSE
OutputDir=..\artifacts
OutputBaseFilename=FinanceFlow-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\FinanceFlow.exe
CloseApplications=yes
RestartApplications=no
SetupLogging=yes

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\FinanceFlow\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "RELEASE_NOTES.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\FinanceFlow"; Filename: "{app}\FinanceFlow.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\FinanceFlow"; Filename: "{app}\FinanceFlow.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\FinanceFlow.exe"; Description: "{cm:LaunchProgram,FinanceFlow}"; Flags: nowait postinstall skipifsilent

; User data in the home directory is deliberately outside installer ownership.
; Do not add .financeflow to UninstallDelete: upgrades and removal must preserve it.
