#define AppName "JARVIS"
#define AppVersion "0.1.0"
#define AppPublisher "JARVIS"
#define AppExeName "JARVIS.exe"

[Setup]
AppId={{A128E13E-F516-40EE-8CEE-393384BAA418}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={localappdata}\Programs\JARVIS
DefaultGroupName=JARVIS
UninstallDisplayIcon={app}\{#AppExeName}
SetupIconFile=..\assets\jarvis.ico
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=JARVIS-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
CloseApplications=yes
RestartApplications=no
DisableProgramGroupPage=yes

[Tasks]
Name: "desktopicon"; Description: "Kreiraj ikonu na radnoj površini"; GroupDescription: "Dodatni prečaci:"; Flags: unchecked

[Files]
Source: "..\dist\JARVIS\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\JARVIS"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\{#AppExeName}"
Name: "{autodesktop}\JARVIS"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Pokreni JARVIS"; Flags: postinstall nowait skipifsilent
