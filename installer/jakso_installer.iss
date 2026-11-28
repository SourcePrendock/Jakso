; Script de Inno Setup para JAKSO Suite
; Genera el instalador profesional de Windows con desinstalador y accesos directos

#define MyAppName "Jakso"
#define MyAppFullName "Jakso Suite"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Prendock"
#define MyAppURL "https://github.com/SourcePrendock/Jakso"
#define MyAppExeName "Jakso.exe"
#define MyAssetsLogoDir "C:\Users\PROTODEUS\Documents\Programacion\Jakso - Open Code\assets\logo"

[Setup]
; Identificador de aplicación único generado para Jakso
AppId={{D37E84B1-2495-4E83-9258-B6038A6E3F72}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppFullName} v{#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppFullName}
DisableProgramGroupPage=no
; Arquitectura nativa de 64 bits (instala en C:\Program Files\Jakso)
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Requerir elevación de administrador para tareas del sistema
PrivilegesRequired=admin
OutputDir=C:\Users\PROTODEUS\Documents\Programacion\Jakso - Open Code\installer\output
OutputBaseFilename=Jakso_Setup_v1.0.0
SetupIconFile={#MyAssetsLogoDir}\jakso.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
WizardSmallImageFile={#MyAssetsLogoDir}\jakso.png

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: checkedonce

[Files]
; Archivos compilados en dist\Jakso
Source: "C:\Users\PROTODEUS\Documents\Programacion\Jakso - Open Code\dist\Jakso\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; Garantizar presencia del icono en la carpeta de instalación
Source: "{#MyAssetsLogoDir}\jakso.ico"; DestDir: "{app}\assets\logo"; Flags: ignoreversion skipifsourcedoesntexist

[Icons]
Name: "{group}\{#MyAppFullName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\assets\logo\jakso.ico"
Name: "{group}\{cm:UninstallProgram,{#MyAppFullName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppFullName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon; IconFilename: "{app}\assets\logo\jakso.ico"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppFullName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent shellexec