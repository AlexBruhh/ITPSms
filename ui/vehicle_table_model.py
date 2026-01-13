
import logging
from datetime import date, timedelta
from typing import List, Optional

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QColor

from models.vehicle import Vehicle


class VehicleTableModel(QAbstractTableModel):
    def __init__(self, data: List[Vehicle] = None, parent=None):
        super().__init__(parent)
        self.vehicles = data or []
        self.headers = [
            "ID", "Nume Client", "Telefon", "Nr. Masina", "Data Expirare",
            "Notificare 30z", "Notificare 7z", "Notificare 1z"
        ]

    def rowCount(self, parent=QModelIndex()):
        return len(self.vehicles)

    def columnCount(self, parent=QModelIndex()):
        return len(self.headers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
            
        vehicle = self.vehicles[index.row()]
        col = index.column()

        if role == Qt.ItemDataRole.ForegroundRole:
            # Colorarea datei de expirare
            if col == 4:
                today = date.today()
                if vehicle.expiration_date < today:
                    return QColor("red")
                elif vehicle.expiration_date <= today + timedelta(days=30):
                    return QColor("orange")
            # Colorarea statusului notificarilor
            elif col in [5, 6, 7]:
                status_map = {5: '30_days', 6: '7_days', 7: '1_day'}
                notification_type = status_map.get(col)
                status = vehicle.notifications.get(notification_type)
                if status == 'TRIMIS':
                    return QColor("green")
                elif status == 'EROARE':
                    return QColor("red")

        if role == Qt.ItemDataRole.DisplayRole:
            if col == 0:
                return str(vehicle.id)
            if col == 1:
                return vehicle.client_name
            if col == 2:
                return vehicle.phone_number
            if col == 3:
                return vehicle.car_plate
            if col == 4:
                return vehicle.expiration_date.strftime("%d-%m-%Y")
            # Logica pentru coloanele de status
            if col in [5, 6, 7]:
                status_map = {5: '30_days', 6: '7_days', 7: '1_day'}
                notification_type = status_map.get(col)
                status = vehicle.notifications.get(notification_type)
                if status == 'TRIMIS':
                    return "✔ TRIMIS"
                elif status == 'EROARE':
                    return "❌ EROARE"
                return ""  # Lasa gol daca nu exista status
        
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self.headers[section]

    def get_vehicle_at(self, row: int) -> Optional[Vehicle]:
        if 0 <= row < len(self.vehicles):
            return self.vehicles[row]

    def refresh_data(self, new_data: List[Vehicle]):
        logging.info(f"Modelul se actualizeaza cu {len(new_data)} elemente.")
        self.beginResetModel()
        self.vehicles = new_data
        self.endResetModel()
