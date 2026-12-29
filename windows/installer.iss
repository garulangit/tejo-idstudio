; Compile from this folder using ISCC and a validated staging directory.
#ifndef Stage
#error Provide Stage
#endif
#ifndef OutputPath
#error Provide OutputPath
#endif
#ifndef BuildName
#error Provide BuildName
#endif
[Setup]
AppId={{86446407-63A8-4473-BC37-415FA600662E}
AppName=TJ ID Studio
AppVersion={#BuildName}
VersionInfoVersion=1.1.0.1
DefaultDirName={localappdata}\Programs\TJ ID Studio
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
OutputDir={#OutputPath}
OutputBaseFilename=TJ-ID-Studio-Setup-{#BuildName}
Compression=lzma2
SolidCompression=yes
SetupIconFile=..\build\studio.ico
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\TJ-ID-Studio.exe
CloseApplications=yes
[Files]
Source: "{#Stage}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
[Icons]
Name: "{autoprograms}\TJ ID Studio"; Filename: "{app}\TJ-ID-Studio.exe"
Name: "{autodesktop}\TJ ID Studio"; Filename: "{app}\TJ-ID-Studio.exe"
[Run]
Filename: "{app}\TJ-ID-Studio.exe"; Description: "Buka TJ ID Studio"; Flags: nowait postinstall skipifsilent
