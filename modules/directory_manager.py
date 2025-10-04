# Fichier : modules/directory_manager.py
import os
import re
import shutil
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class DirectoryManager:
    def __init__(self, base_dir_name="TheraClients"):
        self.base_path = Path.home() / "Documents" / base_dir_name
        self._ensure_base_directory_exists()

    def _ensure_base_directory_exists(self):
        self.base_path.mkdir(parents=True, exist_ok=True)

    def _sanitize_name(self, name):
        name = name.replace(' ', '_')
        return re.sub(r'[<>:"/\\|?*]', '', name)

    def create_client_directory(self, client_name):
        sanitized_name = self._sanitize_name(client_name)
        client_path = self.base_path / sanitized_name
        try:
            (client_path / "Factures").mkdir(parents=True, exist_ok=True)
            (client_path / "Tests").mkdir(parents=True, exist_ok=True)
            (client_path / "Notes").mkdir(parents=True, exist_ok=True)
            return client_path
        except OSError as e:
            logging.error(f"Erreur création dossier client {client_name}: {e}")
            raise

    def get_client_directory(self, client_name):
        sanitized_name = self._sanitize_name(client_name)
        return self.base_path / sanitized_name

    def get_subdirectory_path(self, client_name, sub_dir):
        client_path = self.get_client_directory(client_name)
        return client_path / sub_dir

    def delete_client_directory(self, client_name):
        try:
            sanitized_name = self._sanitize_name(client_name)
            client_path = self.base_path / sanitized_name
            if client_path.exists() and client_path.is_dir():
                shutil.rmtree(client_path)
            return True
        except OSError as e:
            logging.error(f"Erreur suppression dossier client {client_name}: {e}")
            return False