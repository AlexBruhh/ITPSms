# Continutul pentru ui/main_window.py
import logging
import sys

from PySide6.QtCore import QModelIndex
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStyle,
    QTableView,
    QVBoxLayout,
    QWidget,
    QDialog,
)

import services.database_service as db_service
import services.scheduler_service as scheduler_service
from services.config_service import config_service
from services.sms_service import ModemDetector, send_sms
from ui.dialogs.company_details_dialog import (
    check_and_prompt_for_company_details,
)
from ui.dialogs.settings_dialog import SettingsDialog
from ui.dialogs.vehicle_dialog import QuickUpdateDateDialog, VehicleDialog
from ui.vehicle_table_model import VehicleTableModel
from services.update_service import UpdateChecker, UpdateDownloader
from PySide6.QtCore import QThread

# Configurare logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(module)s - %(message)s"
)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ITP SMS - Panou de Administrare")
        self.setGeometry(100, 100, 1200, 700)
        main_layout = QVBoxLayout()
        central_widget = QWidget()
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)
        self._setup_controls(main_layout)
        self._setup_table(main_layout)
        self.load_data()
        self._check_for_updates()
        self._run_initial_setup_checks()

    def _run_initial_setup_checks(self):
        """Verifica la pornire daca sunt necesare configurari initiale, cum ar fi detectia modemului."""
        port = config_service.get("SMS", "COM_PORT", fallback=None)
        if not port:
            self._start_startup_modem_detection()

    def _start_startup_modem_detection(self):
        """Porneste detectia modemului in fundal si afiseaza un ecran de asteptare."""
        logging.info("Configuratie COM negasita. Pornire auto-detectie modem in fundal...")
        
        self.loading_dialog = QMessageBox(self)
        self.loading_dialog.setWindowTitle("Vă rugăm așteptați")
        self.loading_dialog.setText("Se caută automat un modem GSM...\nAcest proces poate dura câteva momente și se execută doar la prima pornire.")
        self.loading_dialog.setStandardButtons(QMessageBox.StandardButton.NoButton)
        self.loading_dialog.show()

        self.startup_thread = QThread()
        self.startup_detector = ModemDetector()
        self.startup_detector.moveToThread(self.startup_thread)

        self.startup_thread.started.connect(self.startup_detector.run)
        self.startup_detector.finished.connect(self._on_startup_detection_complete)
        self.startup_thread.finished.connect(self.startup_thread.deleteLater)
        
        self.startup_thread.start()

    def _on_startup_detection_complete(self, details):
        """Salveaza automat setarile modemului si anunta utilizatorul."""
        self.loading_dialog.hide()
        port, baud = details
        if port and baud:
            logging.info(f"Modem gasit la pornire pe {port} la {baud} baud. Se salveaza configuratia.")
            config_service.set("SMS", "COM_PORT", port)
            config_service.set("SMS", "BAUD_RATE", str(baud))
            config_service.save()
            QMessageBox.information(self, "Configurare Automată", f"Modemul a fost detectat și configurat automat pe portul {port}.")
        else:
            logging.info("Niciun modem nu a fost auto-detectat la pornire.")
            QMessageBox.warning(self, "Configurare Automată", "Nu s-a găsit niciun modem. Vă rugăm să îl configurați manual din Setări.")
        
        self.startup_thread.quit()

    def _check_for_updates(self):
        """Initializes and starts the update checking process."""
        self.update_checker = UpdateChecker(self)
        self.update_checker.update_available.connect(self.handle_update_available)
        self.update_checker.check()
        logging.info("Update check initiated.")

    def handle_update_available(self, version, url):
        """Handles the signal that an update is available."""
        logging.info(f"Update signal received for version {version}.")
        # The downloader will handle the user prompt and download process.
        self.downloader = UpdateDownloader(url, version, self)
        self.downloader.start_download()

    def _setup_controls(self, layout: QVBoxLayout):
        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(10)
        controls_layout.setContentsMargins(5, 5, 5, 5)

        add_button = QPushButton(" Adauga")
        add_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogNewFolder)
        )
        add_button.setObjectName("add_button")
        add_button.clicked.connect(self.add_vehicle)

        edit_button = QPushButton(" Modifica")
        edit_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_DialogSaveButton)
        )
        edit_button.clicked.connect(self.edit_vehicle)

        delete_button = QPushButton(" Sterge")
        delete_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_TrashIcon)
        )
        delete_button.clicked.connect(self.delete_vehicle)

        settings_button = QPushButton(" Setari")
        settings_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogDetailedView)
        )
        settings_button.clicked.connect(self.open_settings)

        manual_sms_button = QPushButton(" Trimite SMS Manual")
        manual_sms_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_MessageBoxInformation)
        )
        manual_sms_button.clicked.connect(self.send_manual_sms_action)

        run_check_button = QPushButton(" Ruleaza Verificarea Zilnica")
        run_check_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_DialogApplyButton)
        )
        run_check_button.clicked.connect(self.run_daily_check_manually)


        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Cauta...")
        self.search_input.textChanged.connect(self.filter_data)

        controls_layout.addWidget(add_button)
        controls_layout.addWidget(edit_button)
        controls_layout.addWidget(delete_button)
        controls_layout.addStretch()
        controls_layout.addWidget(settings_button)
        controls_layout.addWidget(manual_sms_button)
        controls_layout.addWidget(run_check_button)
        controls_layout.addStretch(2)
        controls_layout.addWidget(QLabel("Cauta:"))
        controls_layout.addWidget(self.search_input)
        layout.addLayout(controls_layout)

    def _setup_table(self, layout: QVBoxLayout):
        self.table_view = QTableView()
        self.table_model = VehicleTableModel()
        self.table_view.setModel(self.table_model)
        self.table_view.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.table_view.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        header = self.table_view.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(
            self.table_model.columnCount() - 1, QHeaderView.ResizeMode.Stretch
        )
        self.table_view.setSortingEnabled(True)
        self.table_view.setColumnHidden(0, True)
        self.table_view.doubleClicked.connect(self._handle_double_click)
        layout.addWidget(self.table_view)

    def run_daily_check_manually(self):
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Confirmare")
        msg_box.setText("Sunteți sigur că doriți să rulați verificarea zilnică acum?\nRezultatele vor fi afișate în consolă/log.")
        msg_box.setIcon(QMessageBox.Icon.Question)
        yes_button = msg_box.addButton("Da", QMessageBox.ButtonRole.YesRole)
        msg_box.addButton("Nu", QMessageBox.ButtonRole.NoRole)
        msg_box.exec()

        if msg_box.clickedButton() == yes_button:
            logging.info("Pornire manuala a job-ului de verificare zilnica...")
            try:
                scheduler_service.daily_check_job()
                logging.info("Job-ul de verificare zilnica a fost finalizat.")
                QMessageBox.information(self, "Finalizat", "Verificarea a fost finalizată. Verificați consola pentru detalii.")
            except Exception as e:
                logging.error(f"Eroare la rularea manuala a job-ului: {e}")
                QMessageBox.critical(self, "Eroare", f"A apărut o eroare: {e}")

    def open_settings(self):
        dialog = SettingsDialog(self)
        dialog.exec()

    def _handle_double_click(self, index: QModelIndex):
        if not index.isValid():
            return
        vehicle = self.table_model.get_vehicle_at(index.row())
        if not vehicle:
            return
        dialog = QuickUpdateDateDialog(current_date=vehicle.expiration_date, parent=self)
        if dialog.exec() == QDialog.Accepted:
            new_date = dialog.get_new_date()
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("Confirmare Actualizare")
            msg_box.setText(
                f"Actualizati data pentru '{vehicle.car_plate}' la {new_date.strftime('%d-%m-%Y')}?"
            )
            msg_box.setIcon(QMessageBox.Icon.Question)
            da_button = msg_box.addButton("Da", QMessageBox.ButtonRole.YesRole)
            nu_button = msg_box.addButton("Nu", QMessageBox.ButtonRole.NoRole)
            msg_box.setDefaultButton(nu_button)

            msg_box.exec()

            if msg_box.clickedButton() == da_button:
                vehicle.expiration_date = new_date
                # Sterge notificările vechi pentru a permite retrimiterea
                db_service.delete_notifications_for_vehicle(vehicle.id)
                db_service.update_vehicle(vehicle)
                self.load_data()

    def load_data(self):
        logging.info("Apelare load_data.")
        all_vehicles = db_service.get_all_vehicles()
        # Pentru fiecare vehicul, incarcam statusul notificarilor
        for vehicle in all_vehicles:
            expiration_year = vehicle.expiration_date.year
            vehicle.notifications = db_service.get_notification_status_for_vehicle(
                vehicle.id,
                expiration_year
            )

        self.table_model.refresh_data(all_vehicles)
        self.table_view.resizeColumnsToContents()

    def filter_data(self):
        query = self.search_input.text()
        logging.info(f"Apelare filter_data: '{query}'.")
        if not query:
            self.load_data()
        else:
            filtered_vehicles = db_service.search_vehicles(query)
            # Si pentru vehiculele filtrate trebuie sa incarcam statusul
            for vehicle in filtered_vehicles:
                expiration_year = vehicle.expiration_date.year
                vehicle.notifications = db_service.get_notification_status_for_vehicle(
                    vehicle.id,
                    expiration_year
                )
            self.table_model.refresh_data(filtered_vehicles)
            self.table_view.resizeColumnsToContents()

    def add_vehicle(self):
        dialog = VehicleDialog(parent=self)
        if dialog.exec() == QDialog.Accepted:
            new_vehicle = dialog.get_vehicle_data()
            if not all(
                [
                    new_vehicle.client_name,
                    new_vehicle.phone_number,
                    new_vehicle.car_plate,
                ]
            ):
                QMessageBox.warning(
                    self,
                    "Date Incomplete",
                    "Toate campurile sunt obligatorii.",
                )
                return
            result = db_service.add_vehicle(new_vehicle)
            if result:
                self.load_data()
            else:
                QMessageBox.critical(
                    self,
                    "Eroare",
                    f"Numarul '{new_vehicle.car_plate}' exista deja.",
                )

    def edit_vehicle(self):
        selected_indexes = self.table_view.selectionModel().selectedRows()
        if not selected_indexes:
            return
        vehicle = self.table_model.get_vehicle_at(selected_indexes[0].row())
        if not vehicle:
            return
        dialog = VehicleDialog(vehicle=vehicle, parent=self)
        if dialog.exec() == QDialog.Accepted:
            updated_vehicle = dialog.get_vehicle_data()
            # Daca data expirarii s-a schimbat, stergem notificarile vechi
            if updated_vehicle.expiration_date != vehicle.expiration_date:
                db_service.delete_notifications_for_vehicle(vehicle.id)
            db_service.update_vehicle(updated_vehicle)
            self.load_data()

    def delete_vehicle(self):
        selected_indexes = self.table_view.selectionModel().selectedRows()
        if not selected_indexes:
            return
        vehicle = self.table_model.get_vehicle_at(selected_indexes[0].row())
        if not vehicle:
            return
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Confirmare Stergere")
        msg_box.setText(f"Stergeti vehiculul '{vehicle.car_plate}'?")
        msg_box.setIcon(QMessageBox.Icon.Warning)
        da_button = msg_box.addButton("Da", QMessageBox.ButtonRole.YesRole)
        nu_button = msg_box.addButton("Nu", QMessageBox.ButtonRole.NoRole)
        msg_box.setDefaultButton(nu_button)

        msg_box.exec()

        if msg_box.clickedButton() == da_button:
            db_service.delete_vehicle(vehicle.id)
            self.load_data()

    def send_manual_sms_action(self):
        selected_indexes = self.table_view.selectionModel().selectedRows()
        if not selected_indexes:
            QMessageBox.warning(
                self,
                "Selectie Invalida",
                "Selectati un client din tabel.",
            )
            return
        vehicle = self.table_model.get_vehicle_at(selected_indexes[0].row())
        if not vehicle:
            return
        message_content = scheduler_service.construct_reminder_message(vehicle)
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Previzualizare si Confirmare Trimitere")
        msg_box.setText(
            f"Trimiteti mesajul catre '{vehicle.client_name}' la {vehicle.phone_number}?\n\n---\n{message_content}\n---"
        )
        msg_box.setIcon(QMessageBox.Icon.Question)
        da_button = msg_box.addButton("Da", QMessageBox.ButtonRole.YesRole)
        nu_button = msg_box.addButton("Nu", QMessageBox.ButtonRole.NoRole)
        msg_box.setDefaultButton(nu_button)

        msg_box.exec()

        if msg_box.clickedButton() == da_button:
            success, result_message = send_sms(vehicle.phone_number, message_content)
            if success:
                QMessageBox.information(
                    self,
                    "Succes",
                    "Mesajul a fost trimis (sau simulat).",
                )
            else:
                QMessageBox.critical(
                    self,
                    "Eroare",
                    f"Nu s-a putut trimite mesajul.\nMotiv: {result_message}",
                )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    check_and_prompt_for_company_details()
    db_service.initialize_database()
    main_win = MainWindow()
    main_win.show()
    sys.exit(app.exec())
