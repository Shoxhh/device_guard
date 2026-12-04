; DeviceGuard o'rnatuvchisi (Inno Setup 6/7): bitta Setup.exe, Next-Next bilan o'rnatiladi.
; Ichida hech qanday sir yo'q: kompyuter paneldagi vaqtli ulanish kodi bilan ulanadi va
; server unga alohida kalit beradi (kalit faqat shu kompyuterda saqlanadi).
;
; Yig'ish (packaging\build.ps1 o'zi chaqiradi):
;   ISCC.exe /DAppVersion=0.4.0 /DBuildDir=..\dist\deviceguard installer\DeviceGuard.iss
; Jim o'rnatish (masalan GPO orqali):
;   DeviceGuard-Setup.exe /VERYSILENT /CODE=K7P4-2XQM [/SERVER=https://...] [/MODE=alert]
;   Paneldan kod bilan yuklangan fayl (DeviceGuard-Setup-0.4.0_K7P4-2XQM.exe) kodni nomidan o'zi oladi.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef BuildDir
  #define BuildDir "..\dist\deviceguard"
#endif
#ifndef OutputDir
  #define OutputDir "..\dist"
#endif
#define DefaultServer "https://16-178-64-113.sslip.io"

[Setup]
AppId={{6E0C7C1E-5B7A-4C59-9A0E-4D2E9B1F0A11}
AppName=DeviceGuard
AppVersion={#AppVersion}
AppVerName=DeviceGuard {#AppVersion}
AppPublisher=DeviceGuard
DefaultDirName={autopf}\DeviceGuard
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=no
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir={#OutputDir}
OutputBaseFilename=DeviceGuard-Setup-{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName=DeviceGuard
CloseApplications=no
SetupLogging=yes

[Messages]
ButtonBack=< &Orqaga
ButtonNext=&Keyingi >
ButtonInstall=&O'rnatish
ButtonCancel=Bekor qilish
ButtonFinish=&Tayyor
WelcomeLabel1=DeviceGuard o'rnatuvchisi
WelcomeLabel2=DeviceGuard begona USB qurilmalarni aniqlaydi va markaziy panelga xabar beradi.%n%nO'rnatishdan oldin ishonchli qurilmalaringizni (sichqoncha, klaviatura, o'z fleshkangiz) ulab qo'ying: ular ruxsat etilganlar ro'yxatiga qo'shiladi.%n%nDavom etish uchun "Keyingi" ni bosing.
WizardReady=O'rnatishga tayyor
ReadyLabel1=DeviceGuard o'rnatiladi va panelga ulanadi.
ReadyLabel2a="O'rnatish" ni bosing.
WizardInstalling=O'rnatilmoqda
InstallingLabel=Iltimos kuting, DeviceGuard o'rnatilmoqda va panelga ulanmoqda...
FinishedHeadingLabel=DeviceGuard o'rnatildi
FinishedLabelNoIcons=DeviceGuard o'rnatildi va Windows yonganda o'zi ishga tushadi. Kompyuter panelda ko'rinadi.
ConfirmUninstall=DeviceGuard o'chirilsinmi? (Baza va loglar saqlanadi.)

[Files]
Source: "{#BuildDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "install.ps1"; DestDir: "{app}\setup"; Flags: ignoreversion
Source: "uninstall.ps1"; DestDir: "{app}\setup"; Flags: ignoreversion
Source: "..\config\config.example.yaml"; DestDir: "{app}\setup"; Flags: ignoreversion

[UninstallRun]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\setup\uninstall.ps1"" -KeepFiles"; Flags: runhidden waituntilterminated; RunOnceId: "DeviceGuardStop"

[Code]
var
  CodePage: TInputQueryWizardPage;
  CheckedCode, CheckedGroup: String;

function DataDir: String;
begin
  Result := ExpandConstant('{commonappdata}\DeviceGuard');
end;

function AlreadyEnrolled: Boolean;
begin
  Result := FileExists(DataDir + '\agent.key');
end;

function CleanCode(S: String): String;
var
  I: Integer;
  C: Char;
begin
  Result := '';
  S := Uppercase(S);
  for I := 1 to Length(S) do begin
    C := S[I];
    if ((C >= 'A') and (C <= 'Z')) or ((C >= '0') and (C <= '9')) then
      Result := Result + C;
  end;
end;

{ Paneldagi havoladan yuklangan fayl nomi: DeviceGuard-Setup-0.4.0_K7P4-2XQM.exe
  ("... (1).exe" kabi brauzer qo'shimchalari ham bo'lishi mumkin) }
function CodeFromFileName: String;
var
  S, Part: String;
  I: Integer;
  C: Char;
begin
  Result := '';
  S := ExtractFileName(ExpandConstant('{srcexe}'));
  I := Pos('_', S);
  if I = 0 then exit;
  S := Copy(S, I + 1, Length(S));
  Part := '';
  for I := 1 to Length(S) do begin
    C := S[I];
    if ((C >= 'A') and (C <= 'Z')) or ((C >= 'a') and (C <= 'z')) or ((C >= '0') and (C <= '9')) or (C = '-') then
      Part := Part + C
    else
      break;
  end;
  Part := CleanCode(Part);
  if Length(Part) = 8 then Result := Part;
end;

function ServerUrl: String;
begin
  Result := Trim(CodePage.Values[1]);
  StringChangeEx(Result, '"', '', True);
  StringChangeEx(Result, ' ', '', True);
  while (Length(Result) > 0) and (Result[Length(Result)] = '/') do
    SetLength(Result, Length(Result) - 1);
end;

function JsonField(Json, Name: String): String;
var
  P: Integer;
begin
  Result := '';
  P := Pos('"' + Name + '": "', Json);
  if P = 0 then exit;
  Result := Copy(Json, P + Length(Name) + 5, MaxInt);
  P := Pos('"', Result);
  if P > 0 then Result := Copy(Result, 1, P - 1);
end;

{ Kodni serverda oldindan tekshiradi (kod sarflanmaydi): noto'g'ri bo'lsa shu sahifada aytiladi }
function CheckCode(Code: String; var Msg: String): Boolean;
var
  Http: Variant;
begin
  Result := False;
  try
    Http := CreateOleObject('WinHttp.WinHttpRequest.5.1');
    Http.Open('POST', ServerUrl + '/api/agent/check', False);
    Http.SetRequestHeader('Content-Type', 'application/json');
    Http.SetTimeouts(10000, 10000, 15000, 15000);
    Http.Send('{"code": "' + Code + '"}');
    if Http.Status = 200 then begin
      CheckedGroup := JsonField(Http.ResponseText, 'group');
      Result := True;
    end else begin
      Msg := JsonField(Http.ResponseText, 'error');
      if Msg = '' then Msg := 'Server javobi: ' + IntToStr(Http.Status);
    end;
  except
    Msg := 'Serverga ulanib bo''lmadi: ' + ServerUrl + #13#10 +
           'Internet aloqasini va server manzilini tekshiring.' + #13#10 + GetExceptionMessage;
  end;
end;

procedure InitializeWizard;
var
  Param: String;
begin
  CodePage := CreateInputQueryPage(wpWelcome,
    'Panelga ulanish',
    'Paneldagi ulanish kodini kiriting',
    'Kodni boshqaruv panelidagi "Guruhlar va ulanish" sahifasida "Ulanish kodi olish" tugmasi bilan oling. ' +
    'Kompyuter shu kod tegishli guruhga qo''shiladi. Kalitni qo''lda kiritish shart emas.');
  CodePage.Add('Ulanish kodi (masalan K7P4-2XQM):', False);
  CodePage.Add('Server manzili:', False);
  CodePage.Values[1] := '{#DefaultServer}';
  Param := ExpandConstant('{param:SERVER|}');
  if Param <> '' then CodePage.Values[1] := Param;
  CodePage.Values[0] := ExpandConstant('{param:CODE|}');
  if CodePage.Values[0] = '' then CodePage.Values[0] := CodeFromFileName;
  if AlreadyEnrolled then
    CodePage.SubCaptionLabel.Caption := CodePage.SubCaptionLabel.Caption + #13#10#13#10 +
      'Bu kompyuter avval ulangan. Yangilash uchun kodni bo''sh qoldirishingiz mumkin.';
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Code, Msg: String;
begin
  Result := True;
  { jim o'rnatishda (/VERYSILENT /CODE=...) kod install.ps1 da tekshiriladi }
  if WizardSilent or (CurPageID <> CodePage.ID) then exit;
  Code := CleanCode(CodePage.Values[0]);
  if (Code = '') and AlreadyEnrolled then begin
    CheckedCode := '';
    exit;
  end;
  if Length(Code) <> 8 then begin
    MsgBox('Ulanish kodi 8 belgidan iborat bo''lishi kerak, masalan K7P4-2XQM.', mbError, MB_OK);
    Result := False;
    exit;
  end;
  if Pos('https://', Lowercase(ServerUrl)) <> 1 then begin
    if MsgBox('Server manzili https:// bilan boshlanmayapti. Ma''lumotlar shifrlanmasdan yuboriladi. Davom etilsinmi?',
              mbConfirmation, MB_YESNO) <> IDYES then begin
      Result := False;
      exit;
    end;
  end;
  if not CheckCode(Code, Msg) then begin
    MsgBox(Msg, mbError, MB_OK);
    Result := False;
    exit;
  end;
  CheckedCode := Code;
  MsgBox('Kod to''g''ri. Kompyuter "' + CheckedGroup + '" guruhiga qo''shiladi.', mbInformation, MB_OK);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  R: Integer;
begin
  { eski nusxa fayllarni band qilmasin }
  Exec(ExpandConstant('{sys}\schtasks.exe'), '/End /TN DeviceGuard', '', SW_HIDE, ewWaitUntilTerminated, R);
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM deviceguard.exe', '', SW_HIDE, ewWaitUntilTerminated, R);
  Sleep(1500);
  Result := '';
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  R: Integer;
  Code, Mode, Params: String;
begin
  if CurStep <> ssPostInstall then exit;
  Code := CheckedCode;
  if WizardSilent then begin
    Code := CleanCode(ExpandConstant('{param:CODE|}'));
    if Code = '' then Code := CodeFromFileName;
  end;
  Mode := ExpandConstant('{param:MODE|block}');
  Params := '-NoProfile -ExecutionPolicy Bypass -File "' + ExpandConstant('{app}\setup\install.ps1') + '"' +
            ' -InPlace -NonInteractive -Mode ' + Mode + ' -ServerUrl "' + ServerUrl + '"';
  if Code <> '' then Params := Params + ' -EnrollCode ' + Code;
  WizardForm.StatusLabel.Caption := 'Panelga ulanmoqda va xizmat ishga tushirilmoqda...';
  if not Exec('powershell.exe', Params, '', SW_HIDE, ewWaitUntilTerminated, R) or (R <> 0) then
    MsgBox('DeviceGuard sozlashda xato (kod ' + IntToStr(R) + ').' + #13#10 +
           'Batafsil: ' + DataDir + '\logs\install.log' + #13#10#13#10 +
           'Ulanish kodi muddati tugagan bo''lsa, paneldan yangi kod olib o''rnatuvchini qayta ishga tushiring.',
           mbError, MB_OK);
end;
