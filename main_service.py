# Continutul pentru main_service.py
import time
import logging
import win32serviceutil
import win32service
import win32event
import servicemanager
import socket
import sys

from services.scheduler_service import start_scheduler, stop_scheduler

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class ITPReminderService(win32serviceutil.ServiceFramework):
    _svc_name_ = "ITPReminderService"
    _svc_display_name_ = "ITP Reminder Service"
    _svc_description_ = "Verifica zilnic baza de date si trimite memento-uri SMS pentru ITP-urile care expira."

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        socket.setdefaulttimeout(60)

    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        logging.info("Serviciul ITP Reminder se opreste.")
        stop_scheduler()
        win32event.SetEvent(self.hWaitStop)
        self.ReportServiceStatus(win32service.SERVICE_STOPPED)

    def SvcDoRun(self):
        servicemanager.LogMsg(servicemanager.EVENTLOG_INFORMATION_TYPE,
                            servicemanager.PYS_SERVICE_STARTED,
                            (self._svc_name_, ''))
        self.main()

    def main(self):
        logging.info("Serviciul ITP Reminder a pornit.")
        start_scheduler()
        # Mentine serviciul activ
        while True:
            rc = win32event.WaitForSingleObject(self.hWaitStop, 5000) # 5 secunde
            if rc == win32event.WAIT_OBJECT_0:
                # Oprit
                break
        logging.info("Serviciul ITP Reminder s-a oprit.")

if __name__ == '__main__':
    if len(sys.argv) == 1:
        # Cod pentru a rula ca un serviciu normal in consola pentru testare
        print("Ruleaza in mod consola. Apasa Ctrl+C pentru a opri.")
        logging.info("Serviciul porneste in mod consola pentru testare...")
        start_scheduler()
        try:
            while True:
                time.sleep(5)
        except KeyboardInterrupt:
            logging.info("Oprire manuala din consola.")
            stop_scheduler()
            logging.info("Scheduler oprit.")
    else:
        # Codul pentru a rula ca serviciu Windows
        win32serviceutil.HandleCommandLine(ITPReminderService)
