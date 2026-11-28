; Inno Setup 6 script producing EnglishLearning-Setup.exe with Windows 11 Installed apps uninstaller

[Setup]
AppId={{7A4E2F31-9E45-4A11-943D-8E5D7E401101}
AppName=Tamil First English Learning
AppVersion=1.0.0
AppPublisher=Manoj Kumar K
DefaultDirName={localappdata}\Programs\Tamil First English Learning
DefaultGroupName=Tamil First English Learning
DisableDirPage=no
AllowNoIcons=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist\installer
OutputBaseFilename=EnglishLearning-Setup
SetupIconFile=..\assets\app_icon.ico
UninstallDisplayIcon={app}\EnglishLearning.exe
UninstallDisplayName=Tamil First English Learning
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=force

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\EnglishLearning\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Tamil First English Learning"; Filename: "{app}\EnglishLearning.exe"; IconFilename: "{app}\EnglishLearning.exe"
Name: "{group}\Uninstall Tamil First English Learning"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Tamil First English Learning"; Filename: "{app}\EnglishLearning.exe"; IconFilename: "{app}\EnglishLearning.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\EnglishLearning.exe"; Description: "{cm:LaunchProgram,Tamil First English Learning}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "taskkill"; Parameters: "/F /IM EnglishLearning.exe /T"; Flags: runhidden; RunOnceId: "KillApp"
Filename: "taskkill"; Parameters: "/F /IM whisper-cli.exe /T"; Flags: runhidden; RunOnceId: "KillWhisper"
Filename: "taskkill"; Parameters: "/F /IM llama-cli.exe /T"; Flags: runhidden; RunOnceId: "KillLlama"
Filename: "taskkill"; Parameters: "/F /IM piper.exe /T"; Flags: runhidden; RunOnceId: "KillPiper"

[Code]
var
  DeleteDataCheck: TNewCheckBox;
  DeleteAssetsCheck: TNewCheckBox;
  UninstallPage: TWizardPage;

function GetDataDir(): String;
begin
  Result := ExpandConstant('{localappdata}\TamilFirstEnglishLearning');
end;

function GetAssetsDir(): String;
var
  PathsFile: String;
  Content: AnsiString;
  S, Key: String;
  P1, P2, P3: Integer;
begin
  Result := GetDataDir() + '\downloaded_assets';
  PathsFile := GetDataDir() + '\paths.json';
  if FileExists(PathsFile) and LoadStringFromFile(PathsFile, Content) then
  begin
    S := String(Content);
    Key := '"assets_dir"';
    P1 := Pos(Key, S);
    if P1 > 0 then
    begin
      Delete(S, 1, P1 + Length(Key) - 1);
      P2 := Pos('"', S);
      if P2 > 0 then
      begin
        Delete(S, 1, P2);
        P3 := Pos('"', S);
        if P3 > 1 then
        begin
          Result := Copy(S, 1, P3 - 1);
          StringChangeEx(Result, '\\', '\', True);
        end;
      end;
    end;
  end;
end;

procedure InitializeUninstallProgressForm();
begin
  // Custom cleanup choices are evaluated cleanly on silent and interactive runs
end;

function InitializeUninstall(): Boolean;
var
  DataDir: String;
  AssetsDir: String;
  MsgRes: Integer;
begin
  Result := True;
  if UninstallSilent then
    Exit;

  DataDir := GetDataDir();
  AssetsDir := GetAssetsDir();

  MsgRes := MsgBox(
    'Tamil First English Learning will be uninstalled (works offline).' + #13#10 + #13#10 +
    'By default, your learner progress, vocabulary revision, mistakes, avatar settings, ' +
    'and downloaded offline models are KEPT safely so reinstalling restores everything.' + #13#10 + #13#10 +
    'Click YES to uninstall the app while keeping your personal data and downloaded packs (Recommended).' + #13#10 +
    'Click NO to choose deletion options, or CANCEL to abort.',
    mbConfirmation, MB_YESNOCANCEL);

  if MsgRes = IDCANCEL then
  begin
    Result := False;
    Exit;
  end;

  if MsgRes = IDNO then
  begin
    if DirExists(DataDir) then
    begin
      if MsgBox(
        'Delete learner progress, vocabulary revision, mistakes and settings in:' + #13#10 +
        DataDir + #13#10 + #13#10 +
        '(User-exported backups in backups\ will be preserved unless you delete them manually. Export a backup in the app before deleting if unsure.)',
        mbConfirmation, MB_YESNO) = IDYES then
      begin
        DeleteFile(DataDir + '\learning.db');
        DeleteFile(DataDir + '\learning.db-wal');
        DeleteFile(DataDir + '\learning.db-shm');
        DeleteFile(DataDir + '\paths.json');
      end;
    end;

    if DirExists(AssetsDir) then
    begin
      if MsgBox(
        'Delete downloaded offline models and voice packs in:' + #13#10 +
        AssetsDir + ' ?',
        mbConfirmation, MB_YESNO) = IDYES then
      begin
        DelTree(AssetsDir, True, True, True);
      end;
    end;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: String;
  AssetsDir: String;
begin
  if (CurUninstallStep = usPostUninstall) and UninstallSilent then
  begin
    DataDir := GetDataDir();
    AssetsDir := GetAssetsDir();
    if ExpandConstant('{param:PURGE_DATA|0}') = '1' then
    begin
      DeleteFile(DataDir + '\learning.db');
      DeleteFile(DataDir + '\learning.db-wal');
      DeleteFile(DataDir + '\learning.db-shm');
      DeleteFile(DataDir + '\paths.json');
    end;
    if ExpandConstant('{param:PURGE_ASSETS|0}') = '1' then
    begin
      if DirExists(AssetsDir) then
        DelTree(AssetsDir, True, True, True);
    end;
  end;
end;
