; SPDX-License-Identifier: GPL-3.0-or-later
; Windows setup for MEGO874/Yapfast-Lite. Build with build-lite-setup.ps1.
#ifndef Payload
  #error Missing verified files. Use build-lite-setup.ps1.
#endif
#ifndef BuildArt
  #error Missing wizard artwork. Use build-lite-setup.ps1.
#endif

#define Product "Yapfast Lite"
#define Ver "0.5.1-lite.1"
#define Home "https://github.com/MEGO874/Yapfast-Lite"
#define Program "YapfastLite.exe"
#define WinID "local.YapfastLite.Desktop"

[Setup]
AppId={{57422986-F991-42D6-BD86-C1D916B0FCA8}
AppName={#Product}
AppVersion={#Ver}
AppVerName={#Product} {#Ver}
AppPublisher=MEGO874
AppPublisherURL={#Home}
AppSupportURL={#Home}/issues
AppUpdatesURL={#Home}/releases
VersionInfoVersion=0.5.1.1
VersionInfoTextVersion={#Ver}
VersionInfoDescription=Yapfast Lite Setup
VersionInfoProductName={#Product}
VersionInfoProductVersion=0.5.1.1
VersionInfoProductTextVersion={#Ver}
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\{#Product}
DefaultGroupName={#Product}
DisableProgramGroupPage=yes
DisableWelcomePage=no
DisableDirPage=auto
DisableReadyPage=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputBaseFilename=YapfastLite-Setup-x64
SetupIconFile={#BuildArt}\yapfast.ico
UninstallDisplayIcon={app}\{#Program}
UninstallDisplayName={#Product}
WizardStyle=modern dynamic windows11
WizardImageFile={#BuildArt}\panel.png
WizardImageFileDynamicDark={#BuildArt}\panel.png
WizardSmallImageFile={#BuildArt}\logo.png
WizardSmallImageFileDynamicDark={#BuildArt}\logo.png
LanguageDetectionMethod=uilanguage
ShowLanguageDialog=auto
UsePreviousLanguage=yes
Compression=lzma2/normal
LZMANumBlockThreads=1
SolidCompression=yes
CloseApplications=yes
CloseApplicationsFilter=YapfastLite.exe
RestartApplications=no
SetupLogging=no
ChangesAssociations=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Messages]
english.WelcomeLabel1=Install Yapfast Lite
english.WelcomeLabel2=Yapfast Lite is an unofficial Discord client for Windows. Setup installs it for your Windows account only. No administrator rights are required.%n%nYou can explore the demo without signing in. Using third-party clients may put your Discord account at risk of suspension.%n%nIf you are updating, quit Lite from the system tray first.
english.FinishedLabel=Yapfast Lite is ready. You can open it from the Start menu.%n%nChoose “Explore local preview” on the sign-in screen to try the app without an account.
russian.WelcomeLabel1=Установка Yapfast Lite
russian.WelcomeLabel2=Yapfast Lite — неофициальный клиент Discord для Windows. Клиент установится только для текущего пользователя Windows. Права администратора не нужны.%n%nМожно открыть демо без входа. При использовании стороннего клиента Discord может заблокировать аккаунт.%n%nПеред обновлением закройте Lite через меню в трее.
russian.FinishedLabel=Yapfast Lite установлен. Открыть его можно через меню «Пуск».%n%nЧтобы попробовать клиент без аккаунта, нажмите «Открыть демо» на экране входа.

[CustomMessages]
english.OpenGuide=Read the quick start guide
russian.OpenGuide=Открыть краткую инструкцию
english.ChooseFolder=This folder already contains another copy of Yapfast Lite. Choose a different folder to keep that copy intact.
russian.ChooseFolder=В этой папке уже есть другая копия Yapfast Lite. Выберите другую папку, чтобы сохранить её файлы.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Explicit list only. Local data, logs and the virtual-audio test build are excluded.
Source: "{#Payload}\YapfastLite.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Payload}\Demo.cmd"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Payload}\LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Payload}\CC-BY-4.0.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Payload}\ThirdParty.zip"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Payload}\BUILD.json"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Payload}\README.md"; DestDir: "{app}\docs"; Flags: ignoreversion
Source: "{#Payload}\README.ru.md"; DestDir: "{app}\docs"; Flags: ignoreversion
Source: "{#BuildArt}\QuickStart.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#Product}"; Filename: "{app}\{#Program}"; WorkingDir: "{app}"; AppUserModelID: "{#WinID}"
Name: "{userdesktop}\{#Product}"; Filename: "{app}\{#Program}"; WorkingDir: "{app}"; AppUserModelID: "{#WinID}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#Program}"; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,{#Product}}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\QuickStart.txt"; Description: "{cm:OpenGuide}"; Flags: shellexec nowait postinstall skipifsilent unchecked

[Code]
{ A portable installation may contain files with the same names. Only
  update in place when Windows has registered this folder for this app. }
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  PreviousDir: String;
begin
  Result := '';
  if not FileExists(ExpandConstant('{app}\{#Program}')) then Exit;
  if RegQueryStringValue(HKCU,
      'Software\Microsoft\Windows\CurrentVersion\Uninstall\{57422986-F991-42D6-BD86-C1D916B0FCA8}_is1',
      'InstallLocation', PreviousDir) then
    if CompareText(RemoveBackslashUnlessRoot(PreviousDir),
                   RemoveBackslashUnlessRoot(ExpandConstant('{app}'))) = 0 then Exit;
  Result := CustomMessage('ChooseFolder');
end;

{ Always leave user data and credentials alone. Settings may have enabled
  startup for this EXE. Leave a portable copy's registration untouched. }
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  ProgramPath, Current: String;
begin
  if CurUninstallStep <> usUninstall then Exit;
  ProgramPath := '"' + ExpandConstant('{app}\{#Program}') + '"';
  if RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run',
                         'YapfastLite', Current) then
    if (CompareText(Current, ProgramPath) = 0) or
       (CompareText(Current, ProgramPath + ' --background') = 0) then
      RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'YapfastLite');
end;
