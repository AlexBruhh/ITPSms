# Continutul pentru services/scheduler_service.py
import logging
from datetime import date
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import pytz

from models.vehicle import Vehicle
from services.database_service import (
    get_vehicles_for_notification,
    add_notification,
    get_notification,
    update_notification,
)
from services.sms_service import send_sms
from services.config_service import config_service

# Initializam scheduler-ul
scheduler = BackgroundScheduler(timezone=pytz.utc)


def construct_reminder_message(vehicle: Vehicle) -> str:
    """Construieste mesajul SMS pentru un vehicul dat, folosind un sablon."""
    template = config_service.get("MESSAGING", "template", fallback="Mesaj standard.")
    company_name = config_service.get("COMPANY", "NUME_FIRMA", fallback="")
    company_location = config_service.get("COMPANY", "LOCATIE", fallback="")

    days_until_expiration = (vehicle.expiration_date - date.today()).days

    # Creeaza un dictionar cu valorile pentru variabile
    format_args = {
        "nume_client": vehicle.client_name,
        "nr_masina": vehicle.car_plate,
        "data_expirare": vehicle.expiration_date.strftime("%d-%m-%Y"),
        "zile_ramase": days_until_expiration,
        "nume_firma": company_name,
        "locatie": company_location,
    }

    # Formateaza mesajul
    return template.format(**format_args)


def daily_check_job():
    """
    Job-ul care rulează zilnic pentru a verifica ITP-urile care expiră
    și pentru a trimite notificări pe diverse intervale.
    """
    logging.info("Ruleaza job-ul zilnic de verificare ITP...")

    reminder_days_str = config_service.get(
        "SMS", "REMINDER_DAYS_BEFORE", fallback="30,7,1"
    )
    days_before_list = [int(d.strip()) for d in reminder_days_str.split(",")]

    for days_before in days_before_list:
        logging.info(f"Verificare pentru {days_before} zile inainte de expirare.")

        try:
            vehicles_to_notify = get_vehicles_for_notification(days_before)

            if not vehicles_to_notify:
                logging.info(
                    f"Niciun vehicul nu necesita notificare pentru pragul de {days_before} zile."
                )
                continue

            logging.info(
                f"S-au gasit {len(vehicles_to_notify)} vehicule pentru notificare ({days_before} zile)."
            )

            for vehicle in vehicles_to_notify:
                message = construct_reminder_message(vehicle)
                notification_type = f"{days_before}_days"
                expiration_year = vehicle.expiration_date.year

                logging.info(
                    f"Se pregateste trimiterea SMS ({notification_type}) pentru {vehicle.car_plate}."
                )

                success, _ = send_sms(vehicle.phone_number, message)
                status = "TRIMIS" if success else "EROARE"

                existing_notification = get_notification(
                    vehicle.id, notification_type, expiration_year
                )

                if existing_notification:
                    # Notification exists, so it's a retry
                    retry_count = existing_notification["retry_count"] + 1
                    update_notification(
                        existing_notification["id"], status, retry_count
                    )
                    if success:
                        logging.info(
                            f"SMS trimis cu succes pentru {vehicle.car_plate} (reincercare)."
                        )
                    else:
                        logging.error(
                            f"Eroare la reincercarea trimiterii SMS pentru {vehicle.car_plate}. Numar de incercari: {retry_count}"
                        )

                else:
                    # First time sending
                    retry_count = 1 if not success else 0
                    add_notification(
                        vehicle.id, notification_type, status, expiration_year, retry_count
                    )
                    if success:
                        logging.info(f"SMS trimis cu succes pentru {vehicle.car_plate}.")
                    else:
                        logging.error(
                            f"Eroare la trimiterea SMS pentru {vehicle.car_plate}. Se va reincerca."
                        )

        except Exception as e:
            logging.error(
                f"A aparut o eroare in timpul verificarii pentru {days_before} zile: {e}",
                exc_info=True,
            )


def start_scheduler():
    """Pornește scheduler-ul cu job-ul zilnic."""
    hour = config_service.getint('SCHEDULER', 'JOB_HOUR', fallback=9)
    minute = config_service.getint('SCHEDULER', 'JOB_MINUTE', fallback=0)
    
    # Opreste job-ul vechi daca exista, pentru a evita duplicatele la repornire
    if scheduler.get_job('daily_check'):
        scheduler.remove_job('daily_check')

    # Adauga job-ul cu setarile din fisier
    scheduler.add_job(
        daily_check_job,
        trigger=CronTrigger(hour=hour, minute=minute, timezone=pytz.utc),
        id='daily_check',
        name='Verificare zilnica ITP',
        replace_existing=True
    )
    
    if not scheduler.running:
        scheduler.start()
        logging.info(f"Scheduler pornit. Job-ul va rula zilnic la ora {hour}:{minute:02d} UTC.")

def stop_scheduler():
    """Oprește scheduler-ul."""
    if scheduler.running:
        scheduler.shutdown()
        logging.info("Scheduler oprit.")
