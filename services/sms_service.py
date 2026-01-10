# Continutul pentru services/sms_service.py
import logging
import serial
from models.vehicle import Vehicle
from services.config_service import config_service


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

