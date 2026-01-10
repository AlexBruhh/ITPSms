# Ghid pentru Crearea Installer-ului (Windows)

Acest ghid detaliază pașii necesari pentru a crea un installer profesionist (`.exe`) pentru aplicația ITP Reminder, care să includă executabilul Python, dependențele și driverele pentru modem.

---

### Etapa 1: Crearea unui Executabil cu PyInstaller

PyInstaller va împacheta codul Python, bibliotecile (PySide6, pyserial, etc.) și interpretorul Python într-un singur fișier executabil care rulează independent.

**a. Instalarea PyInstaller**
Deschideți o consolă (Command Prompt sau PowerShell) și rulați comanda:
```bash
pip install pyinstaller
```

**b. Pregătirea unei pictograme (Opțional, dar recomandat)**
Pentru un aspect profesional, creați sau descărcați o imagine care va servi drept pictogramă a aplicației (de exemplu, `icon.ico`). Salvați acest fișier `.ico` în directorul rădăcină al proiectului (același director unde se află `main_ui.py`).

**c. Rularea PyInstaller**
Navigați în directorul rădăcină al proiectului în consolă și rulați următoarea comandă:
```bash
pyinstaller --name "ITPReminder" --windowed --onefile --icon="icon.ico" main_ui.py
```
*   `--name "ITPReminder"`: Definește numele fișierului executabil rezultat (de ex. `ITPReminder.exe`).
*   `--windowed`: Asigură că aplicația rulează fără o fereastră de consolă neagră în fundal.
*   `--onefile`: Împachetează toate componentele într-un singur fișier `.exe`, simplificând distribuția.
*   `--icon="icon.ico"`: Atribuie fișierul `icon.ico` ca pictogramă pentru executabil.

După finalizarea procesului (care poate dura câteva minute), veți găsi executabilul (`ITPReminder.exe`) în directorul `dist` din rădăcina proiectului.

---

### Etapa 2: Construirea Installer-ului cu Inno Setup

Inno Setup este un software gratuit și puternic care vă permite să creați instalatoare personalizate (`setup.exe`) pentru Windows.

**a. Descărcarea și Instalarea Inno Setup**
Descărcați și instalați Inno Setup de pe site-ul oficial: [https://jrsoftware.org/isinfo.php](https://jrsoftware.org/isinfo.php)

**b. Colectarea fișierelor pentru Installer**
Creați un director separat (de exemplu, `InstallerSource`) pe hard disk și copiați în el următoarele fișiere și directoare:
1.  **Executabilul aplicației:** Copiați `ITPReminder.exe` din directorul `dist`.
2.  **Driverele pentru Modem:** Descărcați de pe internet executabilele de instalare ale driverelor pentru modemurile GSM comune (de exemplu, `CH340_driver.exe`, `CP2102_driver.exe`). Acestea ar trebui să fie fișiere `.exe` direct instalabile. Puneți-le în directorul `InstallerSource`.
3.  **Fișierul `config/settings.ini`:** O copie a fișierului de configurare inițial (pentru a asigura că există la prima instalare). Puteți decide dacă doriți să distribuiți și directorul `database` cu o bază de date pre-populată sau să lăsați aplicația să creeze una nouă.
4.  (Opțional) Alte documente relevante: `README.md`, `INSTRUCTIUNI_MODEM.md`.

**c. Crearea Scriptului Inno Setup (.iss)**
1.  Deschideți Inno Setup Compiler.
2.  Selectați `File > New` (Fișier > Nou) pentru a crea un script nou.
3.  Alegeți "Create a new script using the Script Wizard" și urmați pașii. Când ajungeți la secțiunea "Ready to create the script?", apăsați "No" și apoi "Finish" pentru a obține un script gol, pe care îl veți înlocui cu următorul:
4.  Copiați și lipiți textul de mai jos în editorul de script. **Este crucial să ajustați căile (`Source: "..."`)** pentru a reflecta locația reală a fișierelor dumneavoastră din directorul `InstallerSource`.

```pascal
; Script pentru Inno Setup - ITP Reminder

[Setup]
; Informatii generale despre aplicatie
AppName=ITP Reminder
AppVersion=1.0.0
AppPublisher=ITP Reminder
AppPublisherURL=https://github.com/yourusername/ITPReminder ; Actualizeaza cu URL-ul tau
AppSupportURL=https://github.com/yourusername/ITPReminder ; Actualizeaza cu URL-ul tau
AppUpdatesURL=https://github.com/yourusername/ITPReminder ; Actualizeaza cu URL-ul tau
DefaultDirName={autopf}\ITP Reminder ; Directorul implicit de instalare (Program Files)
DefaultGroupName=ITP Reminder ; Numele grupului din meniul Start
OutputBaseFilename=ITPReminder-Setup ; Numele fisierului installer generat
Compression=lzma ; Metoda de compresie (eficienta)
SolidCompression=yes ; Compresie solida
WizardStyle=modern ; Stilul vizual al installer-ului
SetupIconFile="C:\Calea\Catre\InstallerSource\icon.ico" ; Iconita pentru installer (optional)
PrivilegesRequired=admin ; Necesita drepturi de administrator pentru instalare (pentru drivere)

[Files]
; ---- Fisierul Executabil al Aplicatiei ----
Source: "C:\Calea\Catre\InstallerSource\ITPReminder.exe"; DestDir: "{app}"

; ---- Fisiere de Configurare si Baza de Date ----
; Copiaza directorul config/ cu setarile initiale
Source: "C:\Calea\Catre\ITPReminder\config\*"; DestDir: "{app}\config"; Flags: recursesubdirs createallsubdirs
; Creeaza directorul 'database' gol (aplicatia va crea itp_reminder.db)
Source: "Calea\Catre\Un\Fisier\Gol.txt"; DestDir: "{app}\database"; DestName: "itp_reminder.db"; Flags: createemptyfile
; *Alternativa:* Daca vrei sa distribui o baza de date pre-populata:
; Source: "C:\Calea\Catre\ITPReminder\database\itp_reminder.db"; DestDir: "{app}\database"

; ---- Documentatie (Optional) ----
Source: "C:\Calea\Catre\ITPReminder\README.md"; DestDir: "{app}"
Source: "C:\Calea\Catre\ITPReminder\INSTRUCTIUNI_MODEM.md"; DestDir: "{app}"

; ---- Drivere pentru Modem (executabile de instalare) ----
; Acestea vor fi copiate in directorul temporar si rulate la finalul instalarii
Source: "Calea\Catre\InstallerSource\CH340_driver.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall
Source: "Calea\Catre\InstallerSource\CP2102_driver.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall

[Icons]
; Creeaza scurtaturi in meniul Start
Name: "{group}\ITP Reminder"; Filename: "{app}\ITPReminder.exe"
Name: "{group}\Dezinstalare ITP Reminder"; Filename: "{uninstallexe}"

; Ofera optiunea de a crea o pictograma pe desktop
Name: "{autodesktop}\ITP Reminder"; Filename: "{app}\ITPReminder.exe"; Tasks: desktopicon

[Tasks]
; Definiția sarcinii "desktopicon"
Name: "desktopicon"; Description: "Creeaza o pictograma pe desktop"; GroupDescription: "Pictograme aditionale:";

[Run]
; ---- Rularea instalatoarelor de drivere ----
; Utilizatorul va fi intrebat daca vrea sa instaleze aceste drivere.
; Acestea sunt rulate cu drepturi de administrator.
Filename: "{tmp}\CH340_driver.exe"; Description: "Instaleaza driver-ul pentru modem (CH340)"; Flags: shellexec waituntilterminated
Filename: "{tmp}\CP2102_driver.exe"; Description: "Instaleaza driver-ul pentru modem (CP2102)"; Flags: shellexec waituntilterminated

; ---- Lansarea aplicatiei dupa instalare (optional) ----
; Comanda ruleaza la finalul instalarii, daca utilizatorul a bifat optiunea.
Filename: "{app}\ITPReminder.exe"; Description: "{cm:LaunchProgram,ITP Reminder}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; Opreste serviciul Windows ITP Reminder la dezinstalare, inainte de a sterge fisierele
; (Daca ati ales sa implementati serviciul Windows in main_service.py)
Filename: "net"; Parameters: "stop ITPReminderService"; Flags: runhidden shellexec waituntilterminated
Filename: "sc"; Parameters: "delete ITPReminderService"; Flags: runhidden shellexec waituntilterminated

```
*Notă despre `createemptyfile`*: Inno Setup nu suportă crearea de directoare goale direct cu `Flags: createallsubdirs`. Pentru a crea un director `database` gol, cea mai simplă metodă este să incluzi un fișier gol (`Fisier\Gol.txt` care nu există, dar se creează la destinație ca `itp_reminder.db` gol) și să-i dai `createemptyfile`.

**d. Compilarea Installer-ului**
1.  Salvați scriptul Inno Setup (de exemplu, sub numele `ITPReminder_setup.iss`) în directorul `InstallerSource`.
2.  În Inno Setup Compiler, deschideți acest fișier `.iss`.
3.  Apăsați butonul **"Compile"** (sau `Build > Compile`).
4.  Inno Setup va crea fișierul **`ITPReminder-Setup.exe`** în directorul de ieșire specificat.

Acest `ITPReminder-Setup.exe` este installer-ul dumneavoastră final, un fișier unic care instalează aplicația, driverele și creează scurtături, oferind o experiență profesională utilizatorului.
