# Continutul pentru services/sms_service.py
import logging
import serial
import serial.tools.list_ports
from PySide6.QtCore import QObject, Signal
from models.vehicle import Vehicle
from services.config_service import config_service


class ModemDetector(QObject):
    """
    Worker object that runs in a separate thread to detect a modem without freezing the UI.
    """
    finished = Signal(object)  # Emite un tuplu (port, baud_rate)

    def run(self):
        """Performs the modem detection and emits the result."""
        details = find_modem_details()
        self.finished.emit(details)


def find_modem_details() -> tuple[str | None, int | None]:
    """
    Scaneaza porturile COM pentru a gasi un modem functional la 9600 baud.
    Returneaza un tuplu (port, 9600) sau (None, None) daca nu se gaseste.
    """
    logging.info("Pornire scanare pentru detectarea modemului la 9600 baud...")
    
    ports = serial.tools.list_ports.comports()
    if not ports:
        logging.warning("Niciun port COM nu a fost gasit.")
        return None, None

    baud_rate_to_test = 9600

    for port in ports:
        logging.info(f"Testare port: {port.device} la {baud_rate_to_test} baud...")
        try:
            with serial.Serial(port.device, baud_rate_to_test, timeout=1, write_timeout=1) as ser:
                ser.write(b"AT\r\n")
                response = ser.read(10)
                if b"OK" in response:
                    logging.info(f"Modem detectat pe portul: {port.device} la {baud_rate_to_test} baud.")
                    return port.device, baud_rate_to_test
        except (OSError, serial.SerialException):
            logging.debug(f"Portul {port.device} nu a raspuns la {baud_rate_to_test} baud.")
            continue

    logging.warning("Niciun modem nu a fost gasit la 9600 baud.")
    return None, None


def read_response(modem):
    response = b""
    while True:
        line = modem.readline()
        if not line:
            break  # Timeout
        response += line
        if b"OK" in response or b"ERROR" in response:
            break
    return response.decode("utf-8")


def send_sms(phone_number: str, message: str) -> tuple[bool, str]:
    """
    Trimite un SMS folosind un modem GSM sau simuleaza trimiterea.
    """
    simulate = config_service.getboolean("SMS", "SIMULATE_SMS", fallback=True)

    if simulate:
        logging.info("------------------- SIMULARE SMS -------------------")
        logging.info(f"Destinatar: {phone_number}")
        logging.info(f"Mesaj: {message}")
        logging.info("----------------------------------------------------")
        return True, message
    else:
        try:
            com_port = config_service.get("SMS", "COM_PORT", fallback="COM3")
            baud_rate = config_service.getint("SMS", "BAUD_RATE", fallback=9600)

            logging.info(f"Initializare modem pe portul {com_port} la {baud_rate} baud.")
            with serial.Serial(com_port, baud_rate, timeout=5) as modem:
                modem.write(b"AT+CMGF=1\r")
                response = read_response(modem)
                if "OK" not in response:
                    raise serial.SerialException(
                        f"Modemul nu a putut seta modul text. Raspuns: {response}"
                    )
                logging.info("Modem setat in mod text (AT+CMGF=1).")

                modem.write(b'AT+CMGS="' + phone_number.encode() + b'"\r')
                response = read_response(modem)
                if ">" not in response:
                    raise serial.SerialException(
                        f"Modemul nu a confirmat trimiterea. Raspuns: {response}"
                    )
                logging.info(f"Trimitere catre {phone_number}...")

                modem.write(message.encode("utf-8") + b"\x1A")
                response = read_response(modem)
                if "OK" not in response:
                    raise serial.SerialException(
                        f"Modemul nu a confirmat trimiterea mesajului. Raspuns: {response}"
                    )

                logging.info("SMS trimis cu succes prin modem.")
                return True, message

        except serial.SerialException as e:
            error_message = f"Eroare la comunicarea cu modemul: {e}"
            logging.error(error_message)
            return False, error_message
        except Exception as e:
            error_message = (
                f"O eroare neasteptata a avut loc la trimiterea SMS-ului: {e}"
            )
            logging.error(error_message)
            return False, error_message


def send_test_sms(vehicle: Vehicle) -> tuple[bool, str]:
    """Functie speciala pentru a trimite un SMS de test din UI folosind datele unui vehicul."""
    company_name = config_service.get("COMPANY", "NUME_FIRMA", fallback="[Nume Firma]")
    company_location = config_service.get("COMPANY", "LOCATIE", fallback="[Locatie]")
    company_details = f"{company_name} {company_location}".strip()

    # Format nou pentru mesajul de test, folosind date reale
    message = (
        f"Buna ziua, {vehicle.client_name}. "
        f"ITP-ul pentru masina cu numarul {vehicle.car_plate} expira intr-o saptamana. "
        f"Va asteptam la {company_details} pentru reinnoire."
    )
    return send_sms(vehicle.phone_number, message)

