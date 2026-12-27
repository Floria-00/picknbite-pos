
#define MyAppName "Pick'n Bite Cafe POS"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Pick'n Bite Cafe"

[Setup]
AppId={{A91C7E35-6D42-4B18-9F20-7C5E8A31D604}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}

DefaultDirName={localappdata}\Programs\PicknBitePOS
DefaultGroupName=PicknBitePOS
PrivilegesRequired=lowest

OutputDir=installer
OutputBaseFilename=PicknBitePOS_Setup

Compression=lzma2
SolidCompression=yes
WizardStyle=modern

UninstallDisplayIcon={app}\PicknBitePOS.exe

[Dirs]
Name: "{app}\static\uploads"; Flags: uninsneveruninstall

[Files]
; Copy all application files except the database
Source: "dist\PicknBitePOS\*"; DestDir: "{app}"; \
    Excludes: "database.db"; \
    Flags: ignoreversion recursesubdirs createallsubdirs

; Install the initial database only if one does not exist
Source: "dist\PicknBitePOS\database.db"; DestDir: "{app}"; \
    Flags: onlyifdoesntexist uninsneveruninstall

[Icons]
Name: "{autoprograms}\PicknBitePOS"; \
    Filename: "{app}\start_pos_hidden.vbs"; \
    WorkingDir: "{app}"

Name: "{autodesktop}\PicknBite POS"; \
    Filename: "{app}\start_pos_hidden.vbs"; \
    WorkingDir: "{app}"

[Run]
Filename: "{app}\start_pos_hidden.vbs"; \
    Description: "Launch Pick'n Bite Cafe POS"; \
    Flags: shellexec postinstall nowait skipifsilent
