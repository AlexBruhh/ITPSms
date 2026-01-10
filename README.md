# ITP Reminder

**ITP Reminder** este o aplicație desktop pentru Windows, concepută pentru a automatiza procesul de notificare a clienților cu privire la expirarea Inspecției Tehnice Periodice (ITP) a vehiculelor. Aplicația utilizează un modem GSM/LTE pentru a trimite memento-uri prin SMS și este formată dintr-o interfață de administrare și un serviciu de background care rulează automat.

## Caracteristici

- **Serviciu de Background Automat:** Un serviciu Windows care rulează la pornirea sistemului și verifică zilnic baza de date pentru a trimite automat memento-uri SMS.
- **Interfață de Administrare:** O interfață grafică separată și intuitivă pentru gestionarea bazei de date de clienți și vehicule.
- **Gestionare CRUD:** Adăugare, modificare și ștergere facilă a intrărilor (nume client, telefon, număr mașină, dată expirare ITP).
- **Căutare și Filtrare:** Căutare rapidă după nume, telefon sau număr de înmatriculare și filtrare după data expirării.
- **Evidențiere Vizuală:** Tabelul principal folosește culori pentru a distinge clar starea ITP-urilor:
    - **Roșu:** ITP expirat.
    - **Portocaliu:** ITP-ul urmează să expire în mai puțin de 30 de zile.
- **Editare Rapidă:** Dublu-click pe o intrare din tabel pentru a actualiza rapid data de expirare.
- **Configurare Personalizată:** Detaliile firmei (nume, locație) pot fi configurate la prima pornire și sunt incluse automat în mesajele SMS.
- **Previzualizare și Testare SMS:** Buton pentru a trimite un SMS de test către un client selectat, cu o fereastră de previzualizare și confirmare a mesajului.
- **Modem GSM Real sau Simulare:** Aplicația poate funcționa într-un mod de simulare (fără a trimite SMS-uri reale) sau poate fi comutată pentru a folosi un modem GSM/LTE real.

## Tehnologii Folosite

- **Limbaj de programare:** Python
- **Interfață Grafică (UI):** PySide6 (Qt for Python)
- **Serviciu de Background:** APScheduler pentru programarea sarcinilor.
- **Bază de Date:** SQLite
- **Comunicare Modem:** pyserial
- **Integrare Windows:** pywin32 pentru instalarea ca serviciu Windows.

## Instalare și Configurare

**Cerințe:**
- Windows 7 sau o versiune mai nouă.
- Python 3.x instalat și adăugat în PATH.

**Pasul 1: Obținerea fișierelor**
Asigurați-vă că aveți toate fișierele proiectului într-un director pe computer.

**Pasul 2: Instalarea Dependențelor**
Deschideți o consolă (Command Prompt sau PowerShell) în directorul proiectului și rulați comanda:
```bash
pip install -r requirements.txt
```
*Notă: Pe sistemele non-Windows, instalarea `pywin32` va eșua. Această bibliotecă este necesară doar pentru instalarea serviciului pe Windows.*

**Pasul 3: Configurare Inițială**
La prima rulare a interfeței grafice (`main_ui.py`), va apărea o fereastră care vă va solicita să introduceți detaliile firmei (Nume și Locație). Acestea vor fi salvate în `config/settings.ini` și folosite în mesajele SMS.

## Utilizare

### Interfața de Administrare
Pentru a gestiona clienții și vehiculele, lansați interfața grafică:
```bash
python main_ui.py
```
Aceasta este componenta principală cu care veți interacționa zilnic.

### Serviciul de Background
Acesta este componenta care rulează automat și trimite SMS-urile. Poate fi rulat în două moduri:

**A. Mod de Testare (în consolă):**
Pentru a-l testa rapid, fără a-l instala, rulați comanda de mai jos. Serviciul se va opri când închideți consola (`Ctrl+C`).
```bash
python main_service.py
```

**B. Instalare ca Serviciu Windows (recomandat):**
Pentru a rula permanent în fundal, trebuie instalat ca serviciu. **Aceste comenzi necesită o consolă deschisă cu drepturi de Administrator.**

- **Instalare:** `python main_service.py install`
- **Pornire:** `python main_service.py start`
- **Oprire:** `python main_service.py stop`
- **Repornire:** `python main_service.py restart`
- **Dezinstalare:** `python main_service.py remove`

## Configurarea Avansată

Toate setările avansate se găsesc în fișierul `config/settings.ini`.

- **`[SCHEDULER]`**
  - `job_hour`, `job_minute`: Setează ora la care serviciul automat va rula zilnic (format 24h).

- **`[SMS]`**
  - `SIMULATE_SMS`: Comută între modul real și cel de simulare.
    - `true`: Doar simulează trimiterea (nu este necesar un modem).
    - `false`: Încearcă să trimită SMS-uri reale prin modem.
  - `COM_PORT`: Portul COM la care este conectat modemul (ex: `COM3`).
  - `BAUD_RATE`: Viteza de comunicare cu modemul (de obicei `9600`).

- **`[COMPANY]`**
  - `nume_firma`, `locatie`: Detaliile firmei, folosite în SMS-uri. Pot fi modificate direct aici.
# ITPSms
# ITPSms
