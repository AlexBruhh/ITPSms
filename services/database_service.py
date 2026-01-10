import sqlite3
import configparser
import os 
from datetime import date, datetime, timedelta
from typing import List, Optional

from models.vehicle import Vehicle

import sqlite3
import os 
from datetime import date
from typing import List, Optional

from models.vehicle import Vehicle
from services.config_service import config_service

def get_db_path():
    return config_service.get('DEFAULT', 'DB_PATH', 'database/itp_reminder.db')

def _set_file_permissions(file_path: str):
    """
    Setează permisiunile fișierului pentru a fi citit/scris doar de proprietar.
    Funcționează pe sisteme de tip Unix (Linux, macOS). Pe Windows, os.chmod este limitat.
    """
    if os.name == 'posix':  # Pentru sisteme Unix-like
        try:
            os.chmod(file_path, 0o600)
            print(f"Permisiuni setate pentru {file_path} la 0o600.")
        except OSError as e:
            print(f"Eroare la setarea permisiunilor pentru {file_path}: {e}")
    else:
        print(f"Setarea permisiunilor complete nu este suportată direct pe {os.name} cu os.chmod pentru {file_path}. Necesita API-uri specifice OS-ului (ex: pywin32 pentru Windows ACLs).")


def get_connection():
    """Creează și returnează o conexiune la baza de date."""
    conn = sqlite3.connect(get_db_path(), detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    return conn

def initialize_database():
    """Creează tabelele pentru vehicule și notificări dacă nu există și setează permisiuni."""
    
    # Asigură-te că directorul database există
    db_dir = os.path.dirname(get_db_path())
    if not os.path.exists(db_dir):
        os.makedirs(db_dir)
        
    conn = get_connection()
    cursor = conn.cursor()
    
    # Modificarea tabelului `vehicles`
    cursor.execute("PRAGMA foreign_keys=off;")
    cursor.execute("BEGIN TRANSACTION;")
    try:
        # Verifică dacă coloanele există înainte de a le șterge
        cursor.execute("PRAGMA table_info(vehicles);")
        columns = [info[1] for info in cursor.fetchall()]
        
        if 'notification_status' in columns or 'last_notification_date' in columns:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS vehicles_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    client_name TEXT NOT NULL,
                    phone_number TEXT NOT NULL,
                    car_plate TEXT NOT NULL UNIQUE,
                    expiration_date DATE NOT NULL
                )
            """)
            cursor.execute("""
                INSERT INTO vehicles_new (id, client_name, phone_number, car_plate, expiration_date)
                SELECT id, client_name, phone_number, car_plate, expiration_date FROM vehicles
            """)
            cursor.execute("DROP TABLE vehicles")
            cursor.execute("ALTER TABLE vehicles_new RENAME TO vehicles")
    except sqlite3.OperationalError:
        # Tabela `vehicles` nu există, o creăm de la zero
        cursor.execute("""
            CREATE TABLE vehicles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_name TEXT NOT NULL,
                phone_number TEXT NOT NULL,
                car_plate TEXT NOT NULL UNIQUE,
                expiration_date DATE NOT NULL
            )
        """)

    cursor.execute("COMMIT;")
    cursor.execute("PRAGMA foreign_keys=on;")

    # Crearea tabelului `notifications`
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id INTEGER NOT NULL,
            notification_type TEXT NOT NULL,
            sent_date DATE NOT NULL,
            status TEXT NOT NULL,
            expiration_year INTEGER NOT NULL,
            FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE
        )
    """)
    conn.commit()
    conn.close()

    # Setează permisiunile pentru fișierul bazei de date
    _set_file_permissions(get_db_path())
    # Setează permisiunile pentru fișierul de configurare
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
    cursor = conn.cursor()
    try:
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
        # Car plate already exists
        return None
    finally:
        conn.close()

def update_vehicle(vehicle: Vehicle):
    """Actualizează datele unui vehicul existent."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute (
        """
        UPDATE vehicles
        SET client_name = ?, phone_number = ?, car_plate = ?, expiration_date = ?
        WHERE id = ?
        """, (vehicle.client_name, vehicle.phone_number, vehicle.car_plate.upper(), vehicle.expiration_date, vehicle.id)
    )
    conn.commit()
    conn.close()

def delete_vehicle(vehicle_id: int):
    """Șterge un vehicul din baza de date după ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM vehicles WHERE id = ?", (vehicle_id,))
    conn.commit()
    conn.close()

def get_all_vehicles() -> List[Vehicle]:
    """Returnează o listă cu toate vehiculele din baza de date."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM vehicles ORDER BY expiration_date ASC")
    rows = cursor.fetchall()
    conn.close()
    return [_row_to_vehicle(row) for row in rows]

def search_vehicles(query: str) -> List[Vehicle]:
    """Caută vehicule după nume client, telefon sau număr mașină."""
    conn = get_connection()
    cursor = conn.cursor()
    search_term = f"%{query}%"
    cursor.execute (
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
    Returnează vehiculele care necesită notificare pentru un anumit prag (ex. 30 de zile).
    Se exclud cele care au primit deja o notificare de acest tip pentru anul curent de expirare.
    """
    today = date.today()
    target_date = today + timedelta(days=days_before)
    expiration_year = target_date.year

    notification_type = f'{days_before}_days'

    conn = get_connection()
    cursor = conn.cursor()

    query = f"""
        SELECT v.* FROM vehicles v
        WHERE v.expiration_date = ?
        AND NOT EXISTS (
            SELECT 1 FROM notifications n
            WHERE n.vehicle_id = v.id
            AND n.notification_type = ?
            AND n.expiration_year = ?
        )
    """
    
    cursor.execute(query, (target_date, notification_type, expiration_year))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [_row_to_vehicle(row) for row in rows]

def add_notification(vehicle_id: int, notification_type: str, status: str, expiration_year: int):
    """Adaugă o înregistrare de notificare în baza de date."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute (
        """
        INSERT INTO notifications (vehicle_id, notification_type, sent_date, status, expiration_year)
        VALUES (?, ?, ?, ?, ?)
        """, (vehicle_id, notification_type, date.today(), status, expiration_year)
    )
    conn.commit()
    conn.close()

def get_notification_status_for_vehicle(vehicle_id: int, expiration_year: int) -> List[str]:
    """Returnează tipurile de notificări trimise pentru un vehicul într-un an."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute (
        """
        SELECT notification_type FROM notifications
        WHERE vehicle_id = ? AND expiration_year = ? AND status = 'TRIMIS'
        """, (vehicle_id, expiration_year)
    )
    rows = cursor.fetchall()
    conn.close()
    return [row['notification_type'] for row in rows]

def delete_notifications_for_vehicle(vehicle_id: int):
    """Șterge toate notificările asociate unui vehicul."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM notifications WHERE vehicle_id = ?", (vehicle_id,))
    conn.commit()
    conn.close()

# La prima importare a modului, se asigura ca BD-ul e initializat
initialize_database()