#define MyAppName "DragonRise Bridge"
#define MyAppVersion "0.5.0"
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
[Tasks]
Name: "autostart"; Description: "Iniciar a ponte automaticamente ao entrar no Windows"; GroupDescription: "Preferências:"
Name: "desktopicon"; Description: "Criar atalho na Área de Trabalho"; GroupDescription: "Preferências:"; Flags: unchecked
[Files]
Source: "..\dist\DragonRise\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[InstallDelete]
Type: files; Name: "{userstartup}\DragonRiseRoblox.lnk"
[Icons]
Name: "{group}\DragonRise Bridge"; Filename: "{app}\{#MyAppExeName}"
Name: "{userdesktop}\DragonRise Bridge"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "DragonRiseBridge"; ValueData: """{app}\{#MyAppExeName}"" --bridge"; Tasks: autostart; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "DragonRiseBridge"; Check: not WizardIsTaskSelected('autostart'); Flags: deletevalue
[Run]
Filename: "{app}\{#MyAppExeName}"; Parameters: "--post-install"; Description: "Abrir DragonRise Bridge"; Flags: nowait postinstall skipifsilent
[UninstallRun]
Filename: "{app}\{#MyAppExeName}"; Parameters: "--pause"; Flags: runhidden waituntilterminated; RunOnceId: "PauseDragonRise"
[Code]
var
  DownloadPage: TDownloadWizardPage;
procedure InitializeWizard;
begin
  DownloadPage := CreateDownloadPage('Driver virtual', 'Obtendo o driver oficial ViGEmBus (SHA-256 verificado).', nil);
end;
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
  FileName: String;
begin
  Result := '';
  ForceDirectories(ExpandConstant('{localappdata}\DragonRiseRoblox'));
  SaveStringToFile(ExpandConstant('{localappdata}\DragonRiseRoblox\pausado.flag'), '', False);
  if RegKeyExists(HKLM, 'SYSTEM\CurrentControlSet\Services\ViGEmBus') then
    Exit;
  if MsgBox('O ViGEmBus oficial não está instalado. Esse driver assinado foi descontinuado, mas é necessário para criar o controle Xbox virtual. Instalar agora?', mbConfirmation, MB_YESNO) <> IDYES then
  begin
    Result := 'O driver virtual é necessário. Nenhum arquivo do aplicativo foi instalado.';
    Exit;
  end;
  DownloadPage.Clear;
  DownloadPage.Add('https://github.com/nefarius/ViGEmBus/releases/download/v1.22.0/ViGEmBus_1.22.0_x64_x86_arm64.exe',
    'ViGEmBus-1.22.0.exe', '89220A7865076B342892F98865F3499FB7C4CFD673159E89D352C360FD014C6A');
  DownloadPage.Show;
  try
    try
      DownloadPage.Download;
    except
      Result := 'Falha ao obter o driver oficial: ' + GetExceptionMessage;
    end;
  finally
    DownloadPage.Hide;
  end;
  if Result <> '' then Exit;
  FileName := ExpandConstant('{tmp}\ViGEmBus-1.22.0.exe');
  if not ShellExec('runas', FileName, '', '', SW_SHOWNORMAL, ewWaitUntilTerminated, Code) then
  begin
    Result := 'Não foi possível iniciar o instalador oficial do driver: ' + SysErrorMessage(Code);
    Exit;
  end;
  if Code = 3010 then
  begin
    NeedsRestart := True;
    Result := 'O driver solicitou reinicialização. Reinicie antes de continuar a instalação.';
    Exit;
  end;
  if Code <> 0 then
  begin
    Result := 'O instalador oficial do driver retornou código ' + IntToStr(Code) + '.';
    Exit;
  end;
  if not RegKeyExists(HKLM, 'SYSTEM\CurrentControlSet\Services\ViGEmBus') then
    Result := 'O serviço do driver não foi encontrado. Confira se a instalação foi concluída.';
end;
