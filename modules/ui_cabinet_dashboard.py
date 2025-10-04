# Fichier : modules/ui_cabinet_dashboard.py
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QListWidget, 
                             QPushButton, QFormLayout, QLabel, QListWidgetItem, QComboBox, 
                             QSpinBox, QFileDialog, QMessageBox, QLineEdit, QTextEdit, 
                             QTabWidget, QScrollArea, QFrame, QDialog, QTableWidget, QTableWidgetItem)
from PyQt5.QtCore import Qt, QDate, QTime, QTimer
from PyQt5.QtGui import QFont, QPixmap, QImage
from datetime import datetime
import matplotlib.pyplot as plt
from io import BytesIO
import base64
import os
import logging

from modules.ui_custom_calendar_widget import CustomCalendarWidget
from modules.ui_time_grid_agenda import TimeGridAgenda
from modules.ui_expense_templates_dialog import ExpenseDialog, ExpenseTemplatesManagerDialog
from modules.ui_dialogs import URSSAFManagerDialog

class CabinetDashboard(QWidget):
    def __init__(self, db_manager=None, help_manager=None):
        print("🚀 DEBUG - CabinetDashboard: Début initialisation...")
        super().__init__()
        print("🚀 DEBUG - CabinetDashboard: Super() appelé")
        self.db_manager = db_manager
        self.financial_manager = None
        self.help_manager = help_manager
        self.time_grid_agenda = None  # Initialiser à None
        print("🚀 DEBUG - CabinetDashboard: Début init_ui...")
        self.init_ui()
        print("🚀 DEBUG - CabinetDashboard: init_ui terminé")

    def init_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setSpacing(20)
        
        left_column = QVBoxLayout()
        right_column = QVBoxLayout()

        self.services_group = QGroupBox("Prestations")
        services_layout = QVBoxLayout(self.services_group)
        self.service_list = QListWidget()
        self.service_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.add_service_button = QPushButton("Ajouter une prestation")
        self.add_service_button.setToolTip("Ajouter une nouvelle prestation avec description et prix")
        self.add_service_button.setAccessibleName("Bouton Ajouter Prestation")
        services_layout.addWidget(self.service_list)
        services_layout.addWidget(self.add_service_button)
        
        self.therapist_info_group = QGroupBox("Informations du Cabinet")
        therapist_layout = QFormLayout(self.therapist_info_group)
        self.therapist_name_label = QLabel("Non défini")
        self.therapist_siret_label = QLabel("Non défini")
        self.edit_therapist_info_button = QPushButton("Modifier les informations")
        self.edit_therapist_info_button.setToolTip("Modifier les informations du thérapeute (nom, SIRET, adresse)")
        self.edit_therapist_info_button.setAccessibleName("Bouton Modifier Informations Thérapeute")
        therapist_layout.addRow("Nom:", self.therapist_name_label)
        therapist_layout.addRow("SIRET:", self.therapist_siret_label)
        therapist_layout.addRow(self.edit_therapist_info_button)

        self.smtp_group = QGroupBox("Configuration E-mail")
        smtp_layout = QVBoxLayout(self.smtp_group)
        self.smtp_status_label = QLabel("Email: Non configuré")
        self.smtp_status_label.setStyleSheet("padding: 5px; background-color: #f8f9fa; border-radius: 3px;")
        self.configure_smtp_button = QPushButton("📧 Configurer Email")
        self.configure_smtp_button.setStyleSheet("QPushButton { background-color: #e74c3c; color: white; font-weight: bold; padding: 8px; }")
        self.configure_smtp_button.setToolTip("Configurer les paramètres SMTP pour l'envoi d'emails")
        self.configure_smtp_button.setAccessibleName("Bouton Configurer Email")
        smtp_layout.addWidget(self.smtp_status_label)
        smtp_layout.addWidget(self.configure_smtp_button)

        self.templates_group = QGroupBox("Modèles de Notes")
        templates_layout = QVBoxLayout(self.templates_group)
        self.manage_templates_button = QPushButton("Gérer mes modèles de notes")
        self.manage_templates_button.setToolTip("Créer et modifier les modèles de notes de séance")
        self.manage_templates_button.setAccessibleName("Bouton Gérer Modèles Notes")
        templates_layout.addWidget(self.manage_templates_button)

        # Bouton pour créer des événements thérapeute
        self.create_therapist_event_button = QPushButton("📝 Créer un événement pour le thérapeute")
        self.create_therapist_event_button.setStyleSheet("""
            QPushButton {
                background-color: #8e44ad;
                color: white;
                font-weight: bold;
                padding: 8px;
                border-radius: 5px;
                margin: 2px;
            }
            QPushButton:hover {
                background-color: #9b59b6;
            }
        """)
        self.create_therapist_event_button.setToolTip("Créer un événement personnel (formation, supervision, vacances, séminaire, etc.)")
        self.create_therapist_event_button.clicked.connect(self.handle_create_therapist_event)

        # NOUVELLE SECTION: Prochains Événements et Rendez-vous (déplacée de l'agenda)  
        self.upcoming_events_group = QGroupBox("📅 Prochains Événements")
        self.upcoming_events_group.setMaximumHeight(300)  # Augmenter légèrement la hauteur
        upcoming_layout = QVBoxLayout(self.upcoming_events_group)
        
        # Ajouter le bouton en haut de la section
        upcoming_layout.addWidget(self.create_therapist_event_button)
        
        # Zone scrollable pour les événements à venir
        self.upcoming_scroll = QScrollArea()
        self.upcoming_scroll.setWidgetResizable(True)
        self.upcoming_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        self.upcoming_widget = QWidget()
        self.upcoming_events_layout = QVBoxLayout(self.upcoming_widget)
        self.upcoming_events_layout.setSpacing(5)
        
        self.upcoming_scroll.setWidget(self.upcoming_widget)
        upcoming_layout.addWidget(self.upcoming_scroll)
        
        # Les sections URSSAF et Comptabilité ont été déplacées vers le dashboard financier

        left_column.addWidget(self.services_group)
        left_column.addWidget(self.therapist_info_group) 
        left_column.addWidget(self.smtp_group)
        left_column.addWidget(self.templates_group)
        left_column.addWidget(self.upcoming_events_group)  # AJOUT: section événements
        left_column.addStretch()

        self.calendar_group = QGroupBox("Agenda")
        calendar_layout = QVBoxLayout(self.calendar_group)
        
        # Nouvelle vue agenda avec grille horaire (sera initialisée dans set_managers)
        self.time_grid_agenda = None
        
        # Les rendez-vous seront chargés par l'agenda automatiquement

        indicators_layout = QHBoxLayout()
        self.ca_group = QGroupBox("Chiffre d'Affaires")
        ca_layout = QVBoxLayout(self.ca_group)
        self.ca_month_label = QLabel()
        self.ca_month_label.setFont(QFont("Arial", 12, QFont.Bold))
        self.ca_month_label.setAlignment(Qt.AlignCenter)
        self.ca_label = QLabel("0.00 €")
        self.ca_label.setFont(QFont("Arial", 20, QFont.Bold))
        self.ca_label.setAlignment(Qt.AlignCenter)
        ca_layout.addWidget(self.ca_month_label)
        ca_layout.addWidget(self.ca_label)

        self.datetime_group = QGroupBox("Date & Heure")
        datetime_layout = QVBoxLayout(self.datetime_group)
        self.date_label = QLabel()
        self.time_label = QLabel()
        self.date_label.setFont(QFont("Arial", 16))
        self.time_label.setFont(QFont("Arial", 20, QFont.Bold))
        self.date_label.setAlignment(Qt.AlignCenter)
        self.time_label.setAlignment(Qt.AlignCenter)
        datetime_layout.addWidget(self.date_label)
        datetime_layout.addWidget(self.time_label)
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_datetime)
        self.timer.start(1000)
        self.update_datetime()

        indicators_layout.addWidget(self.ca_group)
        indicators_layout.addWidget(self.datetime_group)

        right_column.addWidget(self.calendar_group)
        right_column.addLayout(indicators_layout)
        
        # Bouton d'aide contextuelle
        help_btn = QPushButton("? Aide Cabinet")
        help_btn.setToolTip("Afficher l'aide pour la gestion du cabinet")
        help_btn.setAccessibleName("Bouton Aide Cabinet")
        if self.help_manager:
            help_btn.clicked.connect(lambda: self.help_manager.show_interactive_help("cabinet", self))
        
        right_column.addWidget(help_btn)
        
        main_layout.addLayout(left_column, 1)
        main_layout.addLayout(right_column, 2)
        
        # Définir les tooltips conditionnels si l'aide est activée
        self.setup_conditional_tooltips()
    
    def setup_conditional_tooltips(self):
        """Configure les tooltips conditionnels si l'aide est activée"""
        if not self.help_manager:
            return
        
        # Les tooltips pour les fonctions financières sont maintenant dans le dashboard financier
        # Seuls les tooltips pour les fonctions de cabinet restent ici

    def on_personal_event_created(self, event_data):
        """Gère la création d'un événement personnel"""
        # L'agenda gère maintenant automatiquement les événements
        pass
    
    def load_all_appointments(self):
        """Charge tous les rendez-vous et les affiche dans le calendrier"""
        if not self.db_manager:
            return
        
        try:
            # Récupérer tous les rendez-vous
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT a.*, c.name as client_name
                FROM appointments a
                LEFT JOIN clients c ON a.client_id = c.id
                ORDER BY a.start_time
            """)
            
            appointments = []
            for row in cursor.fetchall():
                appointment = dict(row)
                # Le nom du client est déjà dans client_name grâce à l'alias SQL
                if not appointment.get('client_name'):
                    appointment['client_name'] = "Client inconnu"
                appointments.append(appointment)
            
            # Charger les événements dans la nouvelle vue agenda
            self.time_grid_agenda.load_day_events()
            
        except Exception as e:
            print(f"Erreur lors du chargement des rendez-vous: {e}")
    
    def on_date_selected(self, date):
        """Gère la sélection d'une date dans le calendrier (méthode conservée pour compatibilité)"""
        # Cette méthode n'est plus utilisée avec la nouvelle vue agenda
        # mais conservée pour éviter les erreurs
        pass

    def update_datetime(self):
        now = QDate.currentDate()
        self.date_label.setText(now.toString("dddd d MMMM yyyy"))
        time = QTime.currentTime()
        self.time_label.setText(time.toString("hh:mm:ss"))
        
    def update_therapist_info(self, info):
        if info:
            self.therapist_name_label.setText(info.get('name', 'Non défini'))
            self.therapist_siret_label.setText(info.get('siret', 'Non défini'))
        else:
            self.therapist_name_label.setText("Non défini")
            self.therapist_siret_label.setText("Non défini")

    def update_services(self, services):
        self.service_list.clear()
        for service in services:
            item = QListWidgetItem(f"{service['description']} - {service['default_price']:.2f} €")
            item.setData(Qt.UserRole, service['id'])
            self.service_list.addItem(item)
            
    def update_smtp_status(self, settings):
        if settings and settings.get('host'):
            self.smtp_status_label.setText(f"Configuré pour {settings.get('username')}")
            self.smtp_status_label.setStyleSheet("font-style: normal; color: green;")
        else:
            self.smtp_status_label.setText("Non configuré")
            self.smtp_status_label.setStyleSheet("font-style: italic; color: red;")

    def update_ca(self, amount, year=None, month=None):
        """Met à jour l'affichage du chiffre d'affaires avec le nom du mois"""
        from datetime import datetime
        
        if year is None or month is None:
            now = datetime.now()
            year = now.year
            month = now.month
        
        # Noms des mois en français
        month_names = [
            "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
            "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"
        ]
        
        month_name = month_names[month - 1]
        self.ca_month_label.setText(f"{month_name} {year}")
        self.ca_label.setText(f"{amount:.2f} €")

    def load_upcoming_events(self):
        """Charge les prochains événements dans la sidebar"""
        # Vider la liste existante
        for i in reversed(range(self.upcoming_events_layout.count())):
            child = self.upcoming_events_layout.itemAt(i).widget()
            if child:
                child.setParent(None)
                
        if not self.db_manager:
            no_events_label = QLabel("Base de données non disponible")
            no_events_label.setStyleSheet("color: #999; font-style: italic; padding: 10px;")
            self.upcoming_events_layout.addWidget(no_events_label)
            return
            
        try:
            from datetime import datetime, timedelta
            
            conn = self.db_manager.get_connection()
            conn.row_factory = lambda cursor, row: dict(zip([col[0] for col in cursor.description], row))
            cursor = conn.cursor()
            
            # Récupérer les prochains rendez-vous (30 jours)
            end_date = (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')
            
            cursor.execute("""
                SELECT a.*, c.name as client_name 
                FROM appointments a
                JOIN clients c ON a.client_id = c.id
                WHERE DATE(a.start_time) >= DATE('now')
                AND DATE(a.start_time) <= ?
                ORDER BY a.start_time
                LIMIT 10
            """, (end_date,))
            
            appointments = cursor.fetchall()
            
            # Récupérer les événements personnels
            cursor.execute("""
                SELECT * FROM personal_events
                WHERE DATE(start_time) >= DATE('now')
                AND DATE(start_time) <= ?
                ORDER BY start_time
                LIMIT 5
            """, (end_date,))
            
            personal_events = cursor.fetchall()
            
            # Récupérer les événements thérapeute
            therapist_events = []
            try:
                therapist_events = self.db_manager.get_therapist_events_for_calendar(
                    datetime.now().strftime('%Y-%m-%d'),
                    end_date
                )
                # Limiter à 5 événements
                therapist_events = therapist_events[:5]
            except Exception:
                pass
            
            # Afficher les événements
            total_events = 0
            
            # Afficher les rendez-vous clients
            for appt in appointments:
                self.create_upcoming_tile(appt, is_personal=False)
                total_events += 1
            
            # Afficher les événements thérapeute
            for tev in therapist_events:
                self.create_upcoming_tile(tev, is_personal=True, is_therapist_event=True)
                total_events += 1
                
            # Afficher les événements personnels
            for event in personal_events:
                self.create_upcoming_tile(event, is_personal=True)
                total_events += 1
            
            # Si aucun événement
            if total_events == 0:
                no_events_label = QLabel("Aucun événement à venir dans les 30 prochains jours")
                no_events_label.setStyleSheet("color: #999; font-style: italic; padding: 10px; text-align: center;")
                no_events_label.setWordWrap(True)
                self.upcoming_events_layout.addWidget(no_events_label)
            
        except Exception as e:
            error_label = QLabel(f"Erreur chargement événements: {str(e)}")
            error_label.setStyleSheet("color: #d32f2f; font-size: 10px; padding: 5px;")
            error_label.setWordWrap(True)
            self.upcoming_events_layout.addWidget(error_label)

    def create_upcoming_tile(self, event_data, is_personal=False, is_therapist_event=False):
        """Crée une tuile compacte pour un événement à venir dans la sidebar"""
        from datetime import datetime
        
        # Widget conteneur avec couleur selon le type d'événement
        tile = QFrame()
        tile.setFrameStyle(QFrame.StyledPanel)
        
        # Style selon le type d'événement
        if is_therapist_event:
            event_color = event_data.get('color', '#9370DB')
            background_color = f"{event_color}20"  # Transparence
            border_color = event_color
        elif is_personal:
            background_color = "#8e44ad20"
            border_color = "#8e44ad"
        else:
            background_color = "#f8f9fa"
            border_color = "#dee2e6"
        
        tile.setStyleSheet(f"""
            QFrame {{
                background-color: {background_color};
                border: 1px solid {border_color};
                border-radius: 5px;
                margin: 2px;
            }}
            QFrame:hover {{
                background-color: #e9ecef;
            }}
        """)
        
        layout = QVBoxLayout(tile)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(2)
        
        # Titre selon le type d'événement
        if is_therapist_event:
            event_type = event_data.get('event_type', 'Événement')
            title = f"🧘 {event_type}"
            title_color = event_data.get('color', '#9370DB')
        elif is_personal:
            title = event_data.get('title', 'Événement personnel')
            title_color = "#6c757d"
        else:
            title = event_data.get('client_name', 'Client')
            title_color = "#1e3a8a"
        
        title_label = QLabel(title)
        title_label.setStyleSheet(f"font-weight: bold; color: {title_color}; font-size: 11px;")
        title_label.setWordWrap(True)
        layout.addWidget(title_label)
        
        # Date et heure compactes
        try:
            start_dt = datetime.fromisoformat(event_data['start_time'].replace('Z', '+00:00'))
            
            # Format compact : "Mer 26/09 14:30"
            day_name = start_dt.strftime("%a")  # Abréviation du jour
            date_str = start_dt.strftime(f"{day_name} %d/%m %H:%M")
            
            date_label = QLabel(date_str)
            date_label.setStyleSheet("color: #495057; font-size: 10px;")
            layout.addWidget(date_label)
            
        except Exception:
            date_label = QLabel("Date invalide")
            date_label.setStyleSheet("color: #dc3545; font-size: 10px;")
            layout.addWidget(date_label)
        
        # Détails d'événement (optionnel)
        if is_therapist_event and event_data.get('title'):
            details_label = QLabel(event_data['title'])
            details_label.setStyleSheet("color: #6c757d; font-size: 9px;")
            details_label.setWordWrap(True)
            layout.addWidget(details_label)
        elif not is_personal and event_data.get('title'):
            type_label = QLabel(event_data['title'])
            type_label.setStyleSheet("color: #6c757d; font-size: 9px;")
            type_label.setWordWrap(True)
            layout.addWidget(type_label)
        
        self.upcoming_events_layout.addWidget(tile)

    def set_managers(self, db_manager, email_manager, test_manager, directory_manager):
        """Initialise les gestionnaires nécessaires"""
        print("🚀 DEBUG - CabinetDashboard.set_managers: Début...")
        self.db_manager = db_manager
        self.email_manager = email_manager
        self.test_manager = test_manager
        self.directory_manager = directory_manager
        print("🚀 DEBUG - CabinetDashboard.set_managers: Managers assignés")
        
        # Temporairement remplacé par un widget simple pour debug
        print("🚀 DEBUG - CabinetDashboard.set_managers: Initialisation agenda...")
        if self.time_grid_agenda is None:
            calendar_layout = self.calendar_group.layout()
            # Try to create the full featured agenda. Fall back to a minimal stub on error.
            try:
                print("🚀 DEBUG - CabinetDashboard.set_managers: Création TimeGridAgenda...")
                self.time_grid_agenda = TimeGridAgenda(self.db_manager, self.email_manager)
                print("🚀 DEBUG - CabinetDashboard.set_managers: TimeGridAgenda créé")
                
                # Connect personal event signal to parent if available
                try:
                    parent = self.parent()
                    if parent and hasattr(parent, 'on_personal_event_created'):
                        self.time_grid_agenda.personal_event_created.connect(parent.on_personal_event_created)
                        print("🚀 DEBUG - CabinetDashboard.set_managers: Signal connecté")
                except Exception:
                    pass

                calendar_layout.addWidget(self.time_grid_agenda)
                print("🚀 DEBUG - CabinetDashboard.set_managers: Agenda ajouté au layout")
                
                # Load events into the agenda
                try:
                    print("🚀 DEBUG - CabinetDashboard.set_managers: Chargement événements...")
                    self.time_grid_agenda.load_events()
                    print("🚀 DEBUG - CabinetDashboard.set_managers: Événements chargés")
                    
                    # PLUS BESOIN: les événements à venir sont maintenant dans la sidebar
                    # print("🚀 DEBUG - CabinetDashboard.set_managers: Chargement événements à venir...")
                    # self.time_grid_agenda.load_upcoming_events()
                    # print("🚀 DEBUG - CabinetDashboard.set_managers: Événements à venir chargés")
                except Exception:
                    # Non-fatal: keep the agenda but log the issue
                    print("🚀 DEBUG - CabinetDashboard.set_managers: ERREUR chargement événements")
                    logging.exception("Impossible de charger les événements de l'agenda")

            except Exception as e:
                print(f"🚀 DEBUG - CabinetDashboard.set_managers: ERREUR création agenda: {e}")
                # Fallback minimal widget to avoid breaking the UI
                from PyQt5.QtWidgets import QLabel
                temp_widget = QLabel("Agenda temporairement désactivé pour debug")
                temp_widget.setStyleSheet("padding: 20px; background-color: #f0f0f0; border: 1px solid #ccc;")
                calendar_layout.addWidget(temp_widget)

                class MinimalAgenda:
                    def refresh_current_view(self):
                        pass
                    def load_upcoming_events(self):
                        pass
                    def load_events(self):
                        pass

                self.time_grid_agenda = MinimalAgenda()
        
        # Initialiser le FinancialManager
        print("🚀 DEBUG - CabinetDashboard.set_managers: Initialisation FinancialManager...")
        from modules.financial_manager import FinancialManager
        self.financial_manager = FinancialManager(db_manager)
        print("🚀 DEBUG - CabinetDashboard.set_managers: FinancialManager initialisé")
        
        # NOUVEAU: Charger les événements à venir dans la sidebar
        try:
            print("🚀 DEBUG - CabinetDashboard.set_managers: Chargement événements sidebar...")
            self.load_upcoming_events()
            print("🚀 DEBUG - CabinetDashboard.set_managers: Événements sidebar chargés")
        except Exception as e:
            print(f"🚀 DEBUG - CabinetDashboard.set_managers: ERREUR chargement sidebar: {e}")
            logging.exception("Impossible de charger les événements de la sidebar")
        
        # L'agenda se chargera automatiquement avec le db_manager
        
        # Les connexions des boutons financiers ont été déplacées vers le dashboard financier
        print("🚀 DEBUG - CabinetDashboard.set_managers: TERMINÉ")
    
    def update_email_status(self, status):
        """Met à jour le statut de l'email"""
        self.smtp_status_label.setText(f"Email: {status}")
        if "Non configuré" in status or "incomplet" in status.lower():
            self.smtp_status_label.setStyleSheet("padding: 5px; background-color: #f8d7da; color: #721c24; border-radius: 3px;")
        elif "Configuré" in status:
            self.smtp_status_label.setStyleSheet("padding: 5px; background-color: #d4edda; color: #155724; border-radius: 3px;")
        else:
            self.smtp_status_label.setStyleSheet("padding: 5px; background-color: #f8f9fa; border-radius: 3px;")

    def calculate_and_generate_urssaf(self):
        """Calcule et génère le rapport URSSAF"""
        if not self.financial_manager:
            QMessageBox.warning(self, "Erreur", "FinancialManager non initialisé.")
            return
            
        quarter = self.quarter_combo.currentIndex() + 1
        year = self.year_spin.value()
        
        # Calculer les cotisations URSSAF
        urssaf_data = self.financial_manager.calculate_urssaf(quarter, year)
        if "error" in urssaf_data:
            QMessageBox.critical(self, "Erreur", f"Erreur lors du calcul URSSAF : {urssaf_data['error']}")
            return

        # Demander où sauvegarder le fichier
        file_path, _ = QFileDialog.getSaveFileName(
            self, 
            "Enregistrer le rapport URSSAF", 
            f"Rapport_URSSAF_T{quarter}_{year}.pdf", 
            "PDF Files (*.pdf)"
        )
        
        if file_path:
            # Récupérer les informations du thérapeute
            therapist_info = self.db_manager.get_therapist_info()
            
            # Générer le rapport PDF
            success = self.financial_manager.generate_urssaf_report(file_path, urssaf_data, therapist_info)
            
            if success:
                QMessageBox.information(self, "Succès", f"Rapport URSSAF généré : {file_path}")
                
                # Afficher les alertes si nécessaire
                if urssaf_data['threshold_alert']:
                    QMessageBox.warning(
                        self, 
                        "Alerte Seuil", 
                        f"Votre CA annuel ({urssaf_data['annual_ca']:.2f} €) dépasse le seuil de {urssaf_data['threshold']} €.\n\nVeuillez vérifier votre statut auto-entrepreneur."
                    )
                elif urssaf_data['total_ca'] == 0:
                    QMessageBox.information(
                        self, 
                        "Information", 
                        "CA nul pour ce trimestre. Déclarez 0 € à l'URSSAF."
                    )
            else:
                QMessageBox.critical(self, "Erreur", "Échec de la génération du rapport URSSAF.")

    # Méthodes comptables
    def show_urssaf_manager_dialog(self):
        """Affiche le dialogue de gestion des cotisations URSSAF"""
        dialog = URSSAFManagerDialog(self.db_manager, self.financial_manager, self)
        dialog.exec_()

    def show_add_expense_dialog(self):
        """Affiche le dialogue pour ajouter une dépense avec modèles"""
        dialog = ExpenseDialog(self.db_manager, parent=self)
        if dialog.exec_() == QDialog.Accepted:
            QMessageBox.information(self, "Succès", "Dépense ajoutée avec succès.")

    def show_expense_templates_manager(self):
        """Affiche le gestionnaire de modèles de charges"""
        dialog = ExpenseTemplatesManagerDialog(self.db_manager, parent=self)
        dialog.exec_()

    def show_add_balance_dialog(self):
        """Affiche le dialogue pour ajouter un solde bancaire"""
        dialog = AccountingDialog("Solde Bancaire", self)
        if dialog.exec_() == QDialog.Accepted:
            data = dialog.get_data()
            if self.db_manager.add_bank_balance(data['amount'], data['date']):
                QMessageBox.information(self, "Succès", "Solde bancaire ajouté avec succès.")
            else:
                QMessageBox.critical(self, "Erreur", "Échec de l'ajout du solde bancaire.")

    def show_add_asset_dialog(self):
        """Affiche le dialogue pour ajouter une immobilisation"""
        dialog = AccountingDialog("Immobilisation", self)
        if dialog.exec_() == QDialog.Accepted:
            data = dialog.get_data()
            if self.db_manager.add_asset(data['description'], data['amount'], data['date']):
                QMessageBox.information(self, "Succès", "Immobilisation ajoutée avec succès.")
            else:
                QMessageBox.critical(self, "Erreur", "Échec de l'ajout de l'immobilisation.")

    def show_generate_reports_dialog(self):
        """Affiche le dialogue pour générer les rapports comptables"""
        dialog = ReportsDialog(self.financial_manager, self)
        dialog.exec_()

    def display_financial_chart(self, year: int):
        """Affiche un graphique financier"""
        try:
            data = self.financial_manager.get_financial_summary(year)
            
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
            
            # Graphique 1: Revenus vs Charges
            categories = ['CA', 'Cotisations', 'Dépenses', 'Résultat']
            values = [data['revenue'], 0, 0, data['net_income']]  # Les cotisations et dépenses seront calculées
            
            ax1.bar(categories, values, color=['#3498db', '#e74c3c', '#f39c12', '#27ae60'])
            ax1.set_title(f"Résumé Financier {year}")
            ax1.set_ylabel("Montant (€)")
            
            # Graphique 2: Évolution mensuelle (simulé)
            months = ['Jan', 'Fév', 'Mar', 'Avr', 'Mai', 'Jun', 'Jul', 'Aoû', 'Sep', 'Oct', 'Nov', 'Déc']
            monthly_revenue = [data['revenue'] / 12] * 12  # Distribution égale pour l'exemple
            
            ax2.plot(months, monthly_revenue, marker='o', color='#3498db', linewidth=2)
            ax2.set_title(f"Évolution Mensuelle {year}")
            ax2.set_ylabel("CA (€)")
            ax2.tick_params(axis='x', rotation=45)
            
            plt.tight_layout()
            
            # Convertir en image pour Qt
            buf = BytesIO()
            fig.savefig(buf, format='png', dpi=100, bbox_inches='tight')
            buf.seek(0)
            img_data = base64.b64encode(buf.read()).decode('utf-8')
            plt.close(fig)
            
            # Afficher l'image (nécessiterait un QLabel dédié)
            return img_data
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur génération graphique: {str(e)}")
            return None
            
    def handle_create_therapist_event(self):
        """Ouvre la fenêtre de création d'événement thérapeute"""
        try:
            from modules.ui_therapist_event_dialog import TherapistEventDialog
            dialog = TherapistEventDialog(self.db_manager, self)
            
            if dialog.exec_() == dialog.Accepted:
                event_data = dialog.get_data()
                
                # Créer l'événement en base de données
                event_id = self.db_manager.add_therapist_event(
                    event_type=event_data['type'],
                    title=event_data['title'],
                    start_time=event_data['start_time'].isoformat(),
                    end_time=event_data['end_time'].isoformat(),
                    notes=event_data['notes'],
                    color=event_data['color']
                )
                
                if event_id:
                    # Rafraîchir l'affichage des événements
                    self.load_upcoming_events()
                    
                    # Émettre un signal pour rafraîchir l'agenda si nécessaire
                    try:
                        if hasattr(self.parent(), 'refresh_appointments_for_date'):
                            self.parent().refresh_appointments_for_date()
                    except:
                        pass
                    
                    from PyQt5.QtWidgets import QMessageBox
                    QMessageBox.information(self, "Succès", "Événement créé avec succès !")
                else:
                    from PyQt5.QtWidgets import QMessageBox
                    QMessageBox.critical(self, "Erreur", "Impossible de créer l'événement.")
                    
        except ImportError:
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Fonctionnalité en cours", 
                              "La création d'événements thérapeute sera bientôt disponible.")
        except Exception as e:
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la création de l'événement: {str(e)}")


class AccountingDialog(QDialog):
    """Dialogue pour saisir des données comptables"""
    
    def __init__(self, dialog_type, parent=None):
        super().__init__(parent)
        self.dialog_type = dialog_type
        self.setWindowTitle(f"Ajouter {dialog_type}")
        self.setModal(True)
        self.init_ui()
        
    def init_ui(self):
        layout = QFormLayout(self)
        
        if self.dialog_type == "Cotisation URSSAF":
            self.amount_input = QLineEdit()
            self.period_input = QLineEdit()
            self.date_input = QLineEdit()
            self.date_input.setText(datetime.now().strftime("%Y-%m-%d"))
            
            layout.addRow("Montant (€):", self.amount_input)
            layout.addRow("Période (ex. 2025-Q1):", self.period_input)
            layout.addRow("Date de paiement:", self.date_input)
            
        elif self.dialog_type == "Dépense":
            self.description_input = QLineEdit()
            self.amount_input = QLineEdit()
            self.date_input = QLineEdit()
            self.date_input.setText(datetime.now().strftime("%Y-%m-%d"))
            self.category_combo = QComboBox()
            self.category_combo.addItems(["Fournitures", "Déplacements", "Frais généraux", "Formation", "Autres"])
            
            layout.addRow("Description:", self.description_input)
            layout.addRow("Montant (€):", self.amount_input)
            layout.addRow("Date:", self.date_input)
            layout.addRow("Catégorie:", self.category_combo)
            
        elif self.dialog_type == "Solde Bancaire":
            self.amount_input = QLineEdit()
            self.date_input = QLineEdit()
            self.date_input.setText(datetime.now().strftime("%Y-%m-%d"))
            
            layout.addRow("Solde (€):", self.amount_input)
            layout.addRow("Date:", self.date_input)
            
        elif self.dialog_type == "Immobilisation":
            self.description_input = QLineEdit()
            self.amount_input = QLineEdit()
            self.date_input = QLineEdit()
            self.date_input.setText(datetime.now().strftime("%Y-%m-%d"))
            
            layout.addRow("Description:", self.description_input)
            layout.addRow("Valeur (€):", self.amount_input)
            layout.addRow("Date d'achat:", self.date_input)
        
        # Boutons
        button_layout = QHBoxLayout()
        self.ok_button = QPushButton("OK")
        self.cancel_button = QPushButton("Annuler")
        
        self.ok_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)
        
        button_layout.addWidget(self.ok_button)
        button_layout.addWidget(self.cancel_button)
        layout.addRow(button_layout)
        
    def get_data(self):
        """Retourne les données saisies"""
        data = {}
        
        if hasattr(self, 'amount_input'):
            data['amount'] = float(self.amount_input.text()) if self.amount_input.text() else 0.0
        if hasattr(self, 'description_input'):
            data['description'] = self.description_input.text()
        if hasattr(self, 'date_input'):
            data['date'] = self.date_input.text()
        if hasattr(self, 'period_input'):
            data['period'] = self.period_input.text()
        if hasattr(self, 'category_combo'):
            data['category'] = self.category_combo.currentText()
            
        return data


class ReportsDialog(QDialog):
    """Dialogue pour générer les rapports comptables"""
    
    def __init__(self, financial_manager, parent=None):
        super().__init__(parent)
        self.financial_manager = financial_manager
        self.setWindowTitle("Générer Rapports Comptables")
        self.setModal(True)
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Sélection de l'année
        year_layout = QHBoxLayout()
        year_layout.addWidget(QLabel("Année:"))
        self.year_spin = QSpinBox()
        self.year_spin.setRange(2020, 2030)
        self.year_spin.setValue(datetime.now().year())
        year_layout.addWidget(self.year_spin)
        year_layout.addStretch()
        layout.addLayout(year_layout)
        
        # Boutons d'export
        self.export_csv_btn = QPushButton("📊 Exporter Écritures CSV")
        self.export_income_btn = QPushButton("📈 Exporter Compte de Résultat PDF")
        self.export_balance_btn = QPushButton("📋 Exporter Bilan PDF")
        self.export_all_btn = QPushButton("📁 Exporter Tous les Rapports")
        
        layout.addWidget(self.export_csv_btn)
        layout.addWidget(self.export_income_btn)
        layout.addWidget(self.export_balance_btn)
        layout.addWidget(self.export_all_btn)
        
        # Boutons de fermeture
        button_layout = QHBoxLayout()
        self.close_button = QPushButton("Fermer")
        self.close_button.clicked.connect(self.accept)
        button_layout.addStretch()
        button_layout.addWidget(self.close_button)
        layout.addLayout(button_layout)
        
        # Connecter les signaux
        self.export_csv_btn.clicked.connect(self.export_csv)
        self.export_income_btn.clicked.connect(self.export_income_statement)
        self.export_balance_btn.clicked.connect(self.export_balance_sheet)
        self.export_all_btn.clicked.connect(self.export_all)
        
    def export_csv(self):
        year = self.year_spin.value()
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Exporter Écritures Comptables", 
            f"ecritures_comptables_{year}.csv", "CSV Files (*.csv)"
        )
        if file_path:
            if self.financial_manager.export_accounting_records(year, file_path):
                QMessageBox.information(self, "Succès", f"Écritures exportées: {file_path}")
            else:
                QMessageBox.critical(self, "Erreur", "Échec de l'export CSV")
                
    def export_income_statement(self):
        year = self.year_spin.value()
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Exporter Compte de Résultat", 
            f"compte_resultat_{year}.pdf", "PDF Files (*.pdf)"
        )
        if file_path:
            if self.financial_manager.export_income_statement(year, file_path):
                QMessageBox.information(self, "Succès", f"Compte de résultat exporté: {file_path}")
            else:
                QMessageBox.critical(self, "Erreur", "Échec de l'export PDF")
                
    def export_balance_sheet(self):
        year = self.year_spin.value()
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Exporter Bilan Comptable", 
            f"bilan_comptable_{year}.pdf", "PDF Files (*.pdf)"
        )
        if file_path:
            if self.financial_manager.export_balance_sheet(year, file_path):
                QMessageBox.information(self, "Succès", f"Bilan exporté: {file_path}")
            else:
                QMessageBox.critical(self, "Erreur", "Échec de l'export PDF")
                
    def export_all(self):
        year = self.year_spin.value()
        folder = QFileDialog.getExistingDirectory(self, "Sélectionner le dossier de destination")
        if folder:
            success_count = 0
            
            # Export CSV
            csv_path = os.path.join(folder, f"ecritures_comptables_{year}.csv")
            if self.financial_manager.export_accounting_records(year, csv_path):
                success_count += 1
                
            # Export PDF
            income_path = os.path.join(folder, f"compte_resultat_{year}.pdf")
            if self.financial_manager.export_income_statement(year, income_path):
                success_count += 1
                
            balance_path = os.path.join(folder, f"bilan_comptable_{year}.pdf")
            if self.financial_manager.export_balance_sheet(year, balance_path):
                success_count += 1
                
            QMessageBox.information(self, "Succès", f"{success_count}/3 rapports exportés avec succès dans {folder}")


class AccountingDialog(QDialog):
    """Dialogue pour saisir des données comptables"""
    def __init__(self, title, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.resize(400, 300)
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Montant
        layout.addWidget(QLabel("Montant (€):"))
        self.amount_input = QLineEdit()
        self.amount_input.setPlaceholderText("0.00")
        layout.addWidget(self.amount_input)
        
        # Période
        layout.addWidget(QLabel("Période (ex. 2025-Q1):"))
        self.period_input = QLineEdit()
        self.period_input.setPlaceholderText("2025-Q1")
        layout.addWidget(self.period_input)
        
        # Date
        layout.addWidget(QLabel("Date de paiement (optionnel):"))
        self.date_input = QLineEdit()
        self.date_input.setPlaceholderText("YYYY-MM-DD")
        layout.addWidget(self.date_input)
        
        # Boutons
        button_layout = QHBoxLayout()
        self.save_btn = QPushButton("Sauvegarder")
        self.cancel_btn = QPushButton("Annuler")
        
        self.save_btn.clicked.connect(self.accept)
        self.cancel_btn.clicked.connect(self.reject)
        
        button_layout.addWidget(self.save_btn)
        button_layout.addWidget(self.cancel_btn)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def get_data(self):
        """Retourne les données saisies"""
        return {
            'amount': float(self.amount_input.text()) if self.amount_input.text() else 0.0,
            'period': self.period_input.text(),
            'payment_date': self.date_input.text() if self.date_input.text() else None
        }
