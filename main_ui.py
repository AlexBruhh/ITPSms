# Continutul pentru main_ui.py
import sys
from PySide6.QtWidgets import QApplication
from ui.main_window import MainWindow, check_and_prompt_for_company_details

# Paleta de culori si stiluri QSS pentru un design modern
dark_theme_qss = """
    QWidget {
        background-color: #2b2b2b;
        color: #f0f0f0;
        font-family: "Segoe UI", "Cantarell", "Fira Sans", "Droid Sans", "Helvetica Neue", sans-serif;
        font-size: 10pt;
    }
    QMainWindow, QDialog {
        background-color: #2b2b2b;
    }
    QTableView {
        background-color: #3c3c3c;
        border: 1px solid #4f4f4f;
        gridline-color: #4f4f4f;
    }
    QTableView::item:selected {
        background-color: #5a9bcf;
        color: white;
    }
    QHeaderView::section {
        background-color: #4f4f4f;
        color: #f0f0f0;
        padding: 4px;
        border: 1px solid #2b2b2b;
        font-weight: bold;
    }
    QLineEdit, QTextEdit, QDateEdit {
        background-color: #3c3c3c;
        border: 1px solid #4f4f4f;
        border-radius: 4px;
        padding: 5px;
    }
    QLineEdit:focus, QTextEdit:focus, QDateEdit:focus {
        border: 1px solid #5a9bcf;
    }
    QPushButton {
        background-color: #4a4a4a;
        color: #f0f0f0;
        border: 1px solid #4f4f4f;
        border-radius: 4px;
        padding: 6px 12px;
        font-weight: bold;
    }
    QPushButton:hover {
        background-color: #5a5a5a;
    }
    QPushButton:pressed {
        background-color: #5a9bcf;
        border: 1px solid #5a9bcf;
    }
    /* Stil special pentru butoanele de actiune primara */
    QPushButton#add_button, QPushButton#save_button {
        background-color: #5a9bcf;
    }
    QPushButton#add_button:hover, QPushButton#save_button:hover {
        background-color: #6abfef;
    }
    QScrollBar:vertical, QScrollBar:horizontal {
        border: none;
        background: #3c3c3c;
        width: 10px;
        margin: 0px 0px 0px 0px;
    }
    QScrollBar::handle {
        background: #5a5a5a;
        min-height: 20px;
        border-radius: 5px;
    }
    QScrollBar::add-line, QScrollBar::sub-line {
        height: 0px;
        background: none;
    }
    QMessageBox {
        background-color: #3c3c3c;
    }
"""

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet(dark_theme_qss)
    
    # Verifica si solicita detaliile firmei la pornire
    check_and_prompt_for_company_details()
    
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
