#define AppName "JARVIS"
#define AppVersion "1.0.0"
#define AppPublisher "Bruce Bana"
#define AppURL "https://github.com/bruce-Bana/JARVIS"
#define AppExe "orb_gui.exe"

[Setup]
AppId={{A6D1E2E9-AB5D-4F88-9A3D-0B4D5C1A2026}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
DefaultDirName={localappdata}\Programs\JARVIS
DefaultGroupName=JARVIS
UninstallDisplayIcon={app}\{#AppExe}
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
OutputDir=..\release
OutputBaseFilename=JARVIS-Setup-x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
SetupLogging=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "..\dist\JARVIS\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\.env.example"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\config.example.json"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\JARVIS Orb"; Filename: "{app}\orb_gui.exe"; WorkingDir: "{app}"
Name: "{group}\JARVIS Dashboard"; Filename: "{app}\jarvis_multi.exe"; Parameters: "--no-browser"; WorkingDir: "{app}"
Name: "{group}\JARVIS CLI"; Filename: "{app}\jarvis_multi.exe"; Parameters: "--cli"; WorkingDir: "{app}"
Name: "{group}\Uninstall JARVIS"; Filename: "{uninstallexe}"
Name: "{autodesktop}\JARVIS"; Filename: "{app}\orb_gui.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\orb_gui.exe"; Description: "Launch JARVIS"; Flags: postinstall nowait skipifsilent

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  UserConfigDir: String;
  UserEnvFile: String;
  UserJsonFile: String;
begin
  if CurStep = ssPostInstall then
  begin
    UserConfigDir := ExpandConstant('{userappdata}\JARVIS');
    UserEnvFile := UserConfigDir + '\.env';
    UserJsonFile := UserConfigDir + '\config.json';
    if not DirExists(UserConfigDir) then
      ForceDirectories(UserConfigDir);
    if not FileExists(UserEnvFile) then
      FileCopy(ExpandConstant('{app}\.env.example'), UserEnvFile, False);
    if not FileExists(UserJsonFile) then
      FileCopy(ExpandConstant('{app}\config.example.json'), UserJsonFile, False);
  end;
end;
