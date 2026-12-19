[Setup]
AppId=CentralIAStudio.Desktop
AppName=Central IA Studio
AppVersion=0.8.0
DefaultDirName={localappdata}\Programs\Central IA Studio
DisableDirPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\work\desktop-output
OutputBaseFilename=CentralIAStudio-Setup-0.8.0-x64
UninstallDisplayIcon={app}\CentralDesktop.exe
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
DisableProgramGroupPage=yes
[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
[Files]
Source: "..\work\desktop-stage\CentralIAStudio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\work\WebView2-x64.exe"; Flags: dontcopy
[Tasks]
Name: "desktopicon"; Description: "Criar atalho na área de trabalho"; Flags: unchecked
[Icons]
Name: "{userprograms}\Central IA Studio"; Filename: "{app}\CentralDesktop.exe"
Name: "{userdesktop}\Central IA Studio"; Filename: "{app}\CentralDesktop.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\CentralDesktop.exe"; Description: "Abrir Central IA Studio"; Flags: nowait postinstall skipifsilent
[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  Result := '';
  ExtractTemporaryFile('WebView2-x64.exe');
  if not Exec(ExpandConstant('{tmp}\WebView2-x64.exe'), '/silent /install', '', SW_HIDE, ewWaitUntilTerminated, Code) then
    Result := 'Falha ao iniciar o instalador do WebView2.'
  else if Code <> 0 then
    Result := 'Falha ao preparar o WebView2. Código ' + IntToStr(Code);
end;
