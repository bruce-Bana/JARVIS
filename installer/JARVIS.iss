#define AppName "JARVIS"
#define AppVersion "1.3.0"
#define AppPublisher "Bruce Bana"
#define AppURL "https://github.com/bruce-Bana/JARVIS"
#define AppExe "JARVIS.exe"

[Setup]
AppId={{A6D1E2E9-AB5D-4F88-9A3D-0B4D5C1A2026}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}/issues
AppUpdatesURL={#AppURL}/releases
DefaultDirName={localappdata}\Programs\JARVIS
DefaultGroupName=JARVIS
UninstallDisplayIcon={app}\{#AppExe}
UninstallFilesDir={app}\Uninstall
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
OutputDir=..\release
OutputBaseFilename=JARVIS-Setup-x64
VersionInfoVersion=1.3.0.0
VersionInfoCompany={#AppPublisher}
VersionInfoDescription=JARVIS Native Desktop Assistant Setup
VersionInfoProductName=JARVIS
VersionInfoProductVersion={#AppVersion}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
WizardSizePercent=110
WizardResizable=no
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
UsePreviousAppDir=yes
UsePreviousGroup=yes
UsePreviousTasks=yes
SetupLogging=yes
CloseApplications=no
RestartApplications=no
Uninstallable=yes
ShowLanguageDialog=no
SetupMutex=JARVISInstallerMutex

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: checkedonce

[Files]
Source: "..\dist\JARVIS\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\JARVIS"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"
Name: "{group}\Uninstall JARVIS"; Filename: "{uninstallexe}"
Name: "{autodesktop}\JARVIS"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\setup_wizard.exe"; Description: "Check this PC and install only missing JARVIS components"; Flags: postinstall nowait skipifsilent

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

    { First install only: never overwrite existing credentials or settings. }
    if not FileExists(UserEnvFile) then
      FileCopy(ExpandConstant('{app}\.env.example'), UserEnvFile, False);

    if not FileExists(UserJsonFile) then
      FileCopy(ExpandConstant('{app}\config.example.json'), UserJsonFile, False);
  end;
end;
