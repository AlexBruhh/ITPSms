import logging
import threading
import requests
import os
import subprocess
import sys
from packaging.version import parse as parse_version

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QMessageBox, QProgressDialog, QApplication


# It's important that this version is updated with each new release.
CURRENT_VERSION = "1.0.0"

# URL for the GitHub API to get the latest release information.
# This should point to your public repository.
GITHUB_API_LATEST_RELEASE_URL = "https://api.github.com/repos/AlexBruhh/ITPSms/releases/latest"

log = logging.getLogger(__name__)


class UpdateChecker(QObject):
    """
    Checks for updates in a separate thread and signals the main thread
    when an update is available.
    """
    update_available = Signal(str, str)  # version, url

    def __init__(self, parent=None):
        super().__init__(parent)
        self._thread = threading.Thread(target=self.run, daemon=True)

    def check(self):
        """Starts the check in a background thread."""
        self._thread.start()

    def run(self):
        """The function that runs in the background thread."""
        try:
            log.info(f"Checking for updates from {GITHUB_API_LATEST_RELEASE_URL}...")
            response = requests.get(GITHUB_API_LATEST_RELEASE_URL, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            # The version is expected to be in the tag_name (e.g., "v1.1.0" or "1.1.0")
            latest_version_str = data["tag_name"].lstrip('v')
            
            # Find the download URL from the assets
            if not data["assets"]:
                log.error("Latest release has no assets.")
                return
            download_url = data["assets"][0]["browser_download_url"]

            current_version = parse_version(CURRENT_VERSION)
            latest_version = parse_version(latest_version_str)

            log.info(f"Current version: {current_version}, Latest version: {latest_version}")

            if latest_version > current_version:
                log.info(f"New version available: {latest_version_str}")
                self.update_available.emit(latest_version_str, download_url)
            else:
                log.info("Application is up to date.")

        except requests.exceptions.RequestException as e:
            log.error(f"Could not check for updates: {e}")
        except (ValueError, KeyError, IndexError) as e:
            log.error(f"Invalid release format from GitHub API: {e}")


class UpdateDownloader(QObject):
    """
    Handles downloading the update file and launching the installer.
    """
    def __init__(self, url, version, parent=None):
        super().__init__(parent)
        self.url = url
        self.version = version
        self.parent = parent

    def start_download(self):
        reply = QMessageBox.information(
            self.parent,
            "Update Disponibil",
            f"O nouă versiune ({self.version}) este disponibilă.\n"
            "Doriți să o descărcați și să o instalați acum?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            self._download_file()

    def _download_file(self):
        try:
            with requests.get(self.url, stream=True) as r:
                r.raise_for_status()
                total_size = int(r.headers.get('content-length', 0))
                
                # Define a temporary file path
                temp_dir = QApplication.instance().property("temp_dir") or "/tmp"
                file_name = self.url.split("/")[-1]
                temp_path = os.path.join(temp_dir, file_name)

                progress_dialog = QProgressDialog("Se descarcă update-ul...", "Anulare", 0, total_size, self.parent)
                progress_dialog.setModal(True)
                progress_dialog.show()
                
                downloaded_size = 0
                with open(temp_path, 'wb') as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        if progress_dialog.wasCanceled():
                            log.info("Update download canceled by user.")
                            return
                        f.write(chunk)
                        downloaded_size += len(chunk)
                        progress_dialog.setValue(downloaded_size)
                
                progress_dialog.setValue(total_size)
                log.info(f"Downloaded update to {temp_path}")
                self._run_installer(temp_path)

        except requests.exceptions.RequestException as e:
            log.error(f"Failed to download update: {e}")
            QMessageBox.critical(self.parent, "Eroare", "Nu s-a putut descărca fișierul de update.")
        except IOError as e:
            log.error(f"Failed to save update file: {e}")
            QMessageBox.critical(self.parent, "Eroare", "Nu s-a putut salva fișierul de update.")

    def _run_installer(self, installer_path):
        QMessageBox.information(
            self.parent,
            "Instalare Update",
            "Descărcarea s-a finalizat. Acum se va lansa installer-ul. "
            "Aplicația se va închide."
        )
        # Use subprocess.Popen to run the installer independently
        try:
            subprocess.Popen([installer_path, '/SILENT'], shell=False)
            # Close the current application
            QApplication.instance().quit()
        except OSError as e:
            log.error(f"Failed to run installer: {e}")
            QMessageBox.critical(self.parent, "Eroare", f"Nu s-a putut porni installer-ul:\n{e}")
        except Exception as e:
            log.error(f"An unexpected error occurred when running the installer: {e}")
