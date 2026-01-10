# Continutul pentru services/scheduler_service.py
import logging
import configparser
from datetime import date
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import pytz

from models.vehicle import Vehicle
from services.database_service import get_vehicles_for_notification, add_notification
from services.sms_service import send_sms

# Initializam scheduler-ul
scheduler = BackgroundScheduler(timezone=pytz.utc)

def read_config():
    """Citește setările din fișierul de configurare."""
    config = configparser.ConfigParser()
    config.read('config/settings.ini')
    
    company_name = config.get('COMPANY', 'NUME_FIRMA', fallback='')
    company_location = config.get('COMPANY', 'LOCATIE', fallback='')
    
    settings = {
        'hour': config.getint('SCHEDULER', 'JOB_HOUR', fallback=9),
        'minute': config.getint('SCHEDULER', 'JOB_MINUTE', fallback=0),
        'reminder_days': [int(d.strip()) for d in config.get('SMS', 'REMINDER_DAYS_BEFORE', fallback='30,7,1').split(',')],
        'company_name': company_name,
        'company_location': company_location,
        'message_template': config.get('MESSAGING', 'template', fallback='Mesaj standard.')
    }
    return settings

def construct_reminder_message(vehicle: Vehicle) -> str:
    """Construieste mesajul SMS pentru un vehicul dat, folosind un sablon."""
    config_settings = read_config()
    template = config_settings['message_template']
    
    days_until_expiration = (vehicle.expiration_date - date.today()).days
    
    # Creeaza un dictionar cu valorile pentru variabile
    format_args = {
        'nume_client': vehicle.client_name,
        'nr_masina': vehicle.car_plate,
        'data_expirare': vehicle.expiration_date.strftime('%d-%m-%Y'),
        'zile_ramase': days_until_expiration,
        'nume_firma': config_settings['company_name'],
        'locatie': config_settings['company_location']
    }

    # Formateaza mesajul
    return template.format(**format_args)

def daily_check_job():
    """
    Job-ul care rulează zilnic pentru a verifica ITP-urile care expiră
    și pentru a trimite notificări pe diverse intervale.
    """
    logging.info("Ruleaza job-ul zilnic de verificare ITP...")
    
    config_settings = read_config()
    days_before_list = config_settings['reminder_days']
    
    for days_before in days_before_list:
        logging.info(f"Verificare pentru {days_before} zile inainte de expirare.")
        
        try:
            vehicles_to_notify = get_vehicles_for_notification(days_before)
            
            if not vehicles_to_notify:
                logging.info(f"Niciun vehicul nu necesita notificare pentru pragul de {days_before} zile.")
                continue

            logging.info(f"S-au gasit {len(vehicles_to_notify)} vehicule pentru notificare ({days_before} zile).")

            for vehicle in vehicles_to_notify:
                message = construct_reminder_message(vehicle)
                notification_type = f'{days_before}_days'
                expiration_year = vehicle.expiration_date.year

                logging.info(f"Se pregateste trimiterea SMS ({notification_type}) pentru {vehicle.car_plate}.")
                
                success, _ = send_sms(vehicle.phone_number, message)
                status = 'TRIMIS' if success else 'EROARE'
                
                # Adauga inregistrarea in tabela de notificari
                add_notification(vehicle.id, notification_type, status, expiration_year)
                
                if success:
                    logging.info(f"SMS trimis cu succes pentru {vehicle.car_plate}.")
                else:
                    logging.error(f"Eroare la trimiterea SMS pentru {vehicle.car_plate}.")

        except Exception as e:
            logging.error(f"A aparut o eroare in timpul verificarii pentru {days_before} zile: {e}", exc_info=True)


def start_scheduler():
    """Pornește scheduler-ul cu job-ul zilnic."""
    config = read_config()
    
    # Opreste job-ul vechi daca exista, pentru a evita duplicatele la repornire
    if scheduler.get_job('daily_check'):
        scheduler.remove_job('daily_check')

    # Adauga job-ul cu setarile din fisier
    scheduler.add_job(
        daily_check_job,
        trigger=CronTrigger(hour=config['hour'], minute=config['minute'], timezone=pytz.utc),
        id='daily_check',
        name='Verificare zilnica ITP',
        replace_existing=True
    )
    
    if not scheduler.running:
        scheduler.start()
        logging.info(f"Scheduler pornit. Job-ul va rula zilnic la ora {config['hour']}:{config['minute']:02d} UTC.")

def stop_scheduler():
    """Oprește scheduler-ul."""
    if scheduler.running:
        scheduler.shutdown()
        logging.info("Scheduler oprit.")
