
from PySide6.QtCore import Qt, QThread
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QTextEdit,
    QVBoxLayout,
    QGroupBox,
    QCheckBox,
    QHBoxLayout,
    QPushButton,
)

from services.config_service import config_service
from services.sms_service import ModemDetector


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Setări Aplicație")
        self.setMinimumWidth(500)
        self.layout = QVBoxLayout(self)

        # Group for Company Details
        company_group = QGroupBox("Detalii Firmă")
        company_layout = QFormLayout()
        self.company_name_edit = QLineEdit()
        self.company_location_edit = QLineEdit()
        self.message_template_edit = QTextEdit()
        self.message_template_edit.setAcceptRichText(False)
        company_layout.addRow("Nume Firmă:", self.company_name_edit)
        company_layout.addRow("Locație:", self.company_location_edit)
        company_layout.addRow("Șablon Mesaj SMS:", self.message_template_edit)
        help_label = QLabel("Variabile: {nume_client}, {nr_masina}, {data_expirare}, {zile_ramase}, {nume_firma}, {locatie}")
        palette = help_label.palette()
        palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.gray)
        help_label.setPalette(palette)
        company_layout.addRow("", help_label)
        company_group.setLayout(company_layout)
        self.layout.addWidget(company_group)

        # Group for SMS Settings
        sms_group = QGroupBox("Setări SMS")
        sms_layout = QFormLayout()
        self.simulate_sms_checkbox = QCheckBox("Simulează trimiterea SMS (nu se trimit mesaje reale)")
        
        com_port_layout = QHBoxLayout()
        self.com_port_edit = QLineEdit()
        self.detect_button = QPushButton("Detectează Automat")
        self.detect_button.clicked.connect(self.detect_modem)
        com_port_layout.addWidget(self.com_port_edit)
        com_port_layout.addWidget(self.detect_button)

        self.baud_rate_edit = QLineEdit()
        self.reminder_days_edit = QLineEdit()
        self.detected_status_label = QLabel()
        palette = self.detected_status_label.palette()
        palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.blue)
        self.detected_status_label.setPalette(palette)

        sms_layout.addRow(self.simulate_sms_checkbox)
        sms_layout.addRow("Port COM Modem:", com_port_layout)
        sms_layout.addRow("Baud Rate:", self.baud_rate_edit)
        sms_layout.addRow("Status Modem:", self.detected_status_label)
        sms_layout.addRow("Zile de notificare (separate prin virgulă):", self.reminder_days_edit)
        sms_group.setLayout(sms_layout)
        self.layout.addWidget(sms_group)

        # Buttons
        self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.button_box.button(QDialogButtonBox.StandardButton.Save).setText("Salvează")
        self.button_box.button(QDialogButtonBox.StandardButton.Cancel).setText("Anulează")
        self.button_box.accepted.connect(self.save_settings)
        self.button_box.rejected.connect(self.reject)
        self.layout.addWidget(self.button_box)

        self.load_settings()

    def load_settings(self):
        # Company
        self.company_name_edit.setText(config_service.get("COMPANY", "NUME_FIRMA", fallback=""))
        self.company_location_edit.setText(config_service.get("COMPANY", "LOCATIE", fallback=""))
        default_template = "Buna ziua, {nume_client}. ITP-ul pentru masina cu numarul {nr_masina} expira in {zile_ramase} zile. Va asteptam la {nume_firma} {locatie}."
        self.message_template_edit.setPlainText(config_service.get("MESSAGING", "template", fallback=default_template))

        # SMS
        self.simulate_sms_checkbox.setChecked(config_service.getboolean("SMS", "SIMULATE_SMS", fallback=True))
        port = config_service.get("SMS", "COM_PORT", fallback=None)
        baud = config_service.get("SMS", "BAUD_RATE", fallback=None)
        self.com_port_edit.setText(port)
        self.baud_rate_edit.setText(baud)
        self.reminder_days_edit.setText(config_service.get("SMS", "REMINDER_DAYS_BEFORE", fallback="30,7,1"))
        self._update_status_label(port, baud)

    def save_settings(self):
        # Company
        config_service.set("COMPANY", "NUME_FIRMA", self.company_name_edit.text())
        config_service.set("COMPANY", "LOCATIE", self.company_location_edit.text())
        config_service.set("MESSAGING", "template", self.message_template_edit.toPlainText())

        # SMS
        port = self.com_port_edit.text()
        baud = self.baud_rate_edit.text()
        config_service.set("SMS", "SIMULATE_SMS", str(self.simulate_sms_checkbox.isChecked()))
        config_service.set("SMS", "COM_PORT", port)
        config_service.set("SMS", "BAUD_RATE", baud)
        config_service.set("SMS", "REMINDER_DAYS_BEFORE", self.reminder_days_edit.text())

        try:
            config_service.save()
            self._update_status_label(port, baud)
            QMessageBox.information(self, "Succes", "Setările au fost salvate.")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Eroare Salvare", f"Nu s-au putut salva setările: {e}")
            self.reject()

    def _update_status_label(self, port, baud):
        if port and baud:
            self.detected_status_label.setText(f"Configurat: {port} la {baud} baud")
        else:
            self.detected_status_label.setText("Niciun modem configurat sau detectat.")

    def detect_modem(self):
        self.detect_button.setEnabled(False)
        self.detect_button.setText("Scanez...")

        self.thread = QThread()
        self.detector = ModemDetector()
        self.detector.moveToThread(self.thread)
        self.thread.started.connect(self.detector.run)
        self.detector.finished.connect(self._on_detection_complete)
        self.thread.finished.connect(self.thread.deleteLater)
        self.thread.start()

    def _on_detection_complete(self, details):
        self.detect_button.setText("Detectează Automat")
        self.detect_button.setEnabled(True)

        port_found, baud_found = details
        if port_found and baud_found:
            self.com_port_edit.setText(port_found)
            self.baud_rate_edit.setText(str(baud_found))
            self._update_status_label(port_found, str(baud_found))
            QMessageBox.information(self, "Succes", f"Modem detectat cu succes!\n\nPort: {port_found}\nBaud Rate: {baud_found}")
        else:
            QMessageBox.warning(self, "Negăsit", "Nu s-a găsit niciun modem. Verificați conexiunea și încercați din nou.")
        
        if hasattr(self, 'thread') and self.thread and self.thread.isRunning():
            self.thread.quit()

