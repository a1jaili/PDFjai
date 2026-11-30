#define MyAppVersion "1.0.0"
[Setup]
AppId=PDFJai.Desktop.Reader
AppName=PDFJai
AppVersion={#MyAppVersion}
AppPublisher=Aljaili Abdulqadir Siddiq
AppCopyright=Copyright (C) 2026 Aljaili Abdulqadir Siddiq
DefaultDirName={localappdata}\Programs\PDFJai
DefaultGroupName=PDFJai
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
DisableProgramGroupPage=yes
DisableWelcomePage=yes
WizardStyle=modern
SetupIconFile=PDFJaiApp.ico
UninstallDisplayIcon={app}\PDFJai.exe
UninstallDisplayName=PDFJai
OutputDir=installer
OutputBaseFilename=PDFJai-Setup
Compression=lzma2
SolidCompression=yes
ChangesAssociations=yes
CloseApplications=yes
RestartApplications=no
VersionInfoVersion=1.0.0.0
VersionInfoCompany=Aljaili Abdulqadir Siddiq
VersionInfoDescription=PDFJai Setup
VersionInfoCopyright=Copyright (C) 2026 Aljaili Abdulqadir Siddiq

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "dist\PDFJai.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "PDFJai.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "COPYRIGHT.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "THIRD_PARTY_NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\PDFJai"; Filename: "{app}\PDFJai.exe"; WorkingDir: "{app}"; AppUserModelID: "PDFJai.Desktop.Reader"
Name: "{userdesktop}\PDFJai"; Filename: "{app}\PDFJai.exe"; WorkingDir: "{app}"; AppUserModelID: "PDFJai.Desktop.Reader"; Tasks: desktopicon

[Registry]
; Register a candidate PDF handler; never change UserChoice or the .pdf default.
Root: HKCU; Subkey: "Software\Classes\PDFJai.Document"; ValueType: string; ValueData: "PDFJai PDF document"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\PDFJai.Document"; ValueType: string; ValueName: "FriendlyTypeName"; ValueData: "PDFJai PDF document"
Root: HKCU; Subkey: "Software\Classes\PDFJai.Document\DefaultIcon"; ValueType: string; ValueData: """{app}\PDFJai.ico"",0"
Root: HKCU; Subkey: "Software\Classes\PDFJai.Document\shell\open\command"; ValueType: string; ValueData: """{app}\PDFJai.exe"" ""%1"""
Root: HKCU; Subkey: "Software\Classes\.pdf\OpenWithProgids"; ValueType: none; ValueName: "PDFJai.Document"; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\Applications\PDFJai.exe"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "PDFJai"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\PDFJai.exe\DefaultIcon"; ValueType: string; ValueData: """{app}\PDFJai.ico"",0"
Root: HKCU; Subkey: "Software\Classes\Applications\PDFJai.exe\shell\open\command"; ValueType: string; ValueData: """{app}\PDFJai.exe"" ""%1"""
Root: HKCU; Subkey: "Software\Classes\Applications\PDFJai.exe\SupportedTypes"; ValueType: string; ValueName: ".pdf"; ValueData: ""
Root: HKCU; Subkey: "Software\PDFJai\Capabilities"; ValueType: string; ValueName: "ApplicationName"; ValueData: "PDFJai"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\PDFJai\Capabilities"; ValueType: string; ValueName: "ApplicationDescription"; ValueData: "Local PDF reader and editor"
Root: HKCU; Subkey: "Software\PDFJai\Capabilities"; ValueType: string; ValueName: "ApplicationIcon"; ValueData: """{app}\PDFJai.ico"",0"
Root: HKCU; Subkey: "Software\PDFJai\Capabilities\FileAssociations"; ValueType: string; ValueName: ".pdf"; ValueData: "PDFJai.Document"
Root: HKCU; Subkey: "Software\RegisteredApplications"; ValueType: string; ValueName: "PDFJai"; ValueData: "Software\PDFJai\Capabilities"; Flags: uninsdeletevalue

[Run]
Filename: "{app}\PDFJai.exe"; Description: "Launch PDFJai"; Flags: nowait postinstall skipifsilent
