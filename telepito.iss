[Setup]
AppName=CL-AquaPipe Vállalatirányítási & CRM Rendszer
AppVersion=2.0
AppPublisher=Szabó László Egyéni Vállalkozó (CL-AquaPipe)
AppPublisherURL=https://claquapipe.hu
DefaultDirName={autopf}\CL-AquaPipe
DefaultGroupName=CL-AquaPipe
SetupIconFile=C:\CL-AquaPipe_Rendszer\logo.ico
OutputDir=C:\CL-AquaPipe_Rendszer\Telepito_Csomag
OutputBaseFilename=CL-AquaPipe_Setup
Compression=lzma
SolidCompression=yes
PrivilegesRequired=lowest

[Languages]
Name: "hungarian"; MessagesFile: "compiler:Languages\Hungarian.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "C:\\CL-AquaPipe_Rendszer\\python_portable\\*"; DestDir: "{app}\\python_portable"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "C:\CL-AquaPipe_Rendszer\requirements.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "C:\CL-AquaPipe_Rendszer\CL-AquaPipe_Indito.vbs"; DestDir: "{app}"; Flags: ignoreversion
Source: "C:\CL-AquaPipe_Rendszer\*.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "C:\CL-AquaPipe_Rendszer\*.csv"; DestDir: "{app}"; Flags: ignoreversion
Source: "C:\CL-AquaPipe_Rendszer\*.db"; DestDir: "{app}"; Flags: ignoreversion
Source: "C:\CL-AquaPipe_Rendszer\logo.png"; DestDir: "{app}"; Flags: ignoreversion
Source: "C:\CL-AquaPipe_Rendszer\logo.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "C:\CL-AquaPipe_Rendszer\intro_fullhd.mp4"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist

[Icons]
Name: "{group}\CL-AquaPipe Rendszer"; Filename: "{app}\CL-AquaPipe_Indito.vbs"; IconFilename: "{app}\logo.ico"
Name: "{autodesktop}\CL-AquaPipe Rendszer"; Filename: "{app}\CL-AquaPipe_Indito.vbs"; IconFilename: "{app}\logo.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\CL-AquaPipe_Indito.vbs"; Description: "CL-AquaPipe Rendszer elindítása most"; Flags: nowait postinstall skipifsilent