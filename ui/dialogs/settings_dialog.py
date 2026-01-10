
from PySide6.QtCore import Qt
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
)

from services.config_service import config_service


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Setari Aplicatie")
        self.layout = QVBoxLayout(self)

        form_layout = QFormLayout()
        self.company_name_edit = QLineEdit()
        self.company_location_edit = QLineEdit()
        self.message_template_edit = QTextEdit()
        self.message_template_edit.setAcceptRichText(False)

        form_layout.addRow("Nume Firma:", self.company_name_edit)
        form_layout.addRow("Locatie:", self.company_location_edit)
        form_layout.addRow("Sablon Mesaj SMS:", self.message_template_edit)

        help_label = QLabel(
            "Variabile: {nume_client}, {nr_masina}, {data_expirare}, {zile_ramase}, {nume_firma}, {locatie}"
        )
        palette = help_label.palette()
        palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.gray)
        help_label.setPalette(palette)
        form_layout.addRow("", help_label)

        self.layout.addLayout(form_layout)

        self.button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        self.button_box.button(QDialogButtonBox.StandardButton.Save).setText("Salvează")
        self.button_box.button(QDialogButtonBox.StandardButton.Cancel).setText(
            "Anulează"
        )
        self.button_box.accepted.connect(self.save_settings)
        self.button_box.rejected.connect(self.reject)
        self.layout.addWidget(self.button_box)

        self.load_settings()

    def load_settings(self):
        company_name = config_service.get("COMPANY", "NUME_FIRMA", fallback="")
        company_location = config_service.get("COMPANY", "LOCATIE", fallback="")
        default_template = "Buna ziua, {nume_client}. ITP-ul pentru masina cu numarul {nr_masina} expira in {zile_ramase} zile. Va asteptam la {nume_firma} {locatie}."
        message_template = config_service.get(
            "MESSAGING", "template", fallback=default_template
        )

        self.company_name_edit.setText(company_name)
        self.company_location_edit.setText(company_location)
        self.message_template_edit.setPlainText(message_template)

    def save_settings(self):
        config_service.set("COMPANY", "NUME_FIRMA", self.company_name_edit.text())
        config_service.set("COMPANY", "LOCATIE", self.company_location_edit.text())
        config_service.set(
            "MESSAGING", "template", self.message_template_edit.toPlainText()
        )

        try:
            config_service.save()
            self.accept()
        except Exception as e:
            QMessageBox.critical(
                self, "Eroare Salvare", f"Nu s-au putut salva setarile: {e}"
            )
            self.reject()

