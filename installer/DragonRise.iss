#define MyAppName "DragonRise Bridge"
#define MyAppVersion "0.5.1"
#define MyAppExeName "DragonRise.exe"
[Setup]
AppId={{9B0BFECE-3E55-494F-AB05-B22246B63F93}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=Projeto independente DragonRise Bridge
AppPublisherURL=https://github.com/rolympio/DragonRise-Bridge
AppSupportURL=https://github.com/rolympio/DragonRise-Bridge/issues
DefaultDirName={localappdata}\Programs\DragonRiseBridge
DefaultGroupName=DragonRise Bridge
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
DisableDirPage=yes
DisableReadyPage=yes
DisableFinishedPage=yes
DisableWelcomePage=yes
WizardStyle=modern
SetupIconFile=dragonrise.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
OutputDir=..\out
OutputBaseFilename=DragonRiseBridge-Setup-win64
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
RestartApplications=no
[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
[Files]
Source: "..\dist\DragonRise\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "ViGEmBus-1.22.0.exe"; DestDir: "{tmp}"; Flags: dontcopy
[InstallDelete]
Type: files; Name: "{userstartup}\DragonRiseRoblox.lnk"
[Icons]
Name: "{group}\DragonRise Bridge"; Filename: "{app}\{#MyAppExeName}"
[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "DragonRiseBridge"; ValueData: """{app}\{#MyAppExeName}"" --bridge"; Flags: uninsdeletevalue
[Run]
Filename: "{app}\{#MyAppExeName}"; Parameters: "--post-install"; Flags: nowait
[UninstallRun]
Filename: "{app}\{#MyAppExeName}"; Parameters: "--pause"; Flags: runhidden waituntilterminated; RunOnceId: "PauseDragonRise"
[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  Result := '';
  ForceDirectories(ExpandConstant('{localappdata}\DragonRiseRoblox'));
  SaveStringToFile(ExpandConstant('{localappdata}\DragonRiseRoblox\pausado.flag'), '', False);
  if RegKeyExists(HKLM, 'SYSTEM\CurrentControlSet\Services\ViGEmBus') then
    Exit;
  { Driver bundled in the setup (no download, no questions); Windows still shows its single admin prompt. }
  ExtractTemporaryFile('ViGEmBus-1.22.0.exe');
  if not ShellExec('runas', ExpandConstant('{tmp}\ViGEmBus-1.22.0.exe'), '/quiet /norestart', '', SW_HIDE, ewWaitUntilTerminated, Code) then
  begin
    Result := 'Não foi possível instalar o driver do controle virtual: ' + SysErrorMessage(Code);
    Exit;
  end;
  { 0 = ok, 3010 = ok (restart not needed for use), 1638 = newer version already present }
  if (Code <> 0) and (Code <> 3010) and (Code <> 1638) then
    Result := 'O driver do controle virtual retornou o código ' + IntToStr(Code) + '.'
  else if not RegKeyExists(HKLM, 'SYSTEM\CurrentControlSet\Services\ViGEmBus') then
    Result := 'O serviço do driver não foi encontrado após a instalação.';
end;
