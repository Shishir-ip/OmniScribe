[Setup]
AppId={{D4A9F6C2-3B7E-4F15-9C8D-6E2A1B5F0D94}
AppName=OmniScribe
AppVersion=1.3.0
AppVerName=OmniScribe 1.3.0
AppPublisher=Shishir-ip
AppPublisherURL=https://github.com/Shishir-ip/OmniScribe
AppSupportURL=https://github.com/Shishir-ip/OmniScribe/issues
DefaultDirName={localappdata}\Programs\OmniScribe
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=OmniScribeSetup-1.3.0
SetupIconFile=omniscribe.ico
UninstallDisplayIcon={app}\OmniScribe.exe
UninstallDisplayName=OmniScribe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
CloseApplications=yes
AppMutex=OmniScribe_SingleInstance

[Files]
Source: "dist\OmniScribe.exe"; DestDir: "{app}"; Flags: ignoreversion

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; Flags: unchecked

[Icons]
Name: "{userprograms}\OmniScribe"; Filename: "{app}\OmniScribe.exe"
Name: "{userdesktop}\OmniScribe"; Filename: "{app}\OmniScribe.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\OmniScribe.exe"; Parameters: "--background"; Description: "Launch OmniScribe in background"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{cmd}"; Parameters: "/C taskkill /IM OmniScribe.exe /F"; Flags: runhidden; RunOnceId: "KillOmniScribe"
