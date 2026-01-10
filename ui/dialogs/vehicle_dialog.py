from datetime import date

from PySide6.QtCore import QRegularExpression
from PySide6.QtGui import QRegularExpressionValidator
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QDateEdit,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QMessageBox,
)

from models.vehicle import Vehicle


class QuickUpdateDateDialog(QDialog):
    def __init__(self, current_date, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Actualizeaza Data Expirarii")
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        self.expiration_date_edit = QDateEdit(calendarPopup=True)
        self.expiration_date_edit.setDate(current_date)
        form_layout.addRow("Noua Data de Expirare:", self.expiration_date_edit)
        layout.addLayout(form_layout)
        quick_set_layout = QHBoxLayout()
        one_year_button = QPushButton("Setează 1 An de Azi")
        two_years_button = QPushButton("Setează 2 Ani de Azi")
        one_year_button.clicked.connect(self._set_expiration_1_year)
        two_years_button.clicked.connect(self._set_expiration_2_years)
        quick_set_layout.addWidget(one_year_button)
        quick_set_layout.addWidget(two_years_button)
        layout.addLayout(quick_set_layout)
        self.button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.button_box.button(QDialogButtonBox.StandardButton.Ok).setText("Acceptă")
        self.button_box.button(QDialogButtonBox.StandardButton.Cancel).setText(
            "Anulează"
        )
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        layout.addWidget(self.button_box)

    def _set_expiration_1_year(self):
        new_date = date.today().replace(year=date.today().year + 1)
        self.expiration_date_edit.setDate(new_date)

    def _set_expiration_2_years(self):
        new_date = date.today().replace(year=date.today().year + 2)
        self.expiration_date_edit.setDate(new_date)

    def get_new_date(self):
        qdate = self.expiration_date_edit.date()
        return date(qdate.year(), qdate.month(), qdate.day())


class VehicleDialog(QDialog):
    def __init__(self, vehicle: Vehicle = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Adauga/Modifica Vehicul")
        self.layout = QFormLayout(self)
        self.client_name_edit = QLineEdit()
        self.phone_number_edit = QLineEdit()
        self.car_plate_edit = QLineEdit()
        self.expiration_date_edit = QDateEdit(calendarPopup=True)
        self.expiration_date_edit.setDate(date.today())

        # Validators
        phone_validator = QRegularExpressionValidator(QRegularExpression(r"^\+?[0-9]{10,13}$"))
        self.phone_number_edit.setValidator(phone_validator)
        
        # Car plate validator (accepts letters, digits and spaces)
        car_plate_validator = QRegularExpressionValidator(QRegularExpression(r"^[A-Z0-9\s]+$"))
        self.car_plate_edit.setValidator(car_plate_validator)


        self.layout.addRow("Nume Client:", self.client_name_edit)
        self.layout.addRow("Numar Telefon:", self.phone_number_edit)
        self.layout.addRow("Numar Inmatriculare:", self.car_plate_edit)
        self.layout.addRow("Data Expirare ITP:", self.expiration_date_edit)
        quick_set_layout = QHBoxLayout()
        one_year_button = QPushButton("Setează 1 An")
        two_years_button = QPushButton("Setează 2 Ani")
        one_year_button.clicked.connect(self._set_expiration_1_year)
        two_years_button.clicked.connect(self._set_expiration_2_years)
        quick_set_layout.addWidget(one_year_button)
        quick_set_layout.addWidget(two_years_button)
        self.layout.addRow("", quick_set_layout)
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
        self.vehicle = vehicle
        if self.vehicle:
            self.client_name_edit.setText(self.vehicle.client_name)
            self.phone_number_edit.setText(self.vehicle.phone_number)
            self.car_plate_edit.setText(self.vehicle.car_plate)
            self.expiration_date_edit.setDate(self.vehicle.expiration_date)

    def _set_expiration_1_year(self):
        new_date = date.today().replace(year=date.today().year + 1)
        self.expiration_date_edit.setDate(new_date)

    def _set_expiration_2_years(self):
        new_date = date.today().replace(year=date.today().year + 2)
        self.expiration_date_edit.setDate(new_date)

    def accept(self):
        if not all(
            [
                self.client_name_edit.text(),
                self.phone_number_edit.text(),
                self.car_plate_edit.text(),
            ]
        ):
            QMessageBox.warning(
                self, "Date Incomplete", "Toate campurile sunt obligatorii."
            )
            return
        
        if not self.phone_number_edit.hasAcceptableInput():
            QMessageBox.warning(self, "Date Invalide", "Numarul de telefon nu este valid.")
            return

        if not self.car_plate_edit.hasAcceptableInput():
            QMessageBox.warning(self, "Date Invalide", "Numarul de inmatriculare nu este valid.")
            return

        super().accept()

    def get_vehicle_data(self) -> Vehicle:
        if not self.vehicle:
            self.vehicle = Vehicle()
        self.vehicle.client_name = self.client_name_edit.text()
        self.vehicle.phone_number = self.phone_number_edit.text()
        self.vehicle.car_plate = self.car_plate_edit.text().upper()
        qdate = self.expiration_date_edit.date()
        self.vehicle.expiration_date = date(qdate.year(), qdate.month(), qdate.day())
        return self.vehicle

