# Ghid pentru Activarea Trimiterii Reale de SMS-uri

Acest document explică pașii necesari pentru a configura și utiliza aplicația ITP Reminder cu un modem USB GSM/LTE (ex: bazat pe SIM800C, SIM800L, etc.) pentru a trimite SMS-uri reale.

## Ce trebuie instalat pe modem?

**Răspuns scurt: Nimic.**

Modemurile GSM precum SIM800C sunt controlate extern prin comenzi standard (`comenzi AT`) trimise de pe un calculator. Aplicația noastră Python este cea care trimite aceste comenzi prin cablul USB.

Singurele lucruri de care are nevoie modemul sunt:
1.  O **cartelă SIM validă**, cu credit sau abonament care permite trimiterea de SMS-uri. Asigurați-vă că codul PIN este dezactivat pe cartelă.
2.  O **antenă** conectată corespunzător pentru a avea semnal.
3.  **Alimentare** prin cablul USB la calculator.

## Pașii de configurare

### Pasul 1: Instalarea Driverelor pentru Modem

Majoritatea modemurilor USB GSM folosesc un cip pentru a converti semnalul serial în USB (de ex: CH340, CP2102). Pentru ca Windows să recunoască modemul, trebuie să instalați driverul corespunzător acestui cip.

1.  Conectați modemul la PC.
2.  Windows va încerca să instaleze automat un driver. Dacă nu reușește, va apărea un dispozitiv necunoscut în "Device Manager".
3.  Consultați documentația modemului sau site-ul producătorului pentru a descărca și instala driverul corect (de ex: "CH340 driver").

### Pasul 2: Identificarea Portului COM

După ce driverul este instalat corect, Windows va aloca un port COM virtual modemului. Trebuie să aflați care este acest port.

1.  Asigurați-vă că modemul este conectat la PC.
2.  Deschideți **Device Manager** (Gestionar de dispozitive). Puteți face asta dând click dreapta pe meniul Start și selectând "Device Manager".
3.  Extindeți secțiunea **"Ports (COM & LPT)"**.
4.  Căutați dispozitivul care corespunde modemului dumneavoastră. Numele poate varia, dar de obicei conține "USB-SERIAL" sau numele cipului (ex: `USB-SERIAL CH340 (COM5)`).
5.  Notați numărul portului (în exemplul de mai sus, `COM5`).

### Pasul 3: Configurarea Aplicației

Toată configurarea se face în fișierul `config/settings.ini`.

1.  Deschideți fișierul `config/settings.ini` cu un editor de text.
2.  Localizați secțiunea `[SMS]`.
3.  Modificați următoarele linii:

    - **`SIMULATE_SMS`**: Aceasta este cea mai importantă setare. Schimbați valoarea din `true` în `false`.
      ```ini
      SIMULATE_SMS = false
      ```

    - **`COM_PORT`**: Introduceți numărul portului pe care l-ați identificat la Pasul 2.
      ```ini
      COM_PORT = COM5 
      ```

    - **`BAUD_RATE`**: Viteza de comunicare. `9600` este valoarea standard pentru majoritatea modulelor SIM800 și ar trebui să funcționeze. Nu o modificați decât dacă documentația modemului specifică altceva.

### Pasul 4: Testarea

După ce ați salvat modificările în `config/settings.ini`, puteți testa funcționalitatea:

1.  Rulați interfața grafică: `python main_ui.py`.
2.  Selectați un client din tabel.
3.  Apăsați butonul **"Trimite SMS Manual"**.
4.  Confirmați în fereastra de previzualizare.

Dacă totul este configurat corect, telefonul specificat ar trebui să primească SMS-ul. Dacă apare o eroare, verificați consola unde ați rulat aplicația pentru mesaje detaliate.

### Depanare (Troubleshooting)

- **Eroare "Permission Denied"**: Asigurați-vă că portul COM nu este folosit de o altă aplicație (ex: un terminal serial deschis, alt software de modem, etc.). Reporniți PC-ul dacă este necesar.
- **Eroare "Port not found"**: Portul COM specificat în `config.ini` este greșit sau driverul modemului nu este instalat/funcțional. Verificați din nou în Device Manager.
- **Mesajul de eroare apare în aplicație, dar SMS-ul nu se primește**:
    - Verificați semnalul modemului (unele au un LED care clipește la o anumită frecvență când are semnal).
    - Asigurați-vă că antena este bine conectată.
    - Verificați dacă cartela SIM este introdusă corect și are credit/abonament activ.
    - Încercați să puneți cartela SIM într-un telefon pentru a confirma că poate trimite SMS-uri.
