# Continutul pentru models/vehicle.py
from dataclasses import dataclass, field
from datetime import date
from typing import Optional, List

@dataclass
class Vehicle:
    """Model de date pentru un vehicul."""
    id: Optional[int] = None
    client_name: str = ""
    phone_number: str = ""
    car_plate: str = ""
    expiration_date: date = field(default_factory=date.today)
    
    # Lista de notificări trimise, gestionată extern
    notifications: List[str] = field(default_factory=list)

    def to_dict(self):
        """Convertește obiectul într-un dicționar, util pentru debugging sau serializare."""
        return {
            "id": self.id,
            "client_name": self.client_name,
            "phone_number": self.phone_number,
            "car_plate": self.car_plate,
            "expiration_date": self.expiration_date.isoformat(),
            "notifications": self.notifications
        }

    @property
    def notification_status(self) -> str:
        """Determină un status general pe baza notificărilor primite."""
        if not self.notifications:
            return "NE_TRIMIS"
        
        # Verifică dacă toate cele 3 tipuri de notificări au fost trimise
        if all(nt in self.notifications for nt in ['30_days', '7_days', '1_day']):
            return "COMPLET"
            
        # Altfel, arată ce s-a trimis
        return ", ".join(self.notifications)
