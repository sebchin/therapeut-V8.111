from PyQt5.QtWidgets import (QMainWindow, QWidget, QTabWidget, QVBoxLayout,
                             QMessageBox, QMenu, QListWidgetItem, QDialog, QInputDialog, QToolBar, QPushButton, QWizard, QWizardPage, QLabel, QLineEdit)
from PyQt5.QtCore import Qt, QTimer
from datetime import datetime
import json
import logging

from modules.database import DatabaseManager
from modules.directory_manager import DirectoryManager
from modules.test_manager import TestManager
from modules.email_manager import EmailManager
from modules.financial_manager import FinancialManager
from modules.help_manager import HelpManager
from modules.email_config_dialog import EmailConfigDialog
from modules.ui_client_dashboard import ClientDashboard
from modules.ui_cabinet_dashboard import CabinetDashboard
from modules.ui_financial_dashboard import FinancialDashboard
from modules.ui_dialogs import (NewClientDialog, TherapistInfoDialog, SmtpWizard, ServiceDialog, SelectServiceDialog, AppointmentDialog, InvoiceStatusDialog)
from modules.ui_configuration_window import ConfigurationWindow
from modules.ui_revenue_book import ModernRevenueBookWidget
from modules.theme_manager import ThemeManager
from modules.ui_help_settings_dialog import HelpSettingsDialog
from modules.ui_template_editor_widget import TemplateEditorDialog
from modules.ui_note_editor_widget import SelectTemplateDialog, NoteEditorDialog
from modules.ui_import_document_dialog import ImportDocumentDialog
from modules.ui_test_widgets import TestRunnerDialog, ResultsDialog, TestSelectionDialog
from modules.ui_debug_window import show_debug_window
from modules.debug_logger import debug_logger, log_ui_operation, log_error_with_context
from docx import Document
from pathlib import Path

class MainWindow(QMainWindow):
    def __init__(self):
        print("DEBUG - Début initialisation MainWindow")
        super().__init__()
        print("DEBUG - Super() appelé")
        self.setWindowTitle("Gestionnaire Thérapeute V8.1.3b")
        self.setGeometry(100, 100, 1400, 900)
        print("DEBUG - Fenêtre configurée")

        print("DEBUG - Initialisation db_manager...")
        self.db_manager = DatabaseManager()
        print("🚀 DEBUG - db_manager initialisé")
        # La connexion est déjà établie par le constructeur de DatabaseManager
        
        print("🚀 DEBUG - Initialisation dir_manager...")
        self.dir_manager = DirectoryManager()
        print("🚀 DEBUG - dir_manager initialisé")
        
        print("🚀 DEBUG - Initialisation test_manager...")
        self.test_manager = TestManager()
        print("🚀 DEBUG - test_manager initialisé")
        
        print("🚀 DEBUG - Initialisation financial_manager...")
        self.financial_manager = FinancialManager(self.db_manager)
        print("🚀 DEBUG - financial_manager initialisé")
        
        print("🚀 DEBUG - Initialisation email_manager...")
        self.email_manager = EmailManager(self.db_manager)
        print("🚀 DEBUG - email_manager initialisé")
        
        print("🚀 DEBUG - Initialisation help_manager...")
        self.help_manager = HelpManager(db_manager=self.db_manager)  # Initialiser HelpManager
        print("🚀 DEBUG - help_manager initialisé")
        
        print("🚀 DEBUG - Initialisation theme_manager...")
        self.theme_manager = ThemeManager(db_manager=self.db_manager)
        print("🚀 DEBUG - theme_manager initialisé")

        self.current_client_id = None

        print("🚀 DEBUG - Début init_ui...")
        self.init_ui()
        print("🚀 DEBUG - init_ui terminé")
        
        print("🚀 DEBUG - Début connect_signals...")
        self.connect_signals()
        print("🚀 DEBUG - connect_signals terminé")
        
        print("🚀 DEBUG - Début refresh_all_data...")
        self.refresh_all_data()
        print("🚀 DEBUG - refresh_all_data terminé")
        
        # Initialiser les gestionnaires du dashboard cabinet
        print("🚀 DEBUG - Début set_managers cabinet...")
        self.cabinet_dashboard.set_managers(self.db_manager, self.email_manager, self.test_manager, self.dir_manager)
        print("🚀 DEBUG - set_managers cabinet terminé")
        
        # Connecter le signal d'événement personnel créé (sera fait dans set_managers)
        # if hasattr(self.cabinet_dashboard, 'time_grid_agenda'):
        #     self.cabinet_dashboard.time_grid_agenda.personal_event_created.connect(self.on_personal_event_created)

        # Vérifier premier lancement pour onboarding
        print("🚀 DEBUG - Début check_first_launch...")
        self.check_first_launch()
        print("🚀 DEBUG - check_first_launch terminé")

        print("🚀 DEBUG - Configuration timer rappels...")
        # DÉSACTIVÉ : Le système de rappels SMTP cause des freezes
        # QTimer.singleShot(2000, self.check_and_send_reminders)
        print("🚀 DEBUG - Timer rappels DÉSACTIVÉ (cause des freezes SMTP)")
        
        # NOUVEAU: Configuration du thème
        print("🚀 DEBUG - Application du thème utilisateur...")
        self.apply_user_theme()
        print("🚀 DEBUG - Thème utilisateur appliqué")
        
        # NOUVEAU: Configuration des styles
        print("🚀 DEBUG - Configuration des styles QSS...")
        self.apply_main_window_styles()
        print("🚀 DEBUG - Styles QSS configurés")
        
        # NOUVEAU: Application des effets visuels
        print("🚀 DEBUG - Application des effets visuels...")
        self.apply_visual_effects()
        print("🚀 DEBUG - Effets visuels appliqués")
        
        print("🚀 DEBUG - Initialisation MainWindow TERMINÉE")

    def refresh_all_data(self):
        """Rafraîchit toutes les données de l'interface"""
        print("🚀 DEBUG - refresh_all_data: Début rafraîchissement...")
        try:
            print("🚀 DEBUG - refresh_all_data: Rafraîchissement liste clients...")
            self.refresh_client_list()
            print("🚀 DEBUG - refresh_all_data: Liste clients rafraîchie")
            
            print("🚀 DEBUG - refresh_all_data: Rafraîchissement données financières...")
            self.refresh_financial_data()
            print("🚀 DEBUG - refresh_all_data: Données financières rafraîchies")
            
            print("🚀 DEBUG - refresh_all_data: Rafraîchissement agenda...")
            self.refresh_appointments_for_date()
            print("🚀 DEBUG - refresh_all_data: Agenda rafraîchi")
            
            print("🚀 DEBUG - refresh_all_data: Rafraîchissement dashboard cabinet...")
            self.refresh_cabinet_dashboard()
            print("🚀 DEBUG - refresh_all_data: Dashboard cabinet rafraîchi")
            
            print("🚀 DEBUG - refresh_all_data: TERMINÉ")
        except Exception as e:
            print(f"🚀 DEBUG - refresh_all_data: ERREUR - {e}")
            import traceback
            traceback.print_exc()

    def init_ui(self):
        print("🚀 DEBUG - init_ui: Création central_widget...")
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        layout = QVBoxLayout(self.central_widget)
        print("🚀 DEBUG - init_ui: Layout créé")

        # Barre d'outils avec bouton de configuration
        toolbar = QToolBar("Outils")
        self.addToolBar(toolbar)
        
        config_btn = QPushButton("⚙️ Configuration")
        config_btn.clicked.connect(self.show_configuration)
        config_btn.setToolTip("Ouvre la fenêtre de configuration générale et de l'aide")
        config_btn.setStyleSheet("""
            QPushButton {
                background-color: #2c3e50;
                color: white;
                border: 1px solid #34495e;
                border-radius: 4px;
                padding: 5px 15px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #34495e;
                border-color: #415b76;
            }
            QPushButton:pressed {
                background-color: #415b76;
            }
        """)
        toolbar.addWidget(config_btn)
        
        # Bouton de sélecteur de thème
        theme_btn = QPushButton("🎨 Thèmes")
        theme_btn.clicked.connect(self.open_theme_selector)
        theme_btn.setToolTip("Changer l'apparence de l'application")
        theme_btn.setStyleSheet("""
            QPushButton {
                background-color: #8e44ad;
                color: white;
                border: 1px solid #9b59b6;
                border-radius: 4px;
                padding: 5px 15px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #9b59b6;
                border-color: #a569bd;
            }
            QPushButton:pressed {
                background-color: #a569bd;
            }
        """)
        toolbar.addWidget(theme_btn)
        
        # Bouton de debug
        debug_btn = QPushButton("🐛 Debug")
        debug_btn.clicked.connect(self.show_debug_window)
        debug_btn.setToolTip("Ouvre la fenêtre de debug pour diagnostiquer les problèmes")
        debug_btn.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border: 1px solid #c0392b;
                border-radius: 4px;
                padding: 5px 15px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #c0392b;
                border-color: #a93226;
            }
            QPushButton:pressed {
                background-color: #a93226;
            }
        """)
        toolbar.addWidget(debug_btn)

        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.North)
        self.tabs.setMinimumHeight(650)  # Hauteur minimale pour afficher les titres
        self.tabs.setMinimumWidth(1200)  # Largeur minimale pour les titres d'onglets
        
        # Styles pour les onglets avec effets d'ombrage
        self.tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #c0c0c0;
                background-color: white;
                border-radius: 8px;
                margin-top: -1px;
            }
            QTabBar::tab {
                background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #f8f9fa, stop: 1 #e9ecef);
                border: 1px solid #dee2e6;
                border-bottom: none;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                min-width: 120px;
                padding: 8px 16px;
                margin-right: 2px;
                font-weight: bold;
                color: #495057;
            }
            QTabBar::tab:selected {
                background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #ffffff, stop: 1 #f8f9fa);
                border: 2px solid #007bff;
                border-bottom: 2px solid white;
                color: #007bff;
            }
            QTabBar::tab:hover:!selected {
                background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #e3f2fd, stop: 1 #f0f8ff);
                border-color: #90caf9;
                color: #1976d2;
            }
        """)
        
        
        # Créer les dashboards
        print("🚀 DEBUG - init_ui: Création client_dashboard...")
        self.client_dashboard = ClientDashboard(self.db_manager, self.help_manager)
        self.client_dashboard.set_email_manager(self.email_manager)  # Passer l'email manager
        print("🚀 DEBUG - init_ui: client_dashboard créé")
        
        print("🚀 DEBUG - init_ui: Création cabinet_dashboard...")
        self.cabinet_dashboard = CabinetDashboard(self.db_manager, self.help_manager)
        print("🚀 DEBUG - init_ui: cabinet_dashboard créé")
        
        print("🚀 DEBUG - init_ui: Création financial_dashboard...")
        self.financial_dashboard = FinancialDashboard(self.db_manager, self.help_manager)
        print("🚀 DEBUG - init_ui: financial_dashboard créé")

        # Créer l'onglet Livre des Recettes
        print("🚀 DEBUG - init_ui: Création modern_revenue_book_widget...")
        self.modern_revenue_book_widget = ModernRevenueBookWidget(self.db_manager, self)
        print("🚀 DEBUG - init_ui: modern_revenue_book_widget créé")
        
        # Ajouter les 4 onglets avec des titres plus courts
        self.tabs.addTab(self.client_dashboard, "👥 Dossiers Clients")
        self.tabs.addTab(self.cabinet_dashboard, "🏥 Cabinet & Agenda")
        self.tabs.addTab(self.financial_dashboard, "💰 Finances")
        self.tabs.addTab(self.modern_revenue_book_widget, "📚 Livre des Recettes")

        layout.addWidget(self.tabs)
        
        # Appliquer les styles Windows 11 modernes
        self.apply_modern_styles()

        # Activer menu contextuel sur liste clients
        self.client_dashboard.client_list.setContextMenuPolicy(Qt.CustomContextMenu)
        
        # Activer menu contextuel sur liste prestations
        self.cabinet_dashboard.service_list.setContextMenuPolicy(Qt.CustomContextMenu)

    def connect_signals(self):
        print("🚀 DEBUG - connect_signals: Début connexion des signaux...")
        # Onglet Client
        print("🚀 DEBUG - connect_signals: Connexion client signals...")
        self.client_dashboard.client_list.currentItemChanged.connect(self.on_client_selected)
        self.client_dashboard.client_list.customContextMenuRequested.connect(self.show_client_context_menu)
        self.client_dashboard.history_list.itemDoubleClicked.connect(self.handle_history_item_clicked)
        self.client_dashboard.invoice_list.itemDoubleClicked.connect(self.handle_invoice_item_clicked)
        # Menu contextuel des factures supprimé - utiliser uniquement les boutons colorés

        self.client_dashboard.add_client_button.clicked.connect(self.handle_add_client)
        self.client_dashboard.add_history_button.clicked.connect(self.show_add_history_menu)
        self.client_dashboard.import_document_button.clicked.connect(self.import_document_to_history)
        self.client_dashboard.add_objective_button.clicked.connect(self.handle_add_objective)
        self.client_dashboard.assign_service_button.clicked.connect(self.handle_assign_service_button)
        self.client_dashboard.export_button.clicked.connect(self.handle_export_client_folder)
        # Note: appointment_button est maintenant géré directement par ClientDashboard.handle_create_appointment
        self.client_dashboard.radio_actifs.toggled.connect(self.refresh_client_list)
        self.client_dashboard.radio_archives.toggled.connect(self.refresh_client_list)
        
        # Connecter le signal de changement de statut de facture
        self.client_dashboard.invoice_status_changed.connect(self.refresh_financial_data)
        # Nouveau: lorsque l'onglet client crée un RDV, rafraîchir l'agenda (grilles + tuiles)
        try:
            self.client_dashboard.appointment_created.connect(self.on_client_appointment_created)
        except Exception:
            pass

        # Onglet Cabinet
        self.cabinet_dashboard.manage_templates_button.clicked.connect(self.handle_manage_templates)
        self.cabinet_dashboard.edit_therapist_info_button.clicked.connect(self.handle_edit_therapist_info)
        self.cabinet_dashboard.configure_smtp_button.clicked.connect(self.handle_configure_smtp)
        self.cabinet_dashboard.add_service_button.clicked.connect(self.handle_add_service)
        self.cabinet_dashboard.service_list.customContextMenuRequested.connect(self.show_service_context_menu)
        # Les signaux du calendrier sont maintenant gérés par time_grid_agenda
        # Pas besoin de connecter des signaux pour la nouvelle vue agenda
        pass

    def show_client_context_menu(self, pos):
        item = self.client_dashboard.client_list.itemAt(pos)
        if not item:
            return
        client_id = item.data(Qt.UserRole)

        menu = QMenu()
        modify_action = menu.addAction("Modifier")
        archive_action = menu.addAction("Archiver" if not self.db_manager.get_client_by_id(client_id)['is_archived'] else "Désarchiver")
        delete_action = menu.addAction("Effacer")

        action = menu.exec_(self.client_dashboard.client_list.mapToGlobal(pos))

        if action == modify_action:
            self.modify_client(client_id)
        elif action == archive_action:
            self.toggle_archive_client(client_id)
        elif action == delete_action:
            self.delete_client(client_id)

    def modify_client(self, client_id):
        client_data = self.db_manager.get_client_by_id(client_id)
        if not client_data:
            return
        dialog = NewClientDialog(client_data, parent=self)
        if dialog.exec_() == QDialog.Accepted:
            data = dialog.get_data()
            success = self.db_manager.update_client(client_id, **data)
            if success:
                self.refresh_client_list()

                if self.current_client_id == client_id:
                    self.refresh_client_specific_data()
            else:
                QMessageBox.warning(self, "Erreur", "La modification du client a échoué.")

    def toggle_archive_client(self, client_id):
        client_data = self.db_manager.get_client_by_id(client_id)
        if not client_data:
            return
        is_archived = client_data['is_archived']
        if is_archived:
            # Désarchiver
            success = self.db_manager.set_client_archive_status(client_id, False)
            msg = "Client désarchivé avec succès."
        else:
            # Archiver
            success = self.db_manager.set_client_archive_status(client_id, True)
            msg = "Client archivé avec succès."

        if success:
            QMessageBox.information(self, "Succès", msg)
            self.refresh_client_list()
            if self.current_client_id == client_id and is_archived:
                # Si on désarchive, on garde affiché
                self.refresh_client_specific_data()
            elif self.current_client_id == client_id:
                # Si on archive, on désélectionne
                self.current_client_id = None
                self.client_dashboard.clear_client_info()
        else:
            QMessageBox.warning(self, "Erreur", "Impossible de modifier le statut archive du client.")

    # Méthode show_invoice_context_menu supprimée - utilisation uniquement des boutons colorés

    def show_appointment_context_menu(self, pos):
        """Menu contextuel pour les rendez-vous dans l'agenda (méthode conservée pour compatibilité)"""
        # Cette méthode n'est plus utilisée avec la nouvelle vue agenda
        # mais conservée pour éviter les erreurs
        return

    def edit_appointment(self, appointment_id):
        """Modifie un rendez-vous existant"""
        try:
            # Récupérer les données du rendez-vous
            cursor = self.db_manager.conn.cursor()
            cursor.execute("""
                SELECT a.*, c.name as client_name 
                FROM appointments a
                JOIN clients c ON a.client_id = c.id
                WHERE a.id = ?
            """, (appointment_id,))
            appointment_data = cursor.fetchone()
            
            if not appointment_data:
                QMessageBox.warning(self, "Erreur", "Rendez-vous introuvable.")
                return
            
            # Récupérer les prestations disponibles
            services = self.db_manager.get_all_services()
            
            # Ouvrir la boîte de dialogue de modification
            dialog = AppointmentDialog(appointment_data['client_name'], services, self)
            
            # Pré-remplir les champs
            dialog.title_input.setText(appointment_data['title'])
            dialog.notes_input.setPlainText(appointment_data['notes'] or '')
            
            # Définir la date/heure
            from PyQt5.QtCore import QDateTime
            start_time = datetime.fromisoformat(appointment_data['start_time'])
            end_time = datetime.fromisoformat(appointment_data['end_time'])
            duration_minutes = int((end_time - start_time).total_seconds() / 60)
            
            dialog.date_input.setDateTime(QDateTime(start_time))
            dialog.duration_input.setValue(duration_minutes)
            
            if dialog.exec_() == QDialog.Accepted:
                appointment_data = dialog.get_data()
                
                # Mettre à jour le rendez-vous
                cursor.execute("""
                    UPDATE appointments 
                    SET title = ?, start_time = ?, end_time = ?, notes = ?
                    WHERE id = ?
                """, (
                    appointment_data['title'],
                    appointment_data['start_time'],
                    appointment_data['end_time'],
                    appointment_data['notes'],
                    appointment_id
                ))
                
                self.db_manager.conn.commit()
                QMessageBox.information(self, "Succès", "Le rendez-vous a été modifié.")
                
                # Actualiser les vues
                self.refresh_appointments_for_date()
                if self.current_client_id:
                    future_appointments = self.db_manager.get_future_appointments_for_client(self.current_client_id)
                    self.client_dashboard.update_next_appointment(future_appointments)
                    
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de modifier le rendez-vous: {str(e)}")

    def delete_appointment(self, appointment_id):
        """Supprime un rendez-vous"""
        try:
            # Récupérer les informations du rendez-vous pour confirmation
            cursor = self.db_manager.conn.cursor()
            cursor.execute("""
                SELECT a.*, c.name as client_name 
                FROM appointments a
                JOIN clients c ON a.client_id = c.id
                WHERE a.id = ?
            """, (appointment_id,))
            appointment_data = cursor.fetchone()
            
            if not appointment_data:
                QMessageBox.warning(self, "Erreur", "Rendez-vous introuvable.")
                return
            
            # Confirmation de suppression
            start_time = datetime.fromisoformat(appointment_data['start_time'])
            reply = QMessageBox.question(
                self, 
                "Confirmer la suppression", 
                f"Êtes-vous sûr de vouloir supprimer le rendez-vous de {appointment_data['client_name']} du {start_time.strftime('%d/%m/%Y à %H:%M')} ?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                cursor.execute("DELETE FROM appointments WHERE id = ?", (appointment_id,))
                self.db_manager.conn.commit()
                
                QMessageBox.information(self, "Succès", "Le rendez-vous a été supprimé.")
                
                # Actualiser les vues
                self.refresh_appointments_for_date()
                if self.current_client_id:
                    future_appointments = self.db_manager.get_future_appointments_for_client(self.current_client_id)
                    self.client_dashboard.update_next_appointment(future_appointments)
                    
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de supprimer le rendez-vous: {str(e)}")

    def view_appointment_details(self, appointment_id):
        """Affiche les détails d'un rendez-vous"""
        try:
            cursor = self.db_manager.conn.cursor()
            cursor.execute("""
                SELECT a.*, c.name as client_name, c.email as client_email, c.phone as client_phone
                FROM appointments a
                JOIN clients c ON a.client_id = c.id
                WHERE a.id = ?
            """, (appointment_id,))
            appointment_data = cursor.fetchone()
            
            if not appointment_data:
                QMessageBox.warning(self, "Erreur", "Rendez-vous introuvable.")
                return
            
            # Créer un message détaillé
            start_time = datetime.fromisoformat(appointment_data['start_time'])
            end_time = datetime.fromisoformat(appointment_data['end_time'])
            duration = int((end_time - start_time).total_seconds() / 60)
            
            details = f"""
            <h3>Détails du rendez-vous</h3>
            <p><b>Client:</b> {appointment_data['client_name']}</p>
            <p><b>Email:</b> {appointment_data['client_email'] or 'Non renseigné'}</p>
            <p><b>Téléphone:</b> {appointment_data['client_phone'] or 'Non renseigné'}</p>
            <p><b>Date:</b> {start_time.strftime('%A %d %B %Y')}</p>
            <p><b>Heure:</b> {start_time.strftime('%H:%M')} - {end_time.strftime('%H:%M')}</p>
            <p><b>Durée:</b> {duration} minutes</p>
            <p><b>Titre:</b> {appointment_data['title']}</p>
            """
            
            if appointment_data['notes']:
                details += f"<p><b>Notes:</b> {appointment_data['notes']}</p>"
            
            QMessageBox.information(self, "Détails du rendez-vous", details)
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible d'afficher les détails: {str(e)}")

    def show_service_context_menu(self, pos):
        item = self.cabinet_dashboard.service_list.itemAt(pos)
        if not item:
            return
        service_id = item.data(Qt.UserRole)

        menu = QMenu()
        modify_action = menu.addAction("Modifier")
        delete_action = menu.addAction("Supprimer")
        assign_action = menu.addAction("Attribuer à un client")

        action = menu.exec_(self.cabinet_dashboard.service_list.mapToGlobal(pos))

        if action == modify_action:
            self.modify_service(service_id)
        elif action == delete_action:
            self.delete_service(service_id)
        elif action == assign_action:
            self.assign_service_to_client(service_id)

    def modify_service(self, service_id):
        services = self.db_manager.get_all_services()
        service_data = next((s for s in services if s['id'] == service_id), None)
        if not service_data:
            return
        
        dialog = ServiceDialog(service_data, parent=self)
        if dialog.exec_() == QDialog.Accepted:
            data = dialog.get_data()
            if self.db_manager.update_service(service_id, **data):
                QMessageBox.information(self, "Succès", "La prestation a été modifiée.")
                self.refresh_cabinet_dashboard()
            else:
                QMessageBox.warning(self, "Erreur", "La modification de la prestation a échoué.")

    def delete_service(self, service_id):
        reply = QMessageBox.question(
            self,
            "Supprimer Prestation",
            "Voulez-vous vraiment supprimer cette prestation ?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            if self.db_manager.delete_service(service_id):
                QMessageBox.information(self, "Succès", "Prestation supprimée.")
                self.refresh_cabinet_dashboard()
            else:
                QMessageBox.warning(self, "Erreur", "La suppression de la prestation a échoué.")

    def assign_service_to_client(self, service_id):
        if not self.current_client_id:
            QMessageBox.information(self, "Aucun client", "Veuillez sélectionner un client d'abord.")
            return
        
        # Récupérer les informations de la prestation
        services = self.db_manager.get_all_services()
        service_data = next((s for s in services if s['id'] == service_id), None)
        if not service_data:
            return
        
        # Demander la date pour cette prestation
        from PyQt5.QtWidgets import QInputDialog
        from PyQt5.QtCore import QDateTime
        current_date = QDateTime.currentDateTime()
        date_text, ok = QInputDialog.getText(
            self, 
            "Date de la prestation", 
            "Entrez la date et l'heure (format: DD/MM/YYYY HH:MM):",
            text=current_date.toString("dd/MM/yyyy HH:mm")
        )
        
        if not ok or not date_text:
            return
            
        try:
            # Parser la date saisie
            from datetime import datetime
            parsed_date = datetime.strptime(date_text, "%d/%m/%Y %H:%M")
            qdate = QDateTime.fromString(date_text, "dd/MM/yyyy HH:mm")
        except ValueError:
            QMessageBox.warning(self, "Format invalide", "Veuillez utiliser le format DD/MM/YYYY HH:MM")
            return
        
        # Créer une facture pour cette prestation
        invoice_number = f"FAC-{qdate.toString('yyyyMMdd-HHmmss')}"
        
        if self.db_manager.add_invoice(
            self.current_client_id, 
            invoice_number, 
            service_data['default_price'], 
            qdate.toString(Qt.ISODate),
            f"Prestation: {service_data['description']}"
        ):
            QMessageBox.information(self, "Succès", f"La prestation '{service_data['description']}' a été attribuée au client.")
            self.refresh_client_specific_data()
            # Rafraîchir les données financières après création de facture
            try:
                self.refresh_financial_data()
            except Exception:
                pass
            # Export automatique PDF facture
            try:
                self.export_invoice_to_pdf(self.current_client_id, invoice_number, service_data)
            except Exception:
                pass
        else:
            QMessageBox.warning(self, "Erreur", "Impossible d'attribuer la prestation au client.")

    def handle_assign_service_button(self):
        if not self.current_client_id:
            QMessageBox.information(self, "Aucun client", "Veuillez sélectionner un client d'abord.")
            return
        services = self.db_manager.get_all_services()
        if not services:
            QMessageBox.information(self, "Aucune prestation", "Aucune prestation n'est définie. Ajoutez-en d'abord dans l'onglet Cabinet.")
            return
        dialog = SelectServiceDialog(services, self)
        if dialog.exec_() == QDialog.Accepted:
            svc = dialog.get_selected_service()
            if not svc:
                return
            selected_date = dialog.get_selected_date()
            from datetime import datetime
            invoice_number = f"FAC-{selected_date.toString('yyyyMMdd-HHmmss')}"
            if self.db_manager.add_invoice(
                self.current_client_id,
                invoice_number,
                svc['default_price'],
                selected_date.toString(Qt.ISODate),
                f"Prestation: {svc['description']}"
            ):
                QMessageBox.information(self, "Succès", f"La prestation '{svc['description']}' a été attribuée au client.")
                self.refresh_client_specific_data()
                # Rafraîchir les données financières après création de facture
                try:
                    self.refresh_financial_data()
                except Exception:
                    pass
                # Export automatique PDF facture
                try:
                    self.export_invoice_to_pdf(self.current_client_id, invoice_number, svc)
                except Exception:
                    pass
            else:
                QMessageBox.warning(self, "Erreur", "Impossible d'attribuer la prestation au client.")

    def delete_client(self, client_id):
        reply = QMessageBox.question(
            self,
            "Effacer Client",
            "Voulez-vous vraiment effacer ce client et toutes ses données ? Cette action est irréversible.",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            client_data = self.db_manager.get_client_by_id(client_id)
            if not client_data:
                return
            success_db = self.db_manager.delete_client(client_id)
            success_fs = self.dir_manager.delete_client_directory(client_data['name'])
            if success_db and success_fs:
                QMessageBox.information(self, "Succès", "Client et toutes ses données (factures, rendez-vous, revenus) supprimés.")
                if self.current_client_id == client_id:
                    self.current_client_id = None
                    self.client_dashboard.clear_client_info()
                self.refresh_client_list()
                
                # Rafraîchir les données financières après suppression
                if hasattr(self, 'financial_dashboard') and self.financial_dashboard:
                    self.financial_dashboard.refresh_accounting_data()
                
                # Rafraîchir l'agenda pour supprimer les RDV du client supprimé
                if hasattr(self, 'cabinet_dashboard') and self.cabinet_dashboard:
                    if hasattr(self.cabinet_dashboard, 'time_grid_agenda') and self.cabinet_dashboard.time_grid_agenda is not None:
                        self.cabinet_dashboard.time_grid_agenda.refresh_current_view()
                        self.cabinet_dashboard.time_grid_agenda.load_upcoming_events()
                
                print(f"INFO - Toutes les données du client {client_data['name']} ont été supprimées et les tableaux mis à jour")
            else:
                QMessageBox.warning(self, "Erreur", "La suppression du client a échoué sur certains éléments.")

    def on_client_selected(self, current_item, previous_item):
        if current_item:
            self.current_client_id = current_item.data(Qt.UserRole)
            self.refresh_client_specific_data()
        else:
            self.current_client_id = None
            self.client_dashboard.clear_client_info()

    def refresh_all_data(self):
        self.refresh_client_list()
        self.refresh_cabinet_dashboard()

        if self.current_client_id:
            self.refresh_client_specific_data()
        else:
            self.client_dashboard.clear_client_info()

    def refresh_client_list(self):
        is_archived = self.client_dashboard.radio_archives.isChecked()
        clients = self.db_manager.get_all_clients(archived=is_archived)
        self.client_dashboard.update_client_list(clients)

    def refresh_client_specific_data(self):
        log_ui_operation("MainWindow", "refresh_client_specific_data")
        
        if not self.current_client_id:
            log_ui_operation("MainWindow", "no_client_selected")
            return
            
        log_ui_operation("MainWindow", "client_id", client_id=self.current_client_id)
        
        log_ui_operation("MainWindow", "fetching_client_data")
        client_data = self.db_manager.get_client_by_id(self.current_client_id)
        if client_data:
            log_ui_operation("MainWindow", "updating_client_info")
            self.client_dashboard.update_client_info(client_data)
            
            # Charger les factures immédiatement pour éviter le délai d'affichage
            log_ui_operation("MainWindow", "fetching_invoices_immediate")
            invoices = self.db_manager.get_invoices_for_client(self.current_client_id)
            log_ui_operation("MainWindow", "updating_invoices_immediate", count=len(invoices))
            self.client_dashboard.update_invoices(invoices)
            
            # Charger AUSSI l'historique et les objectifs immédiatement
            log_ui_operation("MainWindow", "fetching_history_immediate")
            sessions = self.db_manager.get_sessions_for_client(self.current_client_id)
            tests = self.db_manager.get_tests_for_client(self.current_client_id)
            log_ui_operation("MainWindow", "updating_history_immediate", sessions_count=len(sessions), tests_count=len(tests))
            self.client_dashboard.update_history(sessions, tests)
            
            log_ui_operation("MainWindow", "fetching_objectives_immediate")
            objectives = self.db_manager.get_client_objectives(self.current_client_id)
            log_ui_operation("MainWindow", "updating_objectives_immediate", count=len(objectives))
            self.client_dashboard.update_objectives(objectives)
            
            # Mettre à jour les rendez-vous immédiatement aussi
            log_ui_operation("MainWindow", "updating_appointments_immediate")
            self.client_dashboard.update_appointments_tiles(self.current_client_id)
            
            # Les données principales sont déjà chargées immédiatement
            # Plus besoin de chargement asynchrone pour l'instant
            log_ui_operation("MainWindow", "immediate_loading_completed")
            
            log_ui_operation("MainWindow", "refresh_client_completed")
        else:
            log_ui_operation("MainWindow", "client_not_found")

    def refresh_client_data_async(self, client_id):
        """Charge les données lourdes du client en arrière-plan pour éviter les freezes."""
        import threading
        
        def load_client_data_thread():
            try:
                from modules.debug_logger import log_ui_operation
                
                log_ui_operation("MainWindow", "fetching_sessions_async")
                sessions = self.db_manager.get_sessions_for_client(client_id)
                log_ui_operation("MainWindow", "sessions_found_async", count=len(sessions))
                
                log_ui_operation("MainWindow", "fetching_tests_async")
                tests = self.db_manager.get_tests_for_client(client_id)
                log_ui_operation("MainWindow", "tests_found_async", count=len(tests))
                
                log_ui_operation("MainWindow", "fetching_objectives_async")
                objectives = self.db_manager.get_client_objectives(client_id)
                log_ui_operation("MainWindow", "objectives_found_async", count=len(objectives))
                
                # Les factures sont maintenant chargées immédiatement, pas besoin de les recharger ici
                
                # Mettre à jour l'interface de manière thread-safe
                from PyQt5.QtCore import QTimer
                log_ui_operation("MainWindow", "scheduling_ui_update", sessions_count=len(sessions), objectives_count=len(objectives))
                
                # Créer une closure pour capturer les variables
                def update_ui():
                    try:
                        log_ui_operation("MainWindow", "timer_callback_called")
                        self.update_client_data_ui(sessions, tests, None, objectives)
                    except Exception as e:
                        log_ui_operation("MainWindow", "timer_callback_error", error=str(e))
                
                QTimer.singleShot(10, update_ui)  # Petit délai pour s'assurer que l'UI est prête
                
                log_ui_operation("MainWindow", "refresh_client_data_async_completed")
                
            except Exception as e:
                from modules.debug_logger import log_error_with_context
                log_error_with_context(e, {'module': 'ui_main_window', 'function': 'refresh_client_data_async', 'client_id': client_id})
        
        # Démarrer le chargement dans un thread séparé
        thread = threading.Thread(target=load_client_data_thread, daemon=True)
        thread.start()

    def update_client_data_ui(self, sessions, tests, invoices, objectives=None):
        """Met à jour l'interface avec les données chargées en arrière-plan."""
        try:
            from modules.debug_logger import log_ui_operation
            
            log_ui_operation("MainWindow", "update_client_data_ui_called", sessions_count=len(sessions), objectives_provided=objectives is not None)
            
            log_ui_operation("MainWindow", "updating_history_async")
            self.client_dashboard.update_history(sessions, tests)
            
            # Mettre à jour les objectifs thérapeutiques si fournis
            if objectives is not None:
                log_ui_operation("MainWindow", "updating_objectives_async", count=len(objectives))
                self.client_dashboard.update_objectives(objectives)
            else:
                log_ui_operation("MainWindow", "no_objectives_to_update")
            
            # Les factures sont maintenant chargées immédiatement, pas besoin de les mettre à jour ici
            if invoices is not None:
                log_ui_operation("MainWindow", "updating_invoices_async")
                self.client_dashboard.update_invoices(invoices)
            
            # Les rendez-vous sont déjà gérés par update_appointments_tiles dans refresh_client_specific_data
            # Pas besoin de les recharger ici pour éviter les freezes
            
            log_ui_operation("MainWindow", "update_client_data_ui_completed")
            
        except Exception as e:
            from modules.debug_logger import log_error_with_context
            log_error_with_context(e, {'module': 'ui_main_window', 'function': 'update_client_data_ui'})

    
    def refresh_financial_data(self):
        """Rafraîchit les données financières après un changement de statut de facture"""
        if hasattr(self, 'financial_dashboard'):
            self.financial_dashboard.refresh_accounting_data()

    def on_client_appointment_created(self, appt: dict):
        """Un rendez-vous a été créé depuis l'onglet Client: rafraîchir l'agenda Cabinet et les tuiles."""
        try:
            if hasattr(self.cabinet_dashboard, 'time_grid_agenda'):
                agenda = self.cabinet_dashboard.time_grid_agenda
                agenda.refresh_current_view()
        except Exception:
            pass
            
    def on_personal_event_created(self, event_data):
        """Gère la création d'un événement personnel depuis l'agenda"""
        # Pas d'action spéciale nécessaire, l'agenda se rafraîchit automatiquement
        pass

    def refresh_cabinet_dashboard(self):
        therapist_info = self.db_manager.get_therapist_info()
        self.cabinet_dashboard.update_therapist_info(therapist_info)
        
        # Mettre à jour le statut email
        email_status = self.email_manager.get_email_status()
        self.cabinet_dashboard.update_email_status(email_status)
        
        services = self.db_manager.get_all_services()
        self.cabinet_dashboard.update_services(services)
        
        # Calculer et afficher le CA du mois en cours (factures payées uniquement)
        monthly_revenue = self.db_manager.get_monthly_revenue()
        self.cabinet_dashboard.update_ca(monthly_revenue)
        
        self.refresh_appointments_for_date()

    def refresh_appointments_for_date(self, selected_date=None):
        """Rafraîchit les rendez-vous pour une date donnée"""
        log_ui_operation("MainWindow", "refresh_appointments_for_date")
        
        # Mettre à jour l'agenda avec les nouveaux rendez-vous
        if hasattr(self.cabinet_dashboard, 'time_grid_agenda') and self.cabinet_dashboard.time_grid_agenda is not None:
            log_ui_operation("MainWindow", "refresh_agenda")
            self.cabinet_dashboard.time_grid_agenda.refresh_current_view()
            log_ui_operation("MainWindow", "agenda_refreshed")
        else:
            log_ui_operation("MainWindow", "no_agenda_found")
        
        log_ui_operation("MainWindow", "refresh_appointments_completed")

    def handle_add_client(self):
        dialog = NewClientDialog(parent=self)
        if dialog.exec_() == QDialog.Accepted:
            data = dialog.get_data()
            if not data['name']:
                QMessageBox.warning(self, "Nom requis", "Le nom du client est obligatoire.")
                return
            client_id = self.db_manager.add_client(**data)
            if client_id is None:
                QMessageBox.warning(self, "Erreur", "Un client avec ce nom existe déjà.")
            else:
                self.dir_manager.create_client_directory(data['name'])
                QMessageBox.information(self, "Succès", f"Le client '{data['name']}' a été ajouté.")
                self.refresh_client_list()
                # Export automatique après ajout de client
                self.current_client_id = client_id
                self.auto_export_client_data()

    def show_add_history_menu(self):
        if not self.current_client_id:
            QMessageBox.information(self, "Aucun client", "Veuillez sélectionner un client d'abord.")
            return
        menu = QMenu(self)
        add_note_action = menu.addAction("Ajouter une note de séance")
        run_test_action = menu.addAction("Faire passer un test")
        button = self.client_dashboard.add_history_button
        point = button.mapToGlobal(button.rect().bottomLeft())
        action = menu.exec_(point)

        if action == add_note_action:
            self.handle_add_session_note()
        elif action == run_test_action:
            self.handle_run_test()

    def handle_add_session_note(self):
        templates = self.db_manager.get_note_templates()
        select_dialog = SelectTemplateDialog(templates, self)
        if select_dialog.exec_() == QDialog.Accepted:
            template_id, template_structure = select_dialog.get_selected_template()
            if template_id is None:
                return
            note_dialog = NoteEditorDialog(template_structure, self, db_manager=self.db_manager)
            if note_dialog.exec_() == QDialog.Accepted:
                note_data = note_dialog.get_note_data()
                note_data_json = json.dumps(note_data)
                if self.db_manager.add_session_note(self.current_client_id, template_id, note_data_json):
                    self.refresh_client_specific_data()
                    # Export automatique Word
                    try:
                        self.export_note_to_word(self.current_client_id, note_data)
                    except Exception:
                        pass
                    # Export automatique général
                    self.auto_export_client_data()
                else:
                    QMessageBox.critical(self, "Erreur", "La note n'a pas pu être sauvegardée.")

    def handle_manage_templates(self):
        templates = self.db_manager.get_note_templates()
        dialog = TemplateEditorDialog(templates, self.db_manager, self)
        dialog.exec_()
        self.refresh_all_data()

    def handle_add_objective(self):
        if not self.current_client_id:
            return
        text, ok = QInputDialog.getText(self, "Nouvel Objectif", "Entrez l'objectif pour ce client:")
        if ok and text:
            if self.db_manager.add_client_objective(self.current_client_id, text):
                self.refresh_client_specific_data()
                # Export automatique
                self.auto_export_client_data()
            else:
                QMessageBox.warning(self, "Erreur", "L'objectif n'a pas pu être ajouté.")

    def handle_appointment_button(self):
        """Gère le clic sur le bouton de prise de rendez-vous"""
        log_ui_operation("MainWindow", "handle_appointment_button")
        
        if not self.current_client_id:
            log_ui_operation("MainWindow", "no_client_selected_error")
            QMessageBox.warning(self, "Aucun client sélectionné", "Veuillez sélectionner un client avant de prendre un rendez-vous.")
            return

        log_ui_operation("MainWindow", "client_id", client_id=self.current_client_id)

        # Récupérer les informations du client
        log_ui_operation("MainWindow", "fetching_client_data")
        client_data = self.db_manager.get_client_by_id(self.current_client_id)
        if not client_data:
            log_ui_operation("MainWindow", "client_data_error")
            QMessageBox.warning(self, "Erreur", "Impossible de charger les informations du client.")
            return

        log_ui_operation("MainWindow", "client_found", client_name=client_data['name'])

        # Récupérer les prestations disponibles
        log_ui_operation("MainWindow", "fetching_services")
        services = self.db_manager.get_all_services()
        log_ui_operation("MainWindow", "services_found", count=len(services))

        # Ouvrir la boîte de dialogue de rendez-vous
        log_ui_operation("MainWindow", "opening_appointment_dialog")
        dialog = AppointmentDialog(client_data['name'], services, self)
        
        log_ui_operation("MainWindow", "waiting_for_dialog")
        if dialog.exec_() == QDialog.Accepted:
            log_ui_operation("MainWindow", "dialog_accepted")
            appointment_data = dialog.get_data()
            log_ui_operation("MainWindow", "appointment_data", data=appointment_data)
            
            # Ajouter le rendez-vous à la base de données
            log_ui_operation("MainWindow", "saving_appointment")
            appointment_id = self.db_manager.add_appointment(
                self.current_client_id,
                appointment_data['title'],
                appointment_data['start_time'],
                appointment_data['end_time'],
                appointment_data['notes'],
                appointment_data.get('reminder_2_days', False)
            )
            
            log_ui_operation("MainWindow", "appointment_saved", appointment_id=appointment_id)
            
            if appointment_id:
                log_ui_operation("MainWindow", "appointment_created_success")
                
                # Créer automatiquement une facture "à venir" si une prestation est sélectionnée (non bloquant)
                # TEMPORAIREMENT DÉSACTIVÉ POUR DEBUG
                # if appointment_data['service']:
                #     log_ui_operation("MainWindow", "creating_invoice_async")
                #     self.create_appointment_invoice_async(appointment_id, appointment_data['service'], client_data)
                
                # Envoyer l'email de confirmation en arrière-plan (non bloquant)
                # TEMPORAIREMENT DÉSACTIVÉ POUR DEBUG
                # log_ui_operation("MainWindow", "sending_email_async")
                # self.send_appointment_email_async(appointment_id, appointment_data, client_data)
                
                # Actualiser les données du client et du calendrier
                log_ui_operation("MainWindow", "refreshing_data")
                self.refresh_client_specific_data()
                log_ui_operation("MainWindow", "refreshing_appointments")
                self.refresh_appointments_for_date()
                
                # Exporter automatiquement les nouveaux éléments
                log_ui_operation("MainWindow", "auto_export")
                self.auto_export_client_data()
                
                log_ui_operation("MainWindow", "appointment_process_completed")
            else:
                log_ui_operation("MainWindow", "appointment_save_error")
                QMessageBox.critical(self, "Erreur", "Impossible de sauvegarder le rendez-vous.")
        else:
            log_ui_operation("MainWindow", "dialog_cancelled")

    def create_appointment_invoice(self, appointment_id, service, client_data):
        """Crée automatiquement une facture 'à venir' pour un rendez-vous"""
        try:
            from datetime import datetime
            
            # Générer un numéro de facture unique
            invoice_number = f"RDV-{appointment_id:04d}-{datetime.now().strftime('%Y%m%d')}"
            
            # Créer la facture avec le statut "à venir"
            invoice_id = self.db_manager.add_invoice(
                client_id=self.current_client_id,
                invoice_number=invoice_number,
                amount=service['default_price'],
                date=datetime.now().isoformat(),
                notes=f"Prestation: {service['description']} - Rendez-vous programmé"
            )
            
            if invoice_id:
                logging.info(f"Facture 'à venir' créée pour le rendez-vous {appointment_id}: {invoice_number}")
                # Rafraîchir les données financières après création de facture
                try:
                    self.refresh_financial_data()
                except Exception:
                    pass
            else:
                logging.error(f"Impossible de créer la facture pour le rendez-vous {appointment_id}")
                
        except Exception as e:
            logging.error(f"Erreur lors de la création de la facture: {e}")

    def send_appointment_email_async(self, appointment_id, appointment_data, client_data):
        """🚫 FONCTION DÉSACTIVÉE - Envoi d'email automatique causait des freezes SMTP de 45+ secondes"""
        logging.info(f"📧 Envoi email automatique désactivé pour RDV {appointment_id} (évite les freezes)")
        
        # Code désactivé pour éviter les timeouts SMTP :
        # import threading
        # def send_email_thread():
        #     try:
        #         success, message = self.email_manager.send_appointment_confirmation(...)
        #         # ... code d'affichage résultat ...
        #     except Exception as e:
        #         logging.error(f"Erreur envoi email: {e}")
        # thread = threading.Thread(target=send_email_thread, daemon=True)
        # thread.start()
        
        # L'utilisateur peut envoyer manuellement l'email via le menu si nécessaire
        return
        thread = threading.Thread(target=send_email_thread, daemon=True)
        thread.start()
        
        # Afficher immédiatement que le rendez-vous est créé
        QMessageBox.information(self, "Succès", "Rendez-vous créé avec succès ! L'email sera envoyé en arrière-plan.")

    def show_email_success(self, message):
        """Affiche un message de succès pour l'email (thread-safe)"""
        QMessageBox.information(self, "Email envoyé", message)

    def show_email_error(self, message):
        """Affiche un message d'erreur pour l'email (thread-safe)"""
        QMessageBox.warning(self, "Problème email", message)

    def create_appointment_invoice_async(self, appointment_id, service, client_data):
        """Crée automatiquement une facture 'à venir' pour un rendez-vous en arrière-plan"""
        import threading
        
        def create_invoice_thread():
            try:
                log_ui_operation("MainWindow", "create_appointment_invoice_async", appointment_id=appointment_id)
                
                from datetime import datetime
                
                # Générer un numéro de facture unique
                invoice_number = f"RDV-{appointment_id:04d}-{datetime.now().strftime('%Y%m%d')}"
                
                # Créer la facture avec le statut "à venir"
                invoice_id = self.db_manager.add_invoice(
                    client_id=self.current_client_id,
                    invoice_number=invoice_number,
                    amount=service['default_price'],
                    date=datetime.now().isoformat(),
                    notes=f"Prestation: {service['description']} - Rendez-vous programmé"
                )
                
                if invoice_id:
                    logging.info(f"Facture 'à venir' créée pour le rendez-vous {appointment_id}: {invoice_number}")
                    # Rafraîchir les données financières après création de facture (thread-safe)
                    from PyQt5.QtCore import QMetaObject, Qt
                    QMetaObject.invokeMethod(self, "refresh_financial_data", Qt.QueuedConnection)
                else:
                    logging.error(f"Impossible de créer la facture pour le rendez-vous {appointment_id}")
                    
            except Exception as e:
                log_error_with_context(e, {'module': 'ui_main_window', 'function': 'create_appointment_invoice_async', 'appointment_id': appointment_id})
                logging.error(f"Erreur lors de la création de la facture: {e}")
        
        # Démarrer la création de facture dans un thread séparé
        thread = threading.Thread(target=create_invoice_thread, daemon=True)
        thread.start()

    def auto_export_client_data(self):
        """Exporte automatiquement les données du client après une action"""
        if not self.current_client_id:
            return
            
        try:
            # Utiliser la méthode d'export existante
            self.handle_export_client_folder()
        except Exception as e:
            logging.error(f"Erreur lors de l'export automatique: {e}")

    def handle_edit_therapist_info(self):
        info = self.db_manager.get_therapist_info()
        dialog = TherapistInfoDialog(info, self)
        if dialog.exec_() == QDialog.Accepted:
            data = dialog.get_data()
            if self.db_manager.save_therapist_info(**data):
                QMessageBox.information(self, "Succès", "Informations mises à jour.")
                self.refresh_cabinet_dashboard()
                # Rafraîchir les données financières après modification de statut
                try:
                    self.refresh_financial_data()
                except Exception:
                    pass
            else:
                QMessageBox.critical(self, "Erreur", "La sauvegarde a échoué.")

    def handle_configure_smtp(self):
        """Ouvre la boîte de dialogue de configuration email"""
        current_config = self.email_manager.get_email_config()
        dialog = EmailConfigDialog(current_config, self)
        if dialog.exec_() == QDialog.Accepted:
            email_config = dialog.get_config()
            
            # --- MODIFICATION POUR AFFICHER L'ERREUR ---
            success, error_message = self.email_manager.save_email_config(email_config)
            
            if success:
                QMessageBox.information(self, "Succès", "Configuration email sauvegardée avec succès.")
                self.refresh_cabinet_dashboard()
            else:
                QMessageBox.critical(self, "Échec de la Sauvegarde", 
                                     f"Une erreur est survenue lors de la sauvegarde.\n\n"
                                     f"Détail de l'erreur:\n{error_message}")

    def check_and_send_reminders(self):
        """Vérification des rappels en arrière-plan pour éviter les freezes"""
        logging.info("Vérification des rappels de rendez-vous...")
        
        # Lancer la vérification dans un thread séparé pour éviter les freezes
        import threading
        
        def reminder_check_thread():
            try:
                # Utiliser la configuration email correcte
                email_config = self.email_manager.get_email_config()
                if not email_config or not email_config.get('email') or not email_config.get('smtp_server'):
                    logging.info("Configuration SMTP absente. Annulation des rappels.")
                    return

                # Vérifier les rappels du jour même
                appointments_today = self.db_manager.get_appointments_for_reminders()
                if appointments_today:
                    self._send_reminders(appointments_today, email_config, "aujourd'hui")

                # Vérifier les rappels 2 jours avant
                appointments_2_days = self.db_manager.get_appointments_for_reminders_2_days()
                if appointments_2_days:
                    self._send_reminders(appointments_2_days, email_config, "dans 2 jours")
                    
            except Exception as e:
                logging.error(f"Erreur lors de la vérification des rappels: {e}")
        
        # Démarrer le thread en mode daemon pour ne pas bloquer l'arrêt de l'application
        thread = threading.Thread(target=reminder_check_thread, daemon=True)
        thread.start()
        logging.info("Vérification des rappels démarrée en arrière-plan")

    def _send_reminders(self, appointments, email_config, timing):
        """Envoie les rappels pour une liste de rendez-vous"""
        for appt in appointments:
            client_email = appt.get('client_email')
            if not client_email:
                continue
            start_time = datetime.fromisoformat(appt['start_time'])
            subject = f"Rappel de votre rendez-vous - {appt['title']}"
            body = (f"Bonjour {appt['client_name']},\n\n"
                    f"Ceci est un rappel pour votre rendez-vous prévu {timing} le {start_time.strftime('%A %d %B %Y')} à {start_time.strftime('%Hh%M')}.\n\n"
                    f"Cordialement,\n{email_config.get('sender_name', '')}")
            success, message = self.email_manager.send_email(client_email, subject, body, email_config)
            if success:
                logging.info(f"Rappel envoyé pour le RDV {appt['id']} ({timing})")
                self.db_manager.mark_reminder_as_sent(appt['id'])
            else:
                logging.warning(f"Échec de l'envoi du rappel pour le RDV {appt['id']} ({timing}): {message}")

    def handle_run_test(self):
        if not self.current_client_id:
            QMessageBox.information(self, "Aucun client", "Veuillez sélectionner un client d'abord.")
            return
        
        available_tests = self.test_manager.get_available_tests()
        if not available_tests:
            QMessageBox.information(self, "Aucun test", "Aucun test n'est disponible.")
            return
        
        # Afficher le dialogue de sélection de test
        test_selection_dialog = TestSelectionDialog(available_tests, self)
        if test_selection_dialog.exec_() == QDialog.Accepted:
            test_id = test_selection_dialog.get_selected_test_id()
            if not test_id:
                return
            
            test_definition = self.test_manager.get_test_definition(test_id)
            if not test_definition:
                QMessageBox.warning(self, "Erreur", "Impossible de charger la définition du test.")
                return
            
            # Lancer le test
            test_dialog = TestRunnerDialog(test_definition, self)
            if test_dialog.exec_() == QDialog.Accepted:
                responses = test_dialog.get_responses()
                processed_results = self.test_manager.process_results(test_id, responses)
                
                # Sauvegarder les résultats
                test_data_json = json.dumps(processed_results)
                if self.db_manager.add_test_result(self.current_client_id, test_definition['test_name'], test_data_json):
                    # Afficher les résultats
                    client_data = self.db_manager.get_client_by_id(self.current_client_id)
                    results_dialog = ResultsDialog(client_data['name'], test_definition, processed_results, self)
                    results_dialog.exec_()
                    
                    # Rafraîchir l'historique
                    self.refresh_client_specific_data()
                    # Export automatique PDF (résumé simple)
                    try:
                        self.export_test_to_pdf(self.current_client_id, test_definition['test_name'], processed_results)
                    except Exception:
                        pass
                    # Export automatique général
                    self.auto_export_client_data()
                else:
                    QMessageBox.critical(self, "Erreur", "Impossible de sauvegarder les résultats du test.")

    def handle_add_service(self):
        dialog = ServiceDialog(parent=self)
        if dialog.exec_() == QDialog.Accepted:
            data = dialog.get_data()
            if not data['description']:
                QMessageBox.warning(self, "Description requise", "La description de la prestation est obligatoire.")
                return
            
            service_id = self.db_manager.add_service(**data)
            if service_id:
                QMessageBox.information(self, "Succès", f"La prestation '{data['description']}' a été ajoutée.")
                self.refresh_cabinet_dashboard()
            else:
                QMessageBox.critical(self, "Erreur", "Impossible d'ajouter la prestation.")

    def closeEvent(self, event):
        self.db_manager.close()
        event.accept()
        
    # ---- Exports utilitaires ----
    def _client_folder(self, client_name):
        return self.dir_manager.get_client_directory(client_name)

    def export_invoice_to_pdf(self, client_id, invoice_number, service):
        try:
            from modules.pdf_generator import generate_invoice_pdf
            client = self.db_manager.get_client_by_id(client_id)
            therapist = self.db_manager.get_therapist_info()
            folder = self._client_folder(client['name']) / 'Factures'
            folder.mkdir(parents=True, exist_ok=True)
            file_path = folder / f"{invoice_number}.pdf"
            invoice_details = {
                'invoice': {
                    'invoice_number': invoice_number,
                    'issue_date': datetime.now().isoformat(),
                    'due_date': datetime.now().isoformat(),
                    'total_ht': float(service['default_price']),
                    'total_ttc': float(service['default_price'])
                },
                'items': [
                    {
                        'description': service['description'],
                        'service_date': datetime.now().isoformat(),
                        'quantity': 1.0,
                        'unit_price': float(service['default_price']),
                        'vat_rate': 0.0
                    }
                ]
            }
            generate_invoice_pdf(file_path, therapist, client, invoice_details)
        except Exception as e:
            logging.warning(f"Export facture échoué: {e}")

    def export_test_to_pdf(self, client_id, test_name, processed_results):
        try:
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet
            client = self.db_manager.get_client_by_id(client_id)
            folder = self._client_folder(client['name']) / 'Tests'
            folder.mkdir(parents=True, exist_ok=True)
            file_path = folder / f"{test_name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d-%H%M%S')}.pdf"
            doc = SimpleDocTemplate(str(file_path))
            styles = getSampleStyleSheet()
            story = [Paragraph(f"Résultats du test: {test_name}", styles['Title']), Spacer(1, 12)]
            story.append(Paragraph(str(processed_results), styles['Normal']))
            doc.build(story)
        except Exception as e:
            logging.warning(f"Export test échoué: {e}")

    def export_note_to_word(self, client_id, note_data):
        try:
            client = self.db_manager.get_client_by_id(client_id)
            folder = self._client_folder(client['name']) / 'Notes'
            folder.mkdir(parents=True, exist_ok=True)
            file_path = folder / f"Note_{datetime.now().strftime('%Y%m%d-%H%M%S')}.docx"
            doc = Document()
            doc.add_heading(f"Note de séance - {client['name']}", 0)
            for k, v in note_data.items():
                doc.add_heading(k, level=2)
                doc.add_paragraph(str(v))
            doc.save(str(file_path))
        except Exception as e:
            logging.warning(f"Export note échoué: {e}")

    def on_client_appointment_created(self, appointment_data):
        """Gère la création d'un rendez-vous depuis le dashboard client"""
        try:
            # Récupérer les informations du client
            client_data = self.db_manager.get_client_by_id(appointment_data['client_id'])
            if not client_data:
                logging.error("Client non trouvé lors de la création du rendez-vous")
                return
            
            # 🚫 ENVOI EMAIL AUTOMATIQUE COMPLÈTEMENT DÉSACTIVÉ (cause des freezes SMTP de 45+ secondes)
            logging.info(f"📧 Email automatique désactivé pour RDV {appointment_data['id']} (évite les freezes)")
            
            # Code désactivé pour éviter les timeouts SMTP :
            # if self.email_manager.is_email_configured():
            #     try:
            #         success, message = self.email_manager.send_appointment_confirmation(...)
            #         if success:
            #             logging.info(f"Email envoyé...")
            #         else:
            #             logging.warning(f"Échec envoi email...")
            #     except Exception as e:
            #         logging.error(f"Erreur envoi email: {e}")
            
            # L'utilisateur peut envoyer manuellement l'email via le menu si nécessaire
                
            # Rafraîchir l'agenda
            self.refresh_appointments_for_date()
            
        except Exception as e:
            logging.error(f"Erreur lors du traitement du rendez-vous créé: {str(e)}")

    def handle_history_item_clicked(self, item):
        """Gère le double-clic sur un élément de l'historique pour ouvrir la note ou le test"""
        if not item:
            return
            
        data = item.data(Qt.UserRole)
        if not data or not isinstance(data, tuple) or len(data) != 2:
            return
            
        item_type, item_id = data
        
        if item_type == 'session':
            self.open_session_note(item_id)
        elif item_type == 'test':
            self.open_test_result(item_id)
    
    def open_session_note(self, session_id):
        """Ouvre une note de séance dans l'éditeur"""
        try:
            # Récupérer les données de la session
            session_data = self.db_manager.get_session_by_id(session_id)
            if not session_data:
                QMessageBox.warning(self, "Erreur", "Impossible de charger la note de séance.")
                return
                
            # Récupérer le template utilisé
            template_data = self.db_manager.get_note_template_by_id(session_data['template_id'])
            if not template_data:
                QMessageBox.warning(self, "Erreur", "Impossible de charger le template de la note.")
                return
                
            # Parser les données JSON de la note
            import json
            note_data = json.loads(session_data['note_data'])
            
            # Parser la structure du template
            template_structure = json.loads(template_data['structure'])
            
            # Ouvrir l'éditeur de note en mode lecture seule
            from modules.ui_note_editor_widget import NoteEditorDialog
            note_dialog = NoteEditorDialog(template_structure, self, read_only=True, db_manager=self.db_manager)
            note_dialog.set_note_data(note_data)
            note_dialog.exec_()
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible d'ouvrir la note de séance: {str(e)}")
    
    def open_test_result(self, test_id):
        """Ouvre un résultat de test"""
        try:
            # Récupérer les données du test
            test_data = self.db_manager.get_test_by_id(test_id)
            if not test_data:
                QMessageBox.warning(self, "Erreur", "Impossible de charger le résultat du test.")
                return
                
            # Parser les données JSON du test
            import json
            processed_results = json.loads(test_data['test_data'])
            
            # Récupérer les informations du client
            client_data = self.db_manager.get_client_by_id(test_data['client_id'])
            if not client_data:
                QMessageBox.warning(self, "Erreur", "Impossible de charger les informations du client.")
                return
                
            # Créer un objet test_definition basique pour l'affichage
            test_definition = {
                'test_name': test_data['test_name'],
                'description': f"Résultats du test {test_data['test_name']}"
            }
            
            # Ouvrir le dialogue de résultats
            from modules.ui_test_widgets import ResultsDialog
            results_dialog = ResultsDialog(client_data['name'], test_definition, processed_results, self)
            results_dialog.exec_()
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible d'ouvrir le résultat du test: {str(e)}")

    def handle_invoice_item_clicked(self, item):
        """Gère le double-clic sur une facture pour l'ouvrir"""
        if not item:
            return
            
        # Récupérer l'ID de la facture depuis la première colonne
        invoice_id = item.data(Qt.UserRole)
        if not invoice_id:
            return
            
        self.open_invoice(invoice_id)
    
    def open_invoice(self, invoice_id):
        """Ouvre une facture (affiche les détails ou ouvre le PDF)"""
        try:
            # Récupérer les détails de la facture
            invoice_data = self.db_manager.get_invoice_by_id(invoice_id)
            if not invoice_data:
                QMessageBox.warning(self, "Erreur", "Impossible de charger la facture.")
                return
                
            # Récupérer les informations du client
            client_data = self.db_manager.get_client_by_id(invoice_data['client_id'])
            if not client_data:
                QMessageBox.warning(self, "Erreur", "Impossible de charger les informations du client.")
                return
                
            # Afficher les détails de la facture dans un dialogue
            from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLabel, QDialogButtonBox, QTextEdit
            from PyQt5.QtCore import Qt
            
            dialog = QDialog(self)
            dialog.setWindowTitle(f"Facture {invoice_data['invoice_number']}")
            dialog.setModal(True)
            
            layout = QVBoxLayout(dialog)
            
            # Traduire le statut
            status_translation = {
                'pending': 'En attente',
                'paid': 'Payée',
                'cancelled': 'Annulée',
                'overdue': 'En retard'
            }
            translated_status = status_translation.get(invoice_data['status'], invoice_data['status'])
            
            # Informations de la facture
            info_text = f"""
            <h3>Facture {invoice_data['invoice_number']}</h3>
            <p><b>Client:</b> {client_data['name']}</p>
            <p><b>Date:</b> {datetime.fromisoformat(invoice_data['date']).strftime('%d/%m/%Y')}</p>
            <p><b>Montant:</b> {invoice_data['amount']:.2f} €</p>
            <p><b>Statut:</b> {translated_status}</p>
            """
            
            if invoice_data.get('notes'):
                info_text += f"<p><b>Notes:</b> {invoice_data['notes']}</p>"
                
            info_label = QLabel(info_text)
            info_label.setWordWrap(True)
            layout.addWidget(info_label)
            
            # Boutons
            button_box = QDialogButtonBox(QDialogButtonBox.Ok)
            button_box.accepted.connect(dialog.accept)
            layout.addWidget(button_box)
            
            dialog.exec_()
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible d'ouvrir la facture: {str(e)}")

    def update_invoice_status(self, invoice_id, new_status):
        """Met à jour le statut d'une facture"""
        try:
            if self.db_manager.update_invoice_status(invoice_id, new_status):
                # Traduire le statut pour l'affichage
                status_translation = {
                    'pending': 'En attente',
                    'paid': 'Payée',
                    'cancelled': 'Annulée',
                    'overdue': 'En retard'
                }
                translated_status = status_translation.get(new_status, new_status)
                
                QMessageBox.information(self, "Succès", f"Le statut de la facture a été mis à jour : {translated_status}")
                self.refresh_client_specific_data()
            else:
                QMessageBox.warning(self, "Erreur", "Impossible de mettre à jour le statut de la facture.")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la mise à jour : {str(e)}")

    def handle_export_client_folder(self):
        if not self.current_client_id:
            QMessageBox.information(self, "Aucun client", "Veuillez sélectionner un client d'abord.")
            return
        client = self.db_manager.get_client_by_id(self.current_client_id)
        base = self._client_folder(client['name'])
        base.mkdir(parents=True, exist_ok=True)
        QMessageBox.information(self, "Export", f"Dossier du client prêt dans: {str(base)}")

    def show_help(self):
        """Affiche l'aide contextuelle pour l'onglet actuel"""
        current_tab = self.tabs.currentWidget()
        if isinstance(current_tab, ClientDashboard):
            section = "clients"
        elif isinstance(current_tab, CabinetDashboard):
            section = "cabinet"
        else:
            section = "onboarding"
        self.help_manager.show_interactive_help(section, self)

    def check_first_launch(self):
        """Vérifie si c'est le premier lancement et affiche le wizard d'onboarding"""
        try:
            # Vérifier si c'est le premier lancement
            first_launch = self.db_manager.get_help_setting('first_launch', 'true')
            if first_launch.lower() == 'true':
                # Vérifier si l'onboarding est activé
                if self.help_manager.is_onboarding_enabled():
                    self.show_onboarding_wizard()
                # Marquer comme non-premier lancement
                self.db_manager.set_help_setting('first_launch', 'false')
        except Exception as e:
            logging.error(f"Erreur lors de la vérification du premier lancement: {e}")

    def show_onboarding_wizard(self):
        """Affiche le wizard d'onboarding pour les nouveaux utilisateurs"""
        wizard = QWizard(self)
        wizard.setWindowTitle("Bienvenue dans Gestionnaire Thérapeute V8.1.3b")
        wizard.setModal(True)

        # Page 1 : Infos thérapeute
        page1 = QWizardPage()
        page1.setTitle("Configurer vos informations")
        layout1 = QVBoxLayout()
        layout1.addWidget(QLabel("Entrez votre nom, SIRET, etc. dans l'onglet Paramètres."))
        name_input = QLineEdit()
        layout1.addWidget(QLabel("Nom du thérapeute:"))
        layout1.addWidget(name_input)
        page1.setLayout(layout1)
        wizard.addPage(page1)

        # Page 2 : Premier client
        page2 = QWizardPage()
        page2.setTitle("Ajouter un client")
        layout2 = QVBoxLayout()
        layout2.addWidget(QLabel("Ajoutez votre premier client dans l'onglet Clients."))
        client_input = QLineEdit()
        layout2.addWidget(QLabel("Nom du client:"))
        layout2.addWidget(client_input)
        page2.setLayout(layout2)
        wizard.addPage(page2)

        # Page 3 : Instructions générales
        page3 = QWizardPage()
        page3.setTitle("Premiers pas")
        layout3 = QVBoxLayout()
        layout3.addWidget(QLabel("Explorez les onglets Clients et Cabinet.\nUtilisez le bouton '?' pour obtenir de l'aide contextuelle."))
        page3.setLayout(layout3)
        wizard.addPage(page3)

        wizard.exec_()

    def show_configuration(self):
        """Affiche la fenêtre de configuration générale et de l'aide"""
        log_ui_operation("MainWindow", "show_configuration")
        dialog = ConfigurationWindow(self.db_manager, self.help_manager, self)
        if dialog.exec_() == QDialog.Accepted:
            # Rafraîchir l'interface si nécessaire
            self.refresh_help_interface()
            QMessageBox.information(self, "Configuration", "Les paramètres ont été sauvegardés. Certains changements prendront effet au prochain redémarrage.")
    
    def show_debug_window(self):
        """Affiche la fenêtre de debug"""
        log_ui_operation("MainWindow", "show_debug_window")
        try:
            show_debug_window(self)
        except Exception as e:
            log_error_with_context(e, {'module': 'ui_main_window', 'function': 'show_debug_window'})
            QMessageBox.critical(self, "Erreur", f"Impossible d'ouvrir la fenêtre de debug: {e}")

    def refresh_help_interface(self):
        """Rafraîchit l'interface selon les paramètres d'aide"""
        # Mettre à jour les tooltips selon les paramètres
        if not self.help_manager.is_tooltips_enabled():
            # Désactiver les tooltips
            self._disable_tooltips()
        else:
            # Réactiver les tooltips
            self._enable_tooltips()
        
        # Mettre à jour la visibilité des boutons d'aide
        self._update_help_buttons_visibility()

    def _disable_tooltips(self):
        """Désactive tous les tooltips"""
        # Désactiver les tooltips des dashboards
        if hasattr(self, 'client_dashboard'):
            self._disable_widget_tooltips(self.client_dashboard)
        if hasattr(self, 'cabinet_dashboard'):
            self._disable_widget_tooltips(self.cabinet_dashboard)

    def _enable_tooltips(self):
        """Réactive tous les tooltips"""
        # Réactiver les tooltips des dashboards
        if hasattr(self, 'client_dashboard'):
            self._enable_widget_tooltips(self.client_dashboard)
        if hasattr(self, 'cabinet_dashboard'):
            self._enable_widget_tooltips(self.cabinet_dashboard)

    def _disable_widget_tooltips(self, widget):
        """Désactive les tooltips d'un widget et de ses enfants"""
        if hasattr(widget, 'setToolTip'):
            widget.setToolTip("")
        
        for child in widget.findChildren(QWidget):
            if hasattr(child, 'setToolTip'):
                child.setToolTip("")

    def _enable_widget_tooltips(self, widget):
        """Réactive les tooltips d'un widget et de ses enfants"""
        # Cette méthode devrait restaurer les tooltips originaux
        # Pour simplifier, on ne fait rien ici car les tooltips sont définis dans les dashboards
        pass

    def _update_help_buttons_visibility(self):
        """Met à jour la visibilité des boutons d'aide"""
        # Mettre à jour la visibilité des boutons dans la barre d'outils
        toolbar = self.findChild(QToolBar)
        if toolbar:
            for action in toolbar.actions():
                if action.text() in ["? Aide", "FAQ", "⚙️ Config Aide"]:
                    if "Aide" in action.text() and not self.help_manager.is_context_help_enabled():
                        action.setVisible(False)
                    elif "FAQ" in action.text() and not self.help_manager.is_faq_enabled():
                        action.setVisible(False)
                    else:
                        action.setVisible(True)
    
    def import_document_to_history(self):
        """Ouvre le dialogue d'import de document pour l'historique"""
        try:
            # Vérifier qu'un client est sélectionné
            current_item = self.client_dashboard.client_list.currentItem()
            if not current_item:
                QMessageBox.warning(self, "Aucun client sélectionné", 
                    "Veuillez sélectionner un client avant d'importer un document.")
                return
            
            # Ouvrir le dialogue d'import
            import_dialog = ImportDocumentDialog(self)
            import_dialog.document_imported.connect(self.handle_document_imported)
            
            if import_dialog.exec_() == QDialog.Accepted:
                pass  # Le signal document_imported est émis automatiquement
                
        except Exception as e:
            QMessageBox.critical(self, "Erreur", 
                f"Une erreur s'est produite lors de l'import du document:\n{str(e)}")
    
    def handle_document_imported(self, document_data):
        """Traite l'import d'un document dans l'historique"""
        try:
            # Récupérer l'ID du client sélectionné
            current_item = self.client_dashboard.client_list.currentItem()
            if not current_item:
                return
            
            client_id = current_item.data(Qt.UserRole)
            
            # Créer une entrée d'historique pour le document importé
            # Utiliser un template spécial pour les documents importés
            document_template = [
                {"label": "Type de document", "type": "lineedit"},
                {"label": "Titre", "type": "lineedit"},
                {"label": "Contenu", "type": "textarea"},
                {"label": "Fichier source", "type": "lineedit"},
                {"label": "Date d'import", "type": "lineedit"}
            ]
            
            # Préparer les données de la note
            note_data = {
                "Type de document": document_data['document_type'],
                "Titre": document_data['title'],
                "Contenu": document_data['content'],
                "Fichier source": document_data['filename'],
                "Date d'import": document_data['import_date']
            }
            
            # Convertir en JSON
            import json
            note_data_json = json.dumps(note_data)
            
            # Créer un template spécial pour les documents importés s'il n'existe pas
            template_name = "Document importé"
            template_id = self.db_manager.get_template_id_by_name(template_name)
            
            if not template_id:
                # Créer le template pour les documents importés
                template_structure_json = json.dumps(document_template)
                template_id = self.db_manager.add_note_template(template_name, template_structure_json)
            
            if template_id:
                # Ajouter la session avec la date spécifiée
                session_id = self.db_manager.add_session_note_with_date(
                    client_id, 
                    template_id, 
                    note_data_json,
                    document_data['session_date']
                )
                
                if session_id:
                    # Actualiser l'historique
                    self.client_dashboard.refresh_history()
                    
                    QMessageBox.information(self, "Import réussi", 
                        f"Document '{document_data['title']}' importé avec succès dans l'historique du client !")
                else:
                    QMessageBox.warning(self, "Erreur", 
                        "Impossible d'ajouter le document à l'historique.")
            else:
                QMessageBox.warning(self, "Erreur", 
                    "Impossible de créer le template pour les documents importés.")
                
        except Exception as e:
            QMessageBox.critical(self, "Erreur d'import", 
                f"Une erreur s'est produite lors du traitement du document:\n{str(e)}")
    
    def apply_modern_styles(self):
        """Applique les styles Windows 11 modernes à toute l'application"""
        modern_style = """
        /* === STYLES GLOBAUX WINDOWS 11 === */
        QMainWindow {
            background-color: #f8fafc;
            color: #1e293b;
            font-family: 'Segoe UI', Arial, sans-serif;
        }
        
        /* === ONGLETS MODERNES === */
        QTabWidget {
            background-color: #ffffff;
            border: none;
        }
        
        QTabWidget::pane {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            margin-top: 8px;
            padding: 16px;
        }
        
        QTabBar::tab {
            background-color: #f1f5f9;
            color: #64748b;
            border: 1px solid #e2e8f0;
            border-bottom: none;
            border-top-left-radius: 12px;
            border-top-right-radius: 12px;
            min-width: 220px;
            padding: 16px 24px;
            font-size: 14px;
            font-weight: 500;
            margin-right: 2px;
        }
        
        QTabBar::tab:selected {
            background-color: #ffffff;
            color: #1e293b;
            border-bottom: 2px solid #0078d4;
            font-weight: 600;
        }
        
        QTabBar::tab:hover {
            background-color: #ffffff;
            color: #1e293b;
        }
        
        /* === BOUTONS WINDOWS 11 === */
        QPushButton {
            background-color: #0078d4;
            color: white;
            border: none;
            border-radius: 8px;
            padding: 12px 24px;
            font-size: 14px;
            font-weight: 500;
            min-height: 20px;
        }
        
        QPushButton:hover {
            background-color: #106ebe;
            color: white;
        }
        
        QPushButton:pressed {
            background-color: #106ebe;
        }
        
        QPushButton:disabled {
            background-color: #94a3b8;
            color: white;
        }
        
        /* === VARIANTS DE BOUTONS === */
        QPushButton[class="secondary"] {
            background-color: #ffffff;
            color: #1e293b;
            border: 1px solid #e2e8f0;
        }
        
        QPushButton[class="secondary"]:hover {
            background-color: #f1f5f9;
            border-color: #0078d4;
            color: #1e293b;
        }
        
        QPushButton[class="success"] {
            background-color: #10b981;
            color: white;
        }
        
        QPushButton[class="success"]:hover {
            background-color: #059669;
        }
        
        QPushButton[class="warning"] {
            background-color: #f59e0b;
            color: white;
        }
        
        QPushButton[class="warning"]:hover {
            background-color: #d97706;
        }
        
        QPushButton[class="error"] {
            background-color: #ef4444;
            color: white;
        }
        
        QPushButton[class="error"]:hover {
            background-color: #dc2626;
        }
        
        /* === CHAMPS DE SAISIE MODERNES === */
        QLineEdit, QTextEdit, QSpinBox, QDoubleSpinBox, QDateEdit, QComboBox {
            background-color: #ffffff;
            color: #1e293b;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 12px 16px;
            font-size: 14px;
            selection-background-color: #0078d4;
        }
        
        QLineEdit:focus, QTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus, QComboBox:focus {
            border: 2px solid #0078d4;
            outline: none;
        }
        
        QComboBox::drop-down {
            border: none;
            width: 20px;
        }
        
        QComboBox::down-arrow {
            image: none;
            border-left: 5px solid transparent;
            border-right: 5px solid transparent;
            border-top: 5px solid #64748b;
            margin-right: 5px;
        }
        
        /* === TABLEAUX MODERNES === */
        QTableWidget {
            background-color: #ffffff;
            color: #1e293b;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            gridline-color: #e2e8f0;
            selection-background-color: #0078d4;
            selection-color: white;
        }
        
        QTableWidget::item {
            padding: 12px 8px;
            border: none;
        }
        
        QTableWidget::item:selected {
            background-color: #0078d4;
            color: white;
        }
        
        QHeaderView::section {
            background-color: #f1f5f9;
            color: #1e293b;
            border: none;
            border-bottom: 1px solid #e2e8f0;
            padding: 12px 8px;
            font-weight: 600;
            font-size: 14px;
        }
        
        QHeaderView::section:first {
            border-top-left-radius: 12px;
        }
        
        QHeaderView::section:last {
            border-top-right-radius: 12px;
        }
        
        /* === LISTES MODERNES === */
        QListWidget {
            background-color: #ffffff;
            color: #1e293b;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 8px;
            selection-background-color: #0078d4;
            selection-color: white;
        }
        
        QListWidget::item {
            background-color: transparent;
            border: none;
            border-radius: 8px;
            padding: 12px;
            margin: 2px;
        }
        
        QListWidget::item:selected {
            background-color: #0078d4;
            color: white;
        }
        
        QListWidget::item:hover {
            background-color: #f1f5f9;
            color: #1e293b;
        }
        
        /* === GROUPES MODERNES === */
        QGroupBox {
            background-color: #ffffff;
            color: #1e293b;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            margin-top: 16px;
            padding-top: 8px;
            font-weight: 600;
            font-size: 16px;
        }
        
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 16px;
            padding: 0 8px;
            background-color: #ffffff;
            color: #1e293b;
        }
        
        /* === BARRES DE DÉFILEMENT MODERNES === */
        QScrollBar:vertical {
            background-color: #f1f5f9;
            width: 12px;
            border-radius: 6px;
            margin: 0;
        }
        
        QScrollBar::handle:vertical {
            background-color: #94a3b8;
            border-radius: 6px;
            min-height: 20px;
        }
        
        QScrollBar::handle:vertical:hover {
            background-color: #64748b;
        }
        
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
            border: none;
            background: none;
        }
        
        QScrollBar:horizontal {
            background-color: #f1f5f9;
            height: 12px;
            border-radius: 6px;
            margin: 0;
        }
        
        QScrollBar::handle:horizontal {
            background-color: #94a3b8;
            border-radius: 6px;
            min-width: 20px;
        }
        
        QScrollBar::handle:horizontal:hover {
            background-color: #64748b;
        }
        
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
            border: none;
            background: none;
        }
        
        /* === MENUS MODERNES === */
        QMenuBar {
            background-color: #ffffff;
            color: #1e293b;
            border: none;
            padding: 4px;
            font-weight: 500;
        }
        
        QMenuBar::item {
            background-color: transparent;
            padding: 8px 16px;
            border-radius: 6px;
            margin: 2px;
        }
        
        QMenuBar::item:selected {
            background-color: #0078d4;
            color: white;
        }
        
        QMenu {
            background-color: #ffffff;
            color: #1e293b;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 4px;
        }
        
        QMenu::item {
            background-color: transparent;
            padding: 8px 16px;
            border-radius: 4px;
            margin: 1px;
        }
        
        QMenu::item:selected {
            background-color: #0078d4;
            color: white;
        }
        
        QMenu::item:hover {
            background-color: #f1f5f9;
            color: #1e293b;
        }
        
        /* === BARRES D'OUTILS MODERNES === */
        QToolBar {
            background-color: #ffffff;
            border: none;
            border-bottom: 1px solid #e2e8f0;
            padding: 8px;
            spacing: 8px;
        }
        
        QToolBar QPushButton {
            background-color: transparent;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 8px 16px;
            margin: 2px;
        }
        
        QToolBar QPushButton:hover {
            background-color: #f1f5f9;
            border-color: #0078d4;
        }
        
        /* === BARRES DE PROGRESSION MODERNES === */
        QProgressBar {
            background-color: #f1f5f9;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            text-align: center;
            font-weight: 500;
        }
        
        QProgressBar::chunk {
            background-color: #0078d4;
            border-radius: 8px;
        }
        
        /* === DIALOGUES MODERNES === */
        QDialog {
            background-color: #ffffff;
            color: #1e293b;
        }
        
        QDialogButtonBox {
            background-color: #ffffff;
            border: none;
        }
        
        QDialogButtonBox QPushButton {
            min-width: 80px;
            padding: 10px 20px;
            margin: 4px;
        }
        """
        
        # Appliquer les styles à l'application
        self.setStyleSheet(modern_style)
    
    def apply_main_window_styles(self):
        """Applique les styles personnalisés pour la fenêtre principale."""
        try:
            from .style_manager import StyleManager
            
            # Initialiser le gestionnaire de styles
            style_manager = StyleManager()
            
            # Configurer les objectNames pour les composants principaux
            self.setObjectName("MainWindow")
            
            # Configuration des boutons de navigation
            if hasattr(self, 'config_btn'):
                self.config_btn.setObjectName("ConfigButton")
                style_manager.configure_primary_button(self.config_btn)
            
            if hasattr(self, 'debug_btn'):
                self.debug_btn.setObjectName("DebugButton") 
                style_manager.configure_secondary_button(self.debug_btn)
            
            # Configuration des onglets
            if hasattr(self, 'tabs'):
                self.tabs.setObjectName("MainTabWidget")
                style_manager.configure_tab_widget(self.tabs)
            
            # Configuration des tableaux dans chaque onglet
            if hasattr(self, 'client_dashboard') and hasattr(self.client_dashboard, 'client_list'):
                self.client_dashboard.client_list.setObjectName("ClientTable")
                style_manager.configure_table(self.client_dashboard.client_list)
            
            if hasattr(self, 'agenda_dashboard') and hasattr(self.agenda_dashboard, 'appointment_list'):
                self.agenda_dashboard.appointment_list.setObjectName("AppointmentTable")
                style_manager.configure_table(self.agenda_dashboard.appointment_list)
                
            if hasattr(self, 'cabinet_dashboard') and hasattr(self.cabinet_dashboard, 'service_list'):
                self.cabinet_dashboard.service_list.setObjectName("ServiceTable")
                style_manager.configure_table(self.cabinet_dashboard.service_list)
            
            # Configuration des boutons d'action dans les dashboards
            self._configure_dashboard_buttons(style_manager)
            
            # Configuration de la barre de statut
            if hasattr(self, 'statusBar'):
                self.statusBar().setObjectName("MainStatusBar")
                style_manager.configure_status_bar(self.statusBar())
            
            print("✓ Styles de la fenêtre principale appliqués avec succès")
            
        except ImportError as e:
            print(f"⚠️ StyleManager non disponible : {e}")
        except Exception as e:
            print(f"❌ Erreur lors de l'application des styles : {e}")
    
    def _configure_dashboard_buttons(self, style_manager):
        """Configure les styles des boutons dans les dashboards."""
        try:
            # Boutons du dashboard client
            if hasattr(self, 'client_dashboard'):
                dashboard = self.client_dashboard
                if hasattr(dashboard, 'add_client_btn'):
                    dashboard.add_client_btn.setObjectName("AddClientButton")
                    style_manager.configure_primary_button(dashboard.add_client_btn)
                
                if hasattr(dashboard, 'modify_client_btn'):
                    dashboard.modify_client_btn.setObjectName("ModifyClientButton")
                    style_manager.configure_secondary_button(dashboard.modify_client_btn)
            
            # Boutons du dashboard agenda
            if hasattr(self, 'agenda_dashboard'):
                dashboard = self.agenda_dashboard
                if hasattr(dashboard, 'add_appointment_btn'):
                    dashboard.add_appointment_btn.setObjectName("AddAppointmentButton")
                    style_manager.configure_primary_button(dashboard.add_appointment_btn)
                    
                if hasattr(dashboard, 'modify_appointment_btn'):
                    dashboard.modify_appointment_btn.setObjectName("ModifyAppointmentButton")
                    style_manager.configure_secondary_button(dashboard.modify_appointment_btn)
            
            # Boutons du dashboard cabinet
            if hasattr(self, 'cabinet_dashboard'):
                dashboard = self.cabinet_dashboard
                if hasattr(dashboard, 'add_service_btn'):
                    dashboard.add_service_btn.setObjectName("AddServiceButton")
                    style_manager.configure_primary_button(dashboard.add_service_btn)
                    
                if hasattr(dashboard, 'assign_service_btn'):
                    dashboard.assign_service_btn.setObjectName("AssignServiceButton")
                    style_manager.configure_secondary_button(dashboard.assign_service_btn)
            
            # Boutons du dashboard financier
            if hasattr(self, 'financial_dashboard'):
                dashboard = self.financial_dashboard
                # Ajouter la configuration des boutons financiers selon leur disponibilité
                
        except Exception as e:
            print(f"❌ Erreur lors de la configuration des boutons : {e}")
    
    def apply_visual_effects(self):
        """Applique les effets visuels d'ombre et de relief à l'interface."""
        try:
            from .visual_effects import apply_visual_effects_to_window
            
            # Attendre que l'interface soit complètement initialisée
            self.update()
            self.repaint()
            
            # Appliquer les effets visuels
            success = apply_visual_effects_to_window(self)
            
            if success:
                print("✓ Effets visuels appliqués avec succès")
            else:
                print("⚠️ Certains effets visuels n'ont pas pu être appliqués")
                
        except ImportError as e:
            print(f"⚠️ Module d'effets visuels non disponible : {e}")
        except Exception as e:
            print(f"❌ Erreur lors de l'application des effets visuels : {e}")
    
    def apply_user_theme(self):
        """Applique le thème utilisateur défini dans les préférences."""
        try:
            import PyQt5.QtWidgets as widgets
            app = widgets.QApplication.instance()
            
            if app and hasattr(self, 'theme_manager'):
                current_theme = self.theme_manager.current_theme
                success = self.theme_manager.apply_theme(app, current_theme)
                
                if success:
                    print(f"✓ Thème '{current_theme}' appliqué avec succès")
                else:
                    print(f"⚠️ Erreur lors de l'application du thème '{current_theme}'")
                    
        except Exception as e:
            print(f"❌ Erreur lors de l'application du thème : {e}")
    
    def open_theme_selector(self):
        """Ouvre le sélecteur de thème."""
        try:
            from modules.theme_manager import ThemeSelectorDialog
            
            dialog = ThemeSelectorDialog(self.theme_manager, self)
            dialog.theme_changed.connect(self.on_theme_changed)
            dialog.exec_()
            
        except Exception as e:
            print(f"❌ Erreur ouverture sélecteur de thème : {e}")
            QMessageBox.critical(self, "Erreur", f"Impossible d'ouvrir le sélecteur de thème: {e}")
    
    def on_theme_changed(self, theme_name):
        """Réagit au changement de thème."""
        try:
            import PyQt5.QtWidgets as widgets
            app = widgets.QApplication.instance()
            
            if app and hasattr(self, 'theme_manager'):
                success = self.theme_manager.apply_theme(app, theme_name)
                
                if success:
                    print(f"✓ Thème changé pour '{theme_name}'")
                    # Rafraîchir l'interface pour prendre en compte les changements
                    self.update()
                else:
                    print(f"⚠️ Erreur lors du changement de thème")
                    
        except Exception as e:
            print(f"❌ Erreur lors du changement de thème : {e}")
