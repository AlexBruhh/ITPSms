from PySide6.QtWidgets import QDialog, QFormLayout, QLineEdit, QDialogButtonBox

from services.config_service import config_service


class CompanyDetailsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configurare Detalii Firma")
        self.layout = QFormLayout(self)
        self.name_edit = QLineEdit()
        self.location_edit = QLineEdit()
        self.layout.addRow("Nume Firma:", self.name_edit)
        self.layout.addRow("Locatie:", self.location_edit)
        self.button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.button_box.button(QDialogButtonBox.StandardButton.Ok).setText("Acceptă")
        self.button_box.button(QDialogButtonBox.StandardButton.Cancel).setText(
            "Anulează"
        )
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        self.layout.addRow(self.button_box)

    def get_details(self):
        return self.name_edit.text(), self.location_edit.text()


def check_and_prompt_for_company_details():
    company_name = config_service.get("COMPANY", "NUME_FIRMA")
    company_location = config_service.get("COMPANY", "LOCATIE")

    if not company_name or not company_location:
        dialog = CompanyDetailsDialog()
        if dialog.exec() == QDialog.Accepted:
            name, location = dialog.get_details()
            if name and location:
                config_service.set("COMPANY", "NUME_FIRMA", name)
                config_service.set("COMPANY", "LOCATIE", location)
                config_service.save()
