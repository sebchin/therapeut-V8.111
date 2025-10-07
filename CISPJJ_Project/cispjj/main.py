import sys
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QTabWidget, QTextEdit, QLineEdit, QPushButton, QListWidget,
                             QDialog, QFormLayout, QLabel, QMessageBox, QListWidgetItem,
                             QComboBox, QInputDialog)
from PyQt5.QtCore import Qt

# Adjust path to import from parent directory
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from cispjj.database import DatabaseManager
from cispjj.api_client import LegifranceApiClient
from cispjj.ai_manager import AIManager

def get_app_data_path(file_name):
    """
    Determines the correct path for data files, whether running as a script or a frozen exe.
    This ensures the database is stored in a predictable location.
    """
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        # Running as a bundled executable (PyInstaller)
        application_path = os.path.dirname(sys.executable)
    else:
        # Running as a normal script
        # The script is in CISPJJ_Project/cispjj/main.py, so we go up one level to get to CISPJJ_Project
        application_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

    data_dir = os.path.join(application_path, 'data')
    os.makedirs(data_dir, exist_ok=True)
    return os.path.join(data_dir, file_name)

class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Paramètres")
        self.layout = QFormLayout(self)

        # Légifrance API Settings
        self.layout.addRow(QLabel("<b>API Légifrance</b>"))
        self.client_id_input = QLineEdit()
        self.client_secret_input = QLineEdit()
        self.client_secret_input.setEchoMode(QLineEdit.Password)
        self.layout.addRow(QLabel("Client ID:"), self.client_id_input)
        self.layout.addRow(QLabel("Client Secret:"), self.client_secret_input)

        # AI Settings
        self.layout.addRow(QLabel("<b>Assistant IA</b>"))
        self.ai_provider_combo = QComboBox()
        self.ai_provider_combo.addItems(["gemini", "openai", "anthropic"])
        self.layout.addRow(QLabel("Fournisseur IA:"), self.ai_provider_combo)

        self.gemini_key_input = QLineEdit()
        self.gemini_key_input.setEchoMode(QLineEdit.Password)
        self.openai_key_input = QLineEdit()
        self.openai_key_input.setEchoMode(QLineEdit.Password)
        self.anthropic_key_input = QLineEdit()
        self.anthropic_key_input.setEchoMode(QLineEdit.Password)
        self.layout.addRow(QLabel("Clé API Gemini:"), self.gemini_key_input)
        self.layout.addRow(QLabel("Clé API OpenAI:"), self.openai_key_input)
        self.layout.addRow(QLabel("Clé API Anthropic:"), self.anthropic_key_input)


        self.buttons = QHBoxLayout()
        self.ok_button = QPushButton("OK")
        self.ok_button.clicked.connect(self.accept)
        self.cancel_button = QPushButton("Annuler")
        self.cancel_button.clicked.connect(self.reject)
        self.buttons.addWidget(self.ok_button)
        self.buttons.addWidget(self.cancel_button)
        self.layout.addRow(self.buttons)

    def get_settings(self):
        return {
            "legifrance_client_id": self.client_id_input.text(),
            "legifrance_client_secret": self.client_secret_input.text(),
            "ai_provider": self.ai_provider_combo.currentText(),
            "gemini_api_key": self.gemini_key_input.text(),
            "openai_api_key": self.openai_key_input.text(),
            "anthropic_api_key": self.anthropic_key_input.text()
        }

    def set_settings(self, settings):
        self.client_id_input.setText(settings.get("legifrance_client_id", ""))
        self.client_secret_input.setText(settings.get("legifrance_client_secret", ""))
        self.ai_provider_combo.setCurrentText(settings.get("ai_provider", "gemini"))
        self.gemini_key_input.setText(settings.get("gemini_api_key", ""))
        self.openai_key_input.setText(settings.get("openai_api_key", ""))
        self.anthropic_key_input.setText(settings.get("anthropic_api_key", ""))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CISPJJ - Centre d'Information Syndicale de la Protection Judiciaire de la Jeunesse")
        self.setGeometry(100, 100, 1200, 800)

        # Use a robust path for the database
        db_path = get_app_data_path('cispjj.db')
        self.db_manager = DatabaseManager(db_name=db_path)

        self.api_client = None
        self.ai_manager = AIManager(self.db_manager)

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)

        self.create_toolbar()
        self.create_tabs()
        self.connect_signals()

        self.load_documents_from_db()

    def create_toolbar(self):
        self.toolbar = self.addToolBar("Main Toolbar")
        self.update_db_button = QPushButton("Mettre à jour via API")
        self.settings_button = QPushButton("Paramètres")
        self.toolbar.addWidget(self.update_db_button)
        self.toolbar.addWidget(self.settings_button)

    def create_tabs(self):
        self.tabs = QTabWidget()
        self.layout.addWidget(self.tabs)

        # Tab 1: Document Browser
        self.documents_tab = QWidget()
        self.tabs.addTab(self.documents_tab, "Documents")
        self.documents_layout = QHBoxLayout(self.documents_tab)

        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Rechercher un document...")
        self.search_button = QPushButton("Rechercher")
        self.document_list = QListWidget()
        self.document_view = QTextEdit()
        self.document_view.setReadOnly(True)

        search_layout = QHBoxLayout()
        search_layout.addWidget(self.search_bar)
        search_layout.addWidget(self.search_button)

        left_panel = QVBoxLayout()
        left_panel.addLayout(search_layout)
        left_panel.addWidget(self.document_list)

        self.documents_layout.addLayout(left_panel, 1)
        self.documents_layout.addWidget(self.document_view, 2)

        # Tab 2: AI Assistant
        self.ai_tab = QWidget()
        self.tabs.addTab(self.ai_tab, "Assistant IA")
        self.ai_layout = QHBoxLayout(self.ai_tab)

        self.chat_view = QTextEdit()
        self.chat_view.setReadOnly(True)
        self.chat_input = QLineEdit()
        self.chat_input.setPlaceholderText("Discutez avec l'IA...")
        self.send_button = QPushButton("Envoyer")

        chat_layout_inner = QHBoxLayout()
        chat_layout_inner.addWidget(self.chat_input)
        chat_layout_inner.addWidget(self.send_button)

        chat_container = QVBoxLayout()
        chat_container.addWidget(self.chat_view)
        chat_container.addLayout(chat_layout_inner)

        editor_layout = QVBoxLayout()
        self.text_editor = QTextEdit()
        self.send_editor_to_ai_button = QPushButton("Analyser le texte avec l'IA")
        editor_layout.addWidget(self.text_editor)
        editor_layout.addWidget(self.send_editor_to_ai_button)

        self.ai_layout.addLayout(chat_container, 1)
        self.ai_layout.addLayout(editor_layout, 1)

    def connect_signals(self):
        # Toolbar
        self.settings_button.clicked.connect(self.open_settings)
        self.update_db_button.clicked.connect(self.update_from_api)
        # Document Tab
        self.search_button.clicked.connect(self.search_local_documents)
        self.search_bar.returnPressed.connect(self.search_local_documents)
        self.document_list.itemClicked.connect(self.display_document_content)
        # AI Tab
        self.send_button.clicked.connect(self.send_chat_message)
        self.chat_input.returnPressed.connect(self.send_chat_message)
        self.send_editor_to_ai_button.clicked.connect(self.send_editor_content_to_ai)

    def load_documents_from_db(self, query=None):
        self.document_list.clear()
        if query:
            documents = self.db_manager.search_documents(query)
        else:
            documents = self.db_manager.get_documents()

        for doc_id, title in documents:
            item = QListWidgetItem(title)
            item.setData(Qt.UserRole, doc_id)
            self.document_list.addItem(item)

    def display_document_content(self, item):
        doc_id = item.data(Qt.UserRole)
        content = self.db_manager.get_document_content(doc_id)
        self.document_view.setText(content)

    def search_local_documents(self):
        query = self.search_bar.text()
        self.load_documents_from_db(query)

    def open_settings(self):
        dialog = SettingsDialog(self)

        # Load all settings from DB
        settings = {
            "legifrance_client_id": self.db_manager.get_setting("legifrance_client_id"),
            "legifrance_client_secret": self.db_manager.get_setting("legifrance_client_secret"),
            "ai_provider": self.db_manager.get_setting("ai_provider"),
            "gemini_api_key": self.db_manager.get_setting("gemini_api_key"),
            "openai_api_key": self.db_manager.get_setting("openai_api_key"),
            "anthropic_api_key": self.db_manager.get_setting("anthropic_api_key")
        }
        dialog.set_settings(settings)

        if dialog.exec_() == QDialog.Accepted:
            new_settings = dialog.get_settings()
            for key, value in new_settings.items():
                self.db_manager.set_setting(key, value)
            QMessageBox.information(self, "Succès", "Paramètres enregistrés.")
            self.api_client = None # Reset client to force re-authentication

    def init_api_client(self):
        if self.api_client and self.api_client.access_token:
            return True

        client_id = self.db_manager.get_setting("legifrance_client_id")
        client_secret = self.db_manager.get_setting("legifrance_client_secret")

        if not client_id or not client_secret:
            QMessageBox.warning(self, "Erreur", "Veuillez configurer vos identifiants API Légifrance dans les paramètres.")
            return False

        self.api_client = LegifranceApiClient(client_id, client_secret)
        if not self.api_client.access_token:
            QMessageBox.critical(self, "Échec de l'authentification", "Impossible d'obtenir un jeton d'accès. Vérifiez vos identifiants API Légifrance.")
            self.api_client = None
            return False
        return True

    def update_from_api(self):
        if not self.init_api_client():
            return

        # Prompt the user for a search query
        query, ok = QInputDialog.getText(self, 'Recherche API', 'Entrez les termes de recherche:')

        if not ok or not query:
            return # User cancelled or entered nothing

        QApplication.setOverrideCursor(Qt.WaitCursor)

        try:
            # Step 1: Search for articles
            # Based on our hypothetical client, this returns a list of article stubs
            search_results = self.api_client.search(query)

            if not search_results or "results" not in search_results:
                QMessageBox.warning(self, "Aucun résultat", f"La recherche API pour '{query}' n'a retourné aucun résultat ou le format de la réponse est inattendu.")
                return

            articles_added = 0
            # Step 2: Fetch details for each article and add to the database
            for article_stub in search_results["results"]:
                article_id = article_stub.get("id")
                if not article_id:
                    continue

                # Fetch full details
                details_response = self.api_client.fetch_article_details(article_id)
                if not details_response or "article" not in details_response:
                    continue

                article = details_response["article"]

                # Add to database
                self.db_manager.add_document(
                    title=article.get("title", "Titre non disponible"),
                    content=article.get("text", "Contenu non disponible"),
                    source=article.get("url", self.api_client.base_url),
                    date=article.get("date", "Date non disponible")
                )
                articles_added += 1

            # Step 3: Refresh the UI
            self.load_documents_from_db()
            QMessageBox.information(self, "Mise à jour terminée", f"{articles_added} document(s) ont été ajouté(s) à la base de données.")

        except Exception as e:
            QMessageBox.critical(self, "Erreur lors de la mise à jour", f"Une erreur inattendue est survenue: {e}")
        finally:
            QApplication.restoreOverrideCursor()

    def send_chat_message(self):
        prompt = self.chat_input.text()
        if not prompt:
            return

        self.chat_view.append(f"<b>Vous:</b> {prompt}")
        self.chat_input.clear()

        # To prevent UI freeze, this should be run in a separate thread in a real app
        QApplication.setOverrideCursor(Qt.WaitCursor)
        response = self.ai_manager.get_response(prompt)
        QApplication.restoreOverrideCursor()

        self.chat_view.append(f"<b>IA:</b> {response}")

    def send_editor_content_to_ai(self):
        prompt = self.text_editor.toPlainText()
        if not prompt:
            QMessageBox.warning(self, "Texte vide", "L'éditeur de texte est vide.")
            return

        self.chat_view.append(f"<b>Vous (depuis l'éditeur):</b> {prompt[:100]}...")

        QApplication.setOverrideCursor(Qt.WaitCursor)
        response = self.ai_manager.get_response(prompt)
        QApplication.restoreOverrideCursor()

        self.chat_view.append(f"<b>IA:</b> {response}")


if __name__ == '__main__':
    app = QApplication(sys.argv)
    main_window = MainWindow()
    main_window.show()
    sys.exit(app.exec_())