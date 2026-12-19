[Setup]
AppId=CentralIAStudio.Desktop
AppName=Central IA Studio
AppVersion=0.8.0
DefaultDirName={localappdata}\Programs\Central IA Studio
DisableDirPage=no
DisableWelcomePage=no
InfoBeforeFile=Qwen-LICENSE.txt
AllowUNCPath=no
AppPublisher=Central IA Studio
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir=..\work\desktop-output
OutputBaseFilename=CentralIAStudio-Setup-0.8.0-x64
UninstallDisplayIcon={app}\CentralDesktop.exe
SetupIconFile=..\work\central.ico
Compression=lzma2/normal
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
function HasWebView2: Boolean;
var
  Version: String;
  Key: String;
begin
  Key := 'Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';
  Result := (RegQueryStringValue(HKLM32, Key, 'pv', Version) or
             RegQueryStringValue(HKCU, Key, 'pv', Version)) and
            (Version <> '') and (Version <> '0.0.0.0');
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
  ReleaseNumber: Cardinal;
begin
  Result := '';
  if not RegQueryDWordValue(HKLM32, 'SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full', 'Release', ReleaseNumber) or (ReleaseNumber < 528040) then
  begin
    Result := 'É necessário o .NET Framework 4.8. Atualize o Windows e tente novamente.';
    Exit;
  end;
  if HasWebView2 then Exit;
  ExtractTemporaryFile('WebView2-x64.exe');
  if not Exec(ExpandConstant('{tmp}\WebView2-x64.exe'), '/silent /install', '', SW_HIDE, ewWaitUntilTerminated, Code) then
    Result := 'Falha ao iniciar o instalador do WebView2.'
  else if Code <> 0 then
    Result := 'Falha ao preparar o WebView2. Código ' + IntToStr(Code);
end;
