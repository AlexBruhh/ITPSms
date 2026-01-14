
import sqlite3
import os
import pytz
from datetime import date, datetime, timedelta
from typing import List, Optional

from models.vehicle import Vehicle
from services.config_service import config_service

def get_db_path():
    return config_service.get('DEFAULT', 'DB_PATH', 'database/itp_reminder.db')

def _set_file_permissions(file_path: str):
    """
    Setează permisiunile fișierului pentru a fi citit/scris doar de proprietar.
    """
    if os.name == 'posix':
        try:
            os.chmod(file_path, 0o600)
        except OSError as e:
            print(f"Eroare la setarea permisiunilor pentru {file_path}: {e}")

def get_connection():
    """Creează și returnează o conexiune la baza de date."""
    conn = sqlite3.connect(get_db_path(), detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    return conn

def initialize_database():
    """Creează tabelele pentru vehicule și notificări dacă nu există."""
    db_dir = os.path.dirname(get_db_path())
    if not os.path.exists(db_dir):
        os.makedirs(db_dir)
        
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vehicles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_name TEXT NOT NULL,
            phone_number TEXT NOT NULL,
            car_plate TEXT NOT NULL UNIQUE,
            expiration_date DATE NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id INTEGER NOT NULL,
            notification_type TEXT NOT NULL,
            sent_date DATE NOT NULL,
            status TEXT NOT NULL,
            expiration_year INTEGER NOT NULL,
            retry_count INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE
        )
    """)
    conn.commit()
    conn.close()

    _set_file_permissions(get_db_path())
    if os.path.exists(config_service.config_file):
        _set_file_permissions(config_service.config_file)

def _row_to_vehicle(row: sqlite3.Row) -> Optional[Vehicle]:
    """Convertește un rând din baza de date într-un obiect Vehicle."""
    if row is None:
        return None
    
    exp_date = row['expiration_date']
    if isinstance(exp_date, str):
        exp_date = date.fromisoformat(exp_date)
        
    return Vehicle(
        id=row['id'],
        client_name=row['client_name'],
        phone_number=row['phone_number'],
        car_plate=row['car_plate'],
        expiration_date=exp_date
    )

def add_vehicle(vehicle: Vehicle) -> Optional[Vehicle]:
    """Adaugă un vehicul nou în baza de date."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute (
            """
            INSERT INTO vehicles (client_name, phone_number, car_plate, expiration_date)
            VALUES (?, ?, ?, ?)
            """, (vehicle.client_name, vehicle.phone_number, vehicle.car_plate.upper(), vehicle.expiration_date)
        )
        conn.commit()
        vehicle.id = cursor.lastrowid
        return vehicle
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

def update_vehicle(vehicle: Vehicle):
    """Actualizează datele unui vehicul existent."""
    conn = get_connection()
    with conn:
        conn.execute (
            """
            UPDATE vehicles
            SET client_name = ?, phone_number = ?, car_plate = ?, expiration_date = ?
            WHERE id = ?
            """, (vehicle.client_name, vehicle.phone_number, vehicle.car_plate.upper(), vehicle.expiration_date, vehicle.id)
        )

def delete_vehicle(vehicle_id: int):
    """Șterge un vehicul din baza de date după ID."""
    conn = get_connection()
    with conn:
        conn.execute("DELETE FROM vehicles WHERE id = ?", (vehicle_id,))

def get_all_vehicles() -> List[Vehicle]:
    """Returnează o listă cu toate vehiculele din baza de date."""
    conn = get_connection()
    cursor = conn.execute("SELECT * FROM vehicles ORDER BY expiration_date ASC")
    rows = cursor.fetchall()
    conn.close()
    return [_row_to_vehicle(row) for row in rows]

def search_vehicles(query: str) -> List[Vehicle]:
    """Caută vehicule după nume client, telefon sau număr mașină."""
    conn = get_connection()
    search_term = f"%{query}%"
    cursor = conn.execute (
        """
        SELECT * FROM vehicles
        WHERE client_name LIKE ? OR phone_number LIKE ? OR car_plate LIKE ?
        ORDER BY expiration_date ASC
        """, (search_term, search_term, search_term)
    )
    rows = cursor.fetchall()
    conn.close()
    return [_row_to_vehicle(row) for row in rows]

def get_vehicles_for_notification(days_before: int) -> List[Vehicle]:
    """
    Returnează vehiculele care necesită notificare pentru un anumit prag,
    incluzand si cele care au eroare la trimitere si trebuie reincercat.
    """
    today = datetime.now(pytz.utc).date()
    target_date = today + timedelta(days=days_before)
    expiration_year = target_date.year
    notification_type = f'{days_before}_days'

    conn = get_connection()
    cursor = conn.execute(
        """
        SELECT v.* FROM vehicles v
        LEFT JOIN notifications n ON v.id = n.vehicle_id AND n.notification_type = ? AND n.expiration_year = ?
        WHERE v.expiration_date = ?
          AND (n.id IS NULL OR (n.status = 'EROARE' AND n.retry_count < 5))
        """, (notification_type, expiration_year, target_date)
    )
    rows = cursor.fetchall()
    conn.close()
    return [_row_to_vehicle(row) for row in rows]

def add_notification(vehicle_id: int, notification_type: str, status: str, expiration_year: int, retry_count: int = 0):
    """Adaugă o înregistrare de notificare în baza de date."""
    conn = get_connection()
    with conn:
        conn.execute(
            """
            INSERT INTO notifications (vehicle_id, notification_type, sent_date, status, expiration_year, retry_count)
            VALUES (?, ?, ?, ?, ?, ?)
            """, (vehicle_id, notification_type, date.today(), status, expiration_year, retry_count)
        )

def get_notification_status_for_vehicle(vehicle_id: int, expiration_year: int) -> dict[str, str]:
    """
    Returneaza un dictionar cu statusul notificarilor pentru un vehicul.
    """
    conn = get_connection()
    cursor = conn.execute(
        """
        SELECT notification_type, status FROM notifications
        WHERE vehicle_id = ? AND expiration_year = ?
        """, (vehicle_id, expiration_year)
    )
    rows = cursor.fetchall()
    conn.close()
    return {row['notification_type']: row['status'] for row in rows}


def get_notification(vehicle_id: int, notification_type: str, expiration_year: int) -> Optional[dict]:
    """Returneaza o notificare specifica pentru un vehicul."""
    conn = get_connection()
    cursor = conn.execute(
        """
        SELECT * FROM notifications
        WHERE vehicle_id = ? AND notification_type = ? AND expiration_year = ?
        """, (vehicle_id, notification_type, expiration_year)
    )
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None


def update_notification(notification_id: int, status: str, retry_count: int):
    """Actualizează o notificare existentă."""
    conn = get_connection()
    with conn:
        conn.execute(
            """
            UPDATE notifications
            SET status = ?, sent_date = ?, retry_count = ?
            WHERE id = ?
            """, (status, date.today(), retry_count, notification_id)
        )


def delete_notifications_for_vehicle(vehicle_id: int):
    """Șterge toate notificările asociate unui vehicul."""
    conn = get_connection()
    with conn:
        conn.execute("DELETE FROM notifications WHERE vehicle_id = ?", (vehicle_id,))

# La prima importare a modului, se asigura ca BD-ul e initializat
initialize_database()
