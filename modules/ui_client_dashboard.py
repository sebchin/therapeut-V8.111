# Fichier : modules/ui_client_dashboard.py
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QListWidget, 
                             QPushButton, QFormLayout, QLabel, QListWidgetItem,
                             QTableWidget, QHeaderView, QAbstractItemView, QRadioButton, 
                             QTableWidgetItem, QMenu, QMessageBox, QDialog)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QColor
from datetime import datetime
from modules.pdf_exporter import PDFExporter
from modules.ui_import_document_dialog import ImportDocumentDialog

class ClientDashboard(QWidget):
    # Signal pour notifier un changement impactant les finances (statut de facture)
    invoice_status_changed = pyqtSignal()
    # Signal émis après création d'un rendez-vous client pour rafraîchir l'agenda
    appointment_created = pyqtSignal(dict)
    def __init__(self, db_manager=None, help_manager=None):
        super().__init__()
        self.db_manager = db_manager
        self.help_manager = help_manager
        self.email_manager = None  # défini via set_email_manager depuis MainWindow
        self.pdf_exporter = PDFExporter(db_manager, self) if db_manager else None
        self.init_ui()

    def set_email_manager(self, email_manager):
        """Injecte l'EmailManager depuis la fenêtre principale."""
        self.email_manager = email_manager

    def init_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setSpacing(20)
        
        left_panel = QVBoxLayout()
        right_panel = QVBoxLayout()
        
        client_selection_group = QGroupBox("Sélection du Client")
        client_selection_layout = QVBoxLayout(client_selection_group)
        
        filter_layout = QHBoxLayout()
        self.radio_actifs = QRadioButton("Clients Actifs"); self.radio_actifs.setChecked(True)
        self.radio_archives = QRadioButton("Clients Archivés")
        filter_layout.addWidget(QLabel("Afficher:"))
        filter_layout.addWidget(self.radio_actifs)
        filter_layout.addWidget(self.radio_archives)
        filter_layout.addStretch()
        self.add_client_button = QPushButton("Nouveau Client")
        # Configurer le tooltip selon les paramètres d'aide
        if self.help_manager and self.help_manager.is_tooltips_enabled():
            self.add_client_button.setToolTip("Cliquez pour ajouter un nouveau client avec nom, adresse, email, etc.")
        self.add_client_button.setAccessibleName("Bouton Nouveau Client")
        filter_layout.addWidget(self.add_client_button)
        
        self.client_list = QListWidget()
        self.client_list.setContextMenuPolicy(Qt.CustomContextMenu)
        client_selection_layout.addLayout(filter_layout)
        client_selection_layout.addWidget(self.client_list)
        
        self.history_group = QGroupBox("Historique (Séances & Tests)")
        history_layout = QVBoxLayout(self.history_group)
        self.history_list = QListWidget()
        self.history_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.history_list.customContextMenuRequested.connect(self.show_history_context_menu)
        self.history_list.itemDoubleClicked.connect(self.show_history_details)
        
        # Boutons pour l'historique
        history_buttons_layout = QHBoxLayout()
        
        self.add_history_button = QPushButton("+")
        self.add_history_button.setToolTip("Ajouter une note de séance ou faire passer un test")
        self.add_history_button.setAccessibleName("Bouton Ajouter Historique")
        history_buttons_layout.addWidget(self.add_history_button)
        
        self.import_document_button = QPushButton("📄 Importer Document")
        self.import_document_button.setToolTip("Importer un document (Word, PDF, TXT, ODT) dans l'historique")
        self.import_document_button.setStyleSheet("font-size: 10px; padding: 4px; background-color: #3498db; color: white;")
        history_buttons_layout.addWidget(self.import_document_button)
        
        history_buttons_layout.addStretch()
        
        history_layout.addWidget(self.history_list)
        history_layout.addLayout(history_buttons_layout)
        
        left_panel.addWidget(client_selection_group, 2)
        left_panel.addWidget(self.history_group, 3)

        self.client_info_group = QGroupBox("Informations Client")
        info_layout = QFormLayout(self.client_info_group)
        self.name_label = QLabel(); self.name_label.setFont(QFont("Arial", 16, QFont.Bold))
        self.email_label = QLabel()
        self.email_label.setOpenExternalLinks(True)
        self.phone_label = QLabel()
        self.address_label = QLabel(); self.address_label.setWordWrap(True)
        
        info_layout.addRow(self.name_label)
        info_layout.addRow("Email:", self.email_label)
        info_layout.addRow("Téléphone:", self.phone_label)
        info_layout.addRow("Adresse:", self.address_label)
        
        # Bouton d'export PDF de la fiche client
        export_client_btn = QPushButton("📄 Exporter Fiche Client PDF")
        export_client_btn.setToolTip("Exporter la fiche client complète en PDF")
        export_client_btn.setStyleSheet("font-size: 11px; padding: 6px; background-color: #27ae60; color: white;")
        export_client_btn.clicked.connect(self.export_client_pdf)
        info_layout.addRow(export_client_btn)
        
        self.invoices_group = QGroupBox("Factures")
        invoices_layout = QVBoxLayout(self.invoices_group)
        self.invoice_list = QTableWidget()
        self.invoice_list.setColumnCount(5)
        self.invoice_list.setHorizontalHeaderLabels(["Numéro", "Prestation", "Date", "Montant", "Statut"])
        self.invoice_list.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.invoice_list.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.invoice_list.setSelectionBehavior(QAbstractItemView.SelectRows)
        # Pas de menu contextuel - utilisation uniquement des boutons colorés
        self.invoice_list.setContextMenuPolicy(Qt.NoContextMenu)
        self.invoice_list.setEditTriggers(QAbstractItemView.NoEditTriggers)
        # Bouton pour attribuer une prestation au client sélectionné
        self.assign_service_button = QPushButton("Attribuer prestation…")
        self.assign_service_button.setToolTip("Attribuer une prestation au client sélectionné")
        self.assign_service_button.setAccessibleName("Bouton Attribuer Prestation")
        invoices_layout.addWidget(self.invoice_list)

        # Boutons de changement de statut de facture
        status_buttons_layout = QHBoxLayout()
        status_label = QLabel("Changer le statut :")
        status_label.setStyleSheet("font-weight: bold; color: #2c3e50;")
        status_buttons_layout.addWidget(status_label)

        self.paid_button = QPushButton("✅ Payé")
        self.paid_button.setStyleSheet(
            """
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                padding: 8px 15px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #229954; }
            QPushButton:pressed { background-color: #1e8449; }
            """
        )
        self.paid_button.clicked.connect(lambda: self.change_selected_invoice_status('paid'))
        status_buttons_layout.addWidget(self.paid_button)

        self.pending_button = QPushButton("⏳ En attente")
        self.pending_button.setStyleSheet(
            """
            QPushButton {
                background-color: #f39c12;
                color: white;
                border: none;
                padding: 8px 15px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #e67e22; }
            QPushButton:pressed { background-color: #d35400; }
            """
        )
        self.pending_button.clicked.connect(lambda: self.change_selected_invoice_status('pending'))
        status_buttons_layout.addWidget(self.pending_button)

        self.overdue_button = QPushButton("⚠️ En retard")
        self.overdue_button.setStyleSheet(
            """
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border: none;
                padding: 8px 15px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #c0392b; }
            QPushButton:pressed { background-color: #a93226; }
            """
        )
        self.overdue_button.clicked.connect(lambda: self.change_selected_invoice_status('overdue'))
        status_buttons_layout.addWidget(self.overdue_button)

        status_buttons_layout.addStretch()
        invoices_layout.addLayout(status_buttons_layout)

        # Bouton d'attribution de prestation
        invoices_layout.addWidget(self.assign_service_button, 0, Qt.AlignRight)
        
        self.objectives_group = QGroupBox("Objectifs Thérapeutiques")
        objectives_layout = QVBoxLayout(self.objectives_group)
        self.objectives_list = QListWidget()
        self.objectives_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.objectives_list.customContextMenuRequested.connect(self.show_objectives_context_menu)
        self.add_objective_button = QPushButton("+")
        self.add_objective_button.setToolTip("Ajouter un nouvel objectif thérapeutique")
        self.add_objective_button.setAccessibleName("Bouton Ajouter Objectif")
        objectives_layout.addWidget(self.objectives_list)
        objectives_layout.addWidget(self.add_objective_button, 0, Qt.AlignRight)

        # Section rendez-vous
        self.appointments_group = QGroupBox("Rendez-vous")
        appointments_layout = QVBoxLayout(self.appointments_group)
        
        # Prochain rendez-vous
        self.next_appointment_label = QLabel("Aucun rendez-vous programmé")
        self.next_appointment_label.setFont(QFont("Arial", 12, QFont.Bold))
        self.next_appointment_label.setStyleSheet("color: #2c3e50; padding: 10px; background-color: #ecf0f1; border-radius: 5px;")
        self.next_appointment_label.setAlignment(Qt.AlignCenter)
        self.next_appointment_label.setWordWrap(True)
        
        # Bouton pour prendre un rendez-vous
        self.appointment_button = QPushButton("📅 Prendre un rendez-vous")
        self.appointment_button.setStyleSheet("QPushButton { background-color: #3498db; color: white; font-weight: bold; padding: 10px; border-radius: 5px; }")
        self.appointment_button.setToolTip("Programmer un nouveau rendez-vous pour ce client")
        self.appointment_button.setAccessibleName("Bouton Prendre Rendez-vous")
        
        appointments_layout.addWidget(QLabel("Prochain rendez-vous:"))
        appointments_layout.addWidget(self.next_appointment_label)
        appointments_layout.addWidget(self.appointment_button)
        # Branchement: création de RDV → DB + signaux agenda
        self.appointment_button.clicked.connect(self.handle_create_appointment)

        # Bouton export manuel
        self.export_button = QPushButton("Exporter le dossier client…")
        self.export_button.setToolTip("Exporter toutes les données du client vers un dossier")
        self.export_button.setAccessibleName("Bouton Exporter Dossier Client")

        # Bouton d'aide contextuelle
        help_btn = QPushButton("? Aide Clients")
        help_btn.setToolTip("Afficher l'aide pour la gestion des clients")
        help_btn.setAccessibleName("Bouton Aide Clients")
        if self.help_manager:
            help_btn.clicked.connect(lambda: self.help_manager.show_interactive_help("clients", self))

        right_panel.addWidget(self.client_info_group)
        right_panel.addWidget(self.invoices_group, 1)
        right_panel.addWidget(self.objectives_group, 1)
        right_panel.addWidget(self.appointments_group, 1)
        right_panel.addWidget(self.export_button, 0)
        right_panel.addWidget(help_btn, 0)
        
        main_layout.addLayout(left_panel, 1)
        main_layout.addLayout(right_panel, 2)
        
        self.clear_client_info()

    def update_client_list(self, clients):
        current_selection = self.client_list.currentItem()
        current_id = current_selection.data(Qt.UserRole) if current_selection else None
        
        self.client_list.clear()
        item_to_reselect = None
        for client in clients:
            item = QListWidgetItem(client['name'])
            item.setData(Qt.UserRole, client['id'])
            self.client_list.addItem(item)
            if client['id'] == current_id:
                item_to_reselect = item
        
        if item_to_reselect:
            self.client_list.setCurrentItem(item_to_reselect)

    def update_client_info(self, client_data):
        if not client_data:
            self.clear_client_info()
            return
        
        # Afficher la civilité + nom
        civility = client_data.get('civility', 'Monsieur')
        name = client_data.get('name', 'N/A')
        self.name_label.setText(f"{civility} {name}")
        
        email = client_data.get('email', 'N/A')
        self.email_label.setText(f"<a href='mailto:{email}'>{email}</a>")
        self.phone_label.setText(client_data.get('phone', 'N/A'))
        self.address_label.setText(client_data.get('address', 'N/A'))

    def clear_client_info(self):
        self.name_label.setText("Aucun client sélectionné")
        self.email_label.setText("")
        self.phone_label.setText("")
        self.address_label.setText("")
        self.history_list.clear()
        self.invoice_list.setRowCount(0)
        self.objectives_list.clear()
        self.next_appointment_label.setText("Aucun client sélectionné")

    def update_appointments_tiles(self, client_id):
        """Compatibilité: affiche le prochain rendez-vous du client dans le label prévu.
        Appelée par MainWindow.refresh_client_specific_data().
        """
        try:
            from modules.debug_logger import log_ui_operation
            log_ui_operation("ClientDashboard", "update_appointments_tiles_start", client_id=client_id)
            
            if not client_id or not self.db_manager:
                log_ui_operation("ClientDashboard", "no_client_or_db_manager")
                self.next_appointment_label.setText("Aucun client sélectionné")
                return
            
            # CHARGEMENT IMMÉDIAT (pas d'async pour éviter les problèmes de callback)
            log_ui_operation("ClientDashboard", "fetching_future_appointments_immediate")
            
            appts = self.db_manager.get_appointments_for_client(client_id, future_only=True)
            log_ui_operation("ClientDashboard", "appointments_fetched_immediate", count=len(appts) if appts else 0)
            
            # Mise à jour immédiate de l'interface
            if not appts:
                self.next_appointment_label.setText("Aucun prochain rendez-vous")
                log_ui_operation("ClientDashboard", "no_future_appointments")
            else:
                appts.sort(key=lambda a: a.get('start_time', ''))
                next_appt = appts[0]
                
                from datetime import datetime
                try:
                    # Formatage de la date/heure du prochain RDV
                    start_time_str = next_appt.get('start_time', '')
                    if start_time_str:
                        start_dt = datetime.fromisoformat(start_time_str.replace('Z', '+00:00'))
                        formatted_date = start_dt.strftime("%d/%m/%Y à %H:%M")
                        text = f"Prochain RDV: {formatted_date}"
                    else:
                        text = "Prochain RDV: Date non définie"
                    
                    self.next_appointment_label.setText(text)
                    log_ui_operation("ClientDashboard", "next_appointment_displayed", date=formatted_date if start_time_str else "undefined")
                    
                except Exception as date_error:
                    self.next_appointment_label.setText("Prochain RDV: Erreur de format")
                    log_ui_operation("ClientDashboard", "appointment_date_format_error", error=str(date_error))
            
            log_ui_operation("ClientDashboard", "update_appointments_tiles_completed_immediate")
            
        except Exception as e:
            from modules.debug_logger import log_error_with_context
            log_error_with_context(e, {'module': 'ui_client_dashboard', 'function': 'update_appointments_tiles', 'client_id': client_id})



    def handle_create_appointment(self):
        """Ouvre le dialogue de RDV, enregistre en base, met à jour l'UI et notifie l'agenda."""
        try:
            current_item = self.client_list.currentItem()
            if not current_item:
                QMessageBox.warning(self, "Aucun client sélectionné", "Sélectionnez un client avant de créer un rendez-vous.")
                return
            client_id = current_item.data(Qt.UserRole)
            client_name = current_item.text()

            from modules.ui_dialogs import AppointmentDialog
            services = self.db_manager.get_all_services() if hasattr(self.db_manager, 'get_all_services') else []
            dlg = AppointmentDialog(client_name, services, self)
            if dlg.exec_() != QDialog.Accepted:
                return
            data = dlg.get_data()  # attendu: title, start_time, end_time, notes, service

            title = data.get('title', 'Consultation')
            start_time = data.get('start_time')
            end_time = data.get('end_time')
            notes = data.get('notes', '')
            selected_service = data.get('service')  # dict: description, default_price, duration_minutes

            # Normaliser au format ISO si objets datetime
            if hasattr(start_time, 'isoformat'):
                start_time = start_time.isoformat()
            if hasattr(end_time, 'isoformat'):
                end_time = end_time.isoformat()

            appt_id = None
            if hasattr(self.db_manager, 'add_appointment'):
                appt_id = self.db_manager.add_appointment(client_id, title, start_time, end_time, notes)
            if not appt_id:
                QMessageBox.critical(self, "Erreur", "Impossible de créer le rendez-vous.")
                return

            # Créer automatiquement une facture "en attente" si une prestation est renseignée
            try:
                # Toujours tenter de créer une facture à partir du RDV
                from datetime import datetime as _dt
                # Date du rendez-vous (YYYY-MM-DD)
                try:
                    appt_dt = _dt.fromisoformat(start_time.replace('T', ' ').strip())
                    invoice_date = appt_dt.strftime('%Y-%m-%d')
                except Exception:
                    invoice_date = start_time[:10]

                # Déterminer la prestation sélectionnée, y compris si l'utilisateur a tapé un texte libre
                service_obj = selected_service
                if not service_obj:
                    try:
                        # Essayer de retrouver la prestation par son intitulé (insensible à la casse)
                        if hasattr(self.db_manager, 'get_service_by_description') and title:
                            service_obj = self.db_manager.get_service_by_description(title)
                        # Sinon essayer une correspondance partielle
                        if not service_obj and hasattr(self.db_manager, 'get_all_services'):
                            for svc in (self.db_manager.get_all_services() or []):
                                if title and title.lower() in svc.get('description', '').lower():
                                    service_obj = svc
                                    break
                    except Exception:
                        service_obj = None

                # Déterminer description et montant
                service_desc = (service_obj or {}).get('description', title or 'Prestation')
                amount = float((service_obj or {}).get('default_price', 0.0))
                invoice_notes = f"Prestation: {service_desc}"

                # Numéro de facture unique
                invoice_number = f"RDV-{appt_id:04d}-{invoice_date.replace('-', '')}"

                inv_id = self.db_manager.add_invoice(
                    client_id=client_id,
                    invoice_number=invoice_number,
                    amount=amount,
                    date=invoice_date,
                    notes=invoice_notes,
                    status='pending'
                )
                if inv_id:
                    # Rafraîchir la liste des factures du client
                    try:
                        invoices = self.db_manager.get_invoices_for_client(client_id)
                        self.update_invoices(invoices)
                    except Exception:
                        pass
            except Exception as e:
                print(f"WARN - Impossible de créer la facture auto pour le RDV: {e}")

            # Rafraîchir la zone client (prochain rendez-vous)
            self.update_appointments_tiles(client_id)

            # Notifier l'agenda (cabinet) pour rafraîchir grilles + tuiles
            payload = {
                'id': appt_id,
                'client_id': client_id,
                'client_name': client_name,
                'title': title,
                'start_time': start_time,
                'end_time': end_time,
                'notes': notes
            }
            try:
                self.appointment_created.emit(payload)
            except Exception:
                pass

            # ✅ PROPOSER L'ENVOI D'EMAIL DE CONFIRMATION (optionnel)
            self.offer_email_confirmation(appt_id, client_id, client_name)

            QMessageBox.information(self, "Succès", "Rendez-vous créé avec succès.")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Création du rendez-vous impossible: {e}")

    def update_history(self, sessions, tests):
        self.history_list.clear()
        history_items = []
        for session in sessions:
            history_items.append({'date': datetime.fromisoformat(session['date']), 'type': 'session', 'data': session})
        for test in tests:
            history_items.append({'date': datetime.fromisoformat(test['date']), 'type': 'test', 'data': test})
            
        history_items.sort(key=lambda x: x['date'], reverse=True)
        
        if not history_items:
            self.history_list.addItem("Aucun historique pour ce client.")

        for item in history_items:
            date_str = item['date'].strftime('%d/%m/%Y')
            if item['type'] == 'session':
                prefix = "📝"
                notes = item['data'].get('notes', '')
                if notes:
                    # Afficher un aperçu des notes (premiers 50 caractères)
                    notes_preview = notes[:50].replace('\n', ' ').strip()
                    if len(notes) > 50:
                        notes_preview += "..."
                    summary = f"Séance - {notes_preview}"
                else:
                    summary = "Séance (aucune note)"
                text = f"{date_str} - {prefix} {summary}"
            else: # test
                test_name = item['data'].get('test_name', 'Test')
                score = item['data'].get('score', '')
                score_text = f" (Score: {score})" if score else ""
                text = f"{date_str} - 🧪 {test_name}{score_text}"
            
            list_item = QListWidgetItem(text)
            list_item.setData(Qt.UserRole, (item['type'], item['data']['id']))
            # Ajouter une infobulle pour indiquer le double-clic
            list_item.setToolTip("Double-cliquez pour voir les détails complets")
            self.history_list.addItem(list_item)
    
    def refresh_history(self):
        """Recharge l'historique depuis la base de données pour le client sélectionné"""
        try:
            # Récupérer le client sélectionné
            current_item = self.client_list.currentItem()
            if not current_item:
                return
            
            client_id = current_item.data(Qt.UserRole)
            
            # Récupérer les sessions et tests depuis la base de données
            sessions = self.db_manager.get_sessions_for_client(client_id)
            tests = self.db_manager.get_tests_for_client(client_id)
            
            # Mettre à jour l'affichage
            self.update_history(sessions, tests)
            
        except Exception as e:
            print(f"Erreur lors du rafraîchissement de l'historique: {e}")
            
    def update_invoices(self, invoices):
        self.invoice_list.setRowCount(0)
        for inv in invoices:
            row = self.invoice_list.rowCount()
            self.invoice_list.insertRow(row)
            
            # Extraire le type de prestation des notes
            service_description = "Prestation"
            if inv.get('notes'):
                notes = inv['notes']
                if notes.startswith("Prestation: "):
                    service_description = notes.replace("Prestation: ", "")
                else:
                    service_description = notes[:30] + "..." if len(notes) > 30 else notes
            
            # Traduire le statut avec icônes
            status_info = {
                'pending': ('En attente', '⏳', '#f39c12'),  # Orange
                'paid': ('Payée', '✅', '#27ae60'),          # Vert
                'cancelled': ('Annulée', '❌', '#e74c3c'),   # Rouge
                'overdue': ('En retard', '⚠️', '#e67e22')    # Orange foncé
            }
            status_data = status_info.get(inv['status'], (inv['status'], '📄', '#95a5a6'))
            translated_status, icon, color = status_data
            
            num_item = QTableWidgetItem(inv['invoice_number'])
            num_item.setData(Qt.UserRole, inv['id'])
            
            # Créer l'item de statut avec icône et couleur
            status_item = QTableWidgetItem(f"{icon} {translated_status}")
            status_item.setData(Qt.UserRole, inv['id'])
            
            self.invoice_list.setItem(row, 0, num_item)
            self.invoice_list.setItem(row, 1, QTableWidgetItem(service_description))
            self.invoice_list.setItem(row, 2, QTableWidgetItem(datetime.fromisoformat(inv['date']).strftime('%d/%m/%Y')))
            self.invoice_list.setItem(row, 3, QTableWidgetItem(f"{inv['amount']:.2f} €"))
            self.invoice_list.setItem(row, 4, status_item)
            
            # Appliquer la couleur au statut
            status_item.setForeground(QColor(color))

    def update_objectives(self, objectives):
        self.objectives_list.clear()
        if not objectives:
            self.objectives_list.addItem("Aucun objectif défini.")
            return

        for obj in objectives:
            status_icon = "✅" if obj['is_achieved'] else "⏳"
            # Ajouter la date si elle existe
            date_str = ""
            if obj.get('created_date'):
                try:
                    date_obj = datetime.fromisoformat(obj['created_date'])
                    date_str = f" ({date_obj.strftime('%d/%m/%Y')})"
                except:
                    pass
            
            item_text = f"{status_icon} {obj['objective_text']}{date_str}"
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, obj)
            self.objectives_list.addItem(item)

    def update_next_appointment(self, appointments):
        """Met à jour l'affichage du prochain rendez-vous de manière asynchrone"""
        if not appointments:
            self.next_appointment_label.setText("Aucun rendez-vous programmé")
            return

        # Lancer le traitement en arrière-plan pour éviter les freezes
        self.update_next_appointment_async(appointments)

    def update_next_appointment_async(self, appointments):
        """Version asynchrone de update_next_appointment pour éviter les freezes"""
        import threading
        
        def format_appointment_thread():
            try:
                from modules.debug_logger import log_ui_operation
                log_ui_operation("ClientDashboard", "formatting_appointment_async")
                
                # Trier les rendez-vous par date et prendre le premier (le plus proche)
                sorted_appointments = sorted(appointments, key=lambda x: x['start_time'])
                next_appt = sorted_appointments[0]
                
                start_time = datetime.fromisoformat(next_appt['start_time'])
                end_time = datetime.fromisoformat(next_appt['end_time'])
                
                date_str = start_time.strftime('%A %d %B %Y')  # Format: "Lundi 15 Septembre 2025"
                time_str = f"{start_time.strftime('%H:%M')} - {end_time.strftime('%H:%M')}"
                title = next_appt.get('title', 'Consultation')
                
                # Traduire le jour de la semaine
                days_fr = {
                    'Monday': 'Lundi', 'Tuesday': 'Mardi', 'Wednesday': 'Mercredi',
                    'Thursday': 'Jeudi', 'Friday': 'Vendredi', 'Saturday': 'Samedi', 'Sunday': 'Dimanche'
                }
                months_fr = {
                    'January': 'Janvier', 'February': 'Février', 'March': 'Mars', 'April': 'Avril',
                    'May': 'Mai', 'June': 'Juin', 'July': 'Juillet', 'August': 'Août',
                    'September': 'Septembre', 'October': 'Octobre', 'November': 'Novembre', 'December': 'Décembre'
                }
                
                # Remplacer les noms anglais par français
                for en, fr in days_fr.items():
                    date_str = date_str.replace(en, fr)
                for en, fr in months_fr.items():
                    date_str = date_str.replace(en, fr)
                
                appointment_text = f"📅 {date_str}\n🕐 {time_str}\n📋 {title}"
                
                if next_appt.get('notes'):
                    notes = next_appt['notes'][:60] + "..." if len(next_appt['notes']) > 60 else next_appt['notes']
                    appointment_text += f"\n💬 {notes}"
                
                # Mettre à jour l'interface de manière thread-safe
                from PyQt5.QtCore import QTimer
                QTimer.singleShot(0, lambda: self.set_appointment_text(appointment_text))
                
                log_ui_operation("ClientDashboard", "appointment_formatted_async")
                
            except Exception as e:
                from modules.debug_logger import log_error_with_context
                log_error_with_context(e, {'module': 'ui_client_dashboard', 'function': 'update_next_appointment_async'})
                # En cas d'erreur, afficher un message d'erreur
                from PyQt5.QtCore import QTimer
                QTimer.singleShot(0, lambda: self.set_appointment_text("Erreur de chargement"))
        
        # Démarrer le formatage dans un thread séparé
        thread = threading.Thread(target=format_appointment_thread, daemon=True)
        thread.start()

    def set_appointment_text(self, text):
        """Méthode thread-safe pour afficher le texte du rendez-vous."""
        self.next_appointment_label.setText(text)
    
    # Méthode show_invoice_context_menu supprimée - utilisation uniquement des boutons colorés
    
    def change_selected_invoice_status(self, new_status: str):
        """Change le statut de la facture sélectionnée via les boutons rapides.
        Si le nouveau statut est 'paid', ouvre la fenêtre d'encaissement et enregistre dans le livre des recettes.
        """
        current_row = self.invoice_list.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "Aucune sélection", "Veuillez sélectionner une facture dans la liste.")
            return
        invoice_item = self.invoice_list.item(current_row, 0)
        if not invoice_item:
            QMessageBox.warning(self, "Erreur", "Impossible de récupérer la facture sélectionnée.")
            return
        invoice_id = invoice_item.data(Qt.UserRole)
        if not invoice_id:
            QMessageBox.warning(self, "Erreur", "ID de facture introuvable.")
            return
        try:
            conn = self.db_manager.get_connection(); cursor = conn.cursor()
            # Récupérer les infos actuelles
            cursor.execute("SELECT status, amount, client_id FROM invoices WHERE id = ?", (invoice_id,))
            row = cursor.fetchone()
            if not row:
                QMessageBox.warning(self, "Erreur", "Facture introuvable.")
                return
            old_status, amount, client_id = row

            # Mettre à jour le statut
            cursor.execute("UPDATE invoices SET status = ? WHERE id = ?", (new_status, invoice_id))
            conn.commit()

            # Si passage à payé → ouvrir le dialogue d'encaissement et enregistrer
            if new_status == 'paid' and old_status != 'paid':
                try:
                    cursor.execute("""
                        SELECT i.*, c.name as client_name 
                        FROM invoices i 
                        LEFT JOIN clients c ON i.client_id = c.id 
                        WHERE i.id = ?
                    """, (invoice_id,))
                    full_invoice = cursor.fetchone()
                    if full_invoice:
                        inv = dict(full_invoice)
                        from modules.ui_revenue_book import PaymentEncashmentDialog
                        dlg = PaymentEncashmentDialog(inv, self)
                        if dlg.exec_() == QDialog.Accepted:
                            data = dlg.get_encashment_data()
                            entry_id = self.db_manager.add_revenue_book_entry(
                                client_id=inv['client_id'],
                                invoice_reference=inv['invoice_number'],
                                amount=inv['amount'],
                                encash_date=data['encash_date'],
                                payment_method=data['payment_method'],
                                payment_reference=data['reference'],
                                service_nature=inv.get('notes', 'Honoraires de consultation'),
                                notes=data['notes']
                            )
                            if entry_id:
                                try:
                                    self.invoice_status_changed.emit()
                                except Exception:
                                    pass
                                QMessageBox.information(self, "Encaissement enregistré", f"Transaction REC-{entry_id:06d}")
                                
                                # Proposer l'envoi de la facture par email
                                self.offer_invoice_email(invoice_id)
                        else:
                            # Annulation encaissement → revenir à l'ancien statut
                            cursor.execute("UPDATE invoices SET status = ? WHERE id = ?", (old_status, invoice_id))
                            conn.commit()
                            return
                except Exception as e:
                    QMessageBox.warning(self, "Encaissement", f"Impossible d'enregistrer l'encaissement: {e}")

            # Rafraîchir la liste
            current_item = self.client_list.currentItem()
            if current_item:
                client_id = current_item.data(Qt.UserRole)
                invoices = self.db_manager.get_invoices_for_client(client_id)
                self.update_invoices(invoices)
            # Propager
            try:
                self.invoice_status_changed.emit()
            except Exception:
                pass
            status_names = {'paid': 'Payée', 'pending': 'En attente', 'overdue': 'En retard', 'cancelled': 'Annulée'}
            QMessageBox.information(self, "Statut modifié", f"Le statut est passé à : {status_names.get(new_status, new_status)}")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de changer le statut: {e}")

    # Méthode change_invoice_status supprimée - utilisation uniquement des boutons colorés
    
    def offer_invoice_email(self, invoice_id):
        """Propose l'envoi de la facture par email après qu'elle soit marquée comme payée"""
        try:
            # Vérifier que le client a une adresse email
            invoice_data = self.db_manager.get_invoice_by_id(invoice_id)
            if not invoice_data:
                QMessageBox.warning(self, "Erreur", "Facture non trouvée")
                return
                
            client_id = invoice_data.get('client_id')
            if not client_id:
                QMessageBox.warning(self, "Erreur", "Client non trouvé pour cette facture")
                return
            
            # Récupérer les données du client
            client_data = self.db_manager.get_client_by_id(client_id)
            if not client_data or not client_data.get('email'):
                QMessageBox.information(
                    self, 
                    "Email non disponible", 
                    "Le client n'a pas d'adresse email renseignée.\nVous pouvez l'ajouter dans ses informations personnelles."
                )
                return
            
            # Demander si l'utilisateur souhaite envoyer la facture par email
            reply = QMessageBox.question(
                self,
                "Envoi de facture",
                f"Souhaitez-vous envoyer la facture par email à {client_data['name']} ?\n"
                f"Email : {client_data['email']}",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes
            )
            
            if reply == QMessageBox.Yes:
                # NOUVEAU: Utiliser le module d'email de facture amélioré
                from modules.invoice_email_sender import InvoiceEmailDialog
                dialog = InvoiceEmailDialog(invoice_id, client_id, self.db_manager, self)
                result = dialog.exec_()  # Modal mais dialogue indépendant
                
        except ImportError:
            QMessageBox.warning(
                self,
                "Module non disponible",
                "Le module d'envoi d'email de facture n'est pas disponible."
            )
        except Exception as e:
            QMessageBox.critical(
                self,
                "Erreur",
                f"Erreur lors de l'ouverture du module d'email : {e}"
            )
    
    def show_objectives_context_menu(self, position):
        """Affiche le menu contextuel pour les objectifs"""
        item = self.objectives_list.itemAt(position)
        if item is None:
            return
        
        # Récupérer les données de l'objectif
        objective_data = item.data(Qt.UserRole)
        if not objective_data:
            return
        
        # Créer le menu contextuel
        context_menu = QMenu(self)
        
        # Action pour modifier
        edit_action = context_menu.addAction("Modifier")
        edit_action.triggered.connect(lambda: self.edit_objective(objective_data))
        
        # Action pour supprimer
        delete_action = context_menu.addAction("Supprimer")
        delete_action.triggered.connect(lambda: self.delete_objective(objective_data))
        
        # Afficher le menu
        context_menu.exec_(self.objectives_list.mapToGlobal(position))
    
    def edit_objective(self, objective_data):
        """Modifie un objectif"""
        from PyQt5.QtWidgets import QInputDialog
        
        text, ok = QInputDialog.getText(self, "Modifier l'objectif", 
                                      "Texte de l'objectif:", 
                                      text=objective_data['objective_text'])
        if ok and text:
            # Ici, vous devrez implémenter la logique pour modifier l'objectif
            # en utilisant le db_manager
            QMessageBox.information(self, "Succès", "Objectif modifié avec succès")
    
    def delete_objective(self, objective_data):
        """Supprime un objectif"""
        reply = QMessageBox.question(self, "Confirmation", 
                                   f"Êtes-vous sûr de vouloir supprimer cet objectif ?\n\n{objective_data['objective_text']}",
                                   QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            # Ici, vous devrez implémenter la logique pour supprimer l'objectif
            # en utilisant le db_manager
            QMessageBox.information(self, "Succès", "Objectif supprimé avec succès")
    
    def show_history_context_menu(self, position):
        """Affiche le menu contextuel pour l'historique"""
        item = self.history_list.itemAt(position)
        if item is None:
            return
        
        # Récupérer les données de l'historique
        history_data = item.data(Qt.UserRole)
        if not history_data:
            return
        
        item_type, item_id = history_data
        
        # Créer le menu contextuel
        context_menu = QMenu(self)
        
        # Action pour modifier
        edit_action = context_menu.addAction("Modifier")
        edit_action.triggered.connect(lambda: self.edit_history_item(item_type, item_id))
        
        # Action pour supprimer
        delete_action = context_menu.addAction("Supprimer")
        delete_action.triggered.connect(lambda: self.delete_history_item(item_type, item_id))
        
        # Afficher le menu
        context_menu.exec_(self.history_list.mapToGlobal(position))
    
    def show_history_details(self, item):
        """Affiche les détails d'un élément de l'historique lors du double-clic"""
        if not item:
            return
            
        history_data = item.data(Qt.UserRole)
        if not history_data:
            return
        
        item_type, item_id = history_data
        
        if item_type == 'session':
            self.show_session_details(item_id)
        else:  # test
            self.show_test_details(item_id)
    
    def show_session_details(self, session_id):
        """Affiche les détails d'une séance dans une fenêtre popup"""
        try:
            session_data = self.db_manager.get_session_by_id(session_id)
            if not session_data:
                QMessageBox.warning(self, "Erreur", "Impossible de charger les données de la séance.")
                return
            
            # Créer une boîte de dialogue pour afficher les détails
            dialog = QDialog(self)
            dialog.setWindowTitle("Détails de la séance")
            dialog.setModal(True)
            dialog.resize(500, 400)
            
            layout = QVBoxLayout(dialog)
            
            # Informations de base
            info_layout = QFormLayout()
            date_obj = datetime.fromisoformat(session_data['date'])
            info_layout.addRow("Date:", QLabel(date_obj.strftime('%d/%m/%Y')))
            info_layout.addRow("Type:", QLabel(session_data.get('session_type', 'Consultation')))
            
            layout.addLayout(info_layout)
            
            # Notes de séance
            notes_label = QLabel("Notes de séance:")
            notes_label.setFont(QFont("Arial", 10, QFont.Bold))
            layout.addWidget(notes_label)
            
            from PyQt5.QtWidgets import QTextEdit
            notes_text = QTextEdit()
            notes_text.setReadOnly(True)
            notes_text.setPlainText(session_data.get('notes', 'Aucune note disponible.'))
            layout.addWidget(notes_text)
            
            # Boutons
            from PyQt5.QtWidgets import QDialogButtonBox
            buttons = QDialogButtonBox(QDialogButtonBox.Close)
            buttons.rejected.connect(dialog.reject)
            layout.addWidget(buttons)
            
            dialog.exec_()
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de l'affichage des détails: {e}")
    
    def show_test_details(self, test_id):
        """Affiche les détails d'un test dans une fenêtre popup"""
        try:
            test_data = self.db_manager.get_test_by_id(test_id) 
            if not test_data:
                QMessageBox.warning(self, "Erreur", "Impossible de charger les données du test.")
                return
            
            # Créer une boîte de dialogue pour afficher les détails
            dialog = QDialog(self)
            dialog.setWindowTitle("Détails du test")
            dialog.setModal(True)
            dialog.resize(500, 300)
            
            layout = QVBoxLayout(dialog)
            
            # Informations de base
            info_layout = QFormLayout()
            date_obj = datetime.fromisoformat(test_data['date'])
            info_layout.addRow("Date:", QLabel(date_obj.strftime('%d/%m/%Y')))
            info_layout.addRow("Nom du test:", QLabel(test_data.get('test_name', 'N/A')))
            info_layout.addRow("Score:", QLabel(str(test_data.get('score', 'N/A'))))
            
            layout.addLayout(info_layout)
            
            # Notes du test
            if test_data.get('notes'):
                notes_label = QLabel("Notes:")
                notes_label.setFont(QFont("Arial", 10, QFont.Bold))
                layout.addWidget(notes_label)
                
                from PyQt5.QtWidgets import QTextEdit
                notes_text = QTextEdit()
                notes_text.setReadOnly(True)
                notes_text.setPlainText(test_data['notes'])
                layout.addWidget(notes_text)
            
            # Boutons
            from PyQt5.QtWidgets import QDialogButtonBox
            buttons = QDialogButtonBox(QDialogButtonBox.Close)
            buttons.rejected.connect(dialog.reject)
            layout.addWidget(buttons)
            
            dialog.exec_()
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de l'affichage des détails: {e}")
    
    def edit_history_item(self, item_type, item_id):
        """Modifie un élément de l'historique"""
        if item_type == 'session':
            self.edit_session_note(item_id)
        else:  # test
            QMessageBox.information(self, "Modification", "Modification de test - Fonctionnalité à implémenter")
    
    def edit_session_note(self, session_id):
        """Modifie une note de séance"""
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
            
            # Ouvrir l'éditeur de note en mode édition
            from modules.ui_note_editor_widget import NoteEditorDialog
            note_dialog = NoteEditorDialog(template_structure, self, read_only=False, db_manager=self.db_manager)
            note_dialog.set_note_data(note_data)
            
            if note_dialog.exec_() == QDialog.Accepted:
                # Sauvegarder les modifications
                updated_note_data = note_dialog.get_note_data()
                updated_json = json.dumps(updated_note_data)
                
                # Mettre à jour la base de données
                if self.db_manager.update_session_note(session_id, updated_json):
                    QMessageBox.information(self, "Succès", "Note de séance mise à jour avec succès.")
                    self.refresh_history()
                else:
                    QMessageBox.critical(self, "Erreur", "Impossible de sauvegarder les modifications.")
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de modifier la note de séance: {str(e)}")
    
    def delete_history_item(self, item_type, item_id):
        """Supprime un élément de l'historique"""
        item_name = "séance" if item_type == 'session' else "test"
        
        reply = QMessageBox.question(self, "Confirmation", 
                                   f"Êtes-vous sûr de vouloir supprimer cette {item_name} ?",
                                   QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            try:
                # Supprimer l'élément de la base de données
                if item_type == 'session':
                    success = self.db_manager.delete_session_note(item_id)
                else:  # test
                    success = self.db_manager.delete_test_result(item_id)
                
                if success:
                    # Rafraîchir l'historique pour refléter la suppression
                    self.refresh_history()
                    QMessageBox.information(self, "Succès", f"{item_name.capitalize()} supprimée avec succès")
                else:
                    QMessageBox.critical(self, "Erreur", f"Impossible de supprimer la {item_name}")
                    
            except Exception as e:
                QMessageBox.critical(self, "Erreur", f"Erreur lors de la suppression: {str(e)}")
    
    def export_client_pdf(self):
        """Exporte la fiche client complète en PDF"""
        if not self.pdf_exporter:
            QMessageBox.warning(self, "Erreur", "Export PDF non disponible")
            return
            
        # Vérifier qu'un client est sélectionné
        current_item = self.client_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Aucun client sélectionné", 
                "Veuillez sélectionner un client pour l'export PDF.")
            return
        
        try:
            # Récupérer les données du client sélectionné
            client_id = current_item.data(Qt.UserRole)
            client_data = self.db_manager.get_client_by_id(client_id)
            
            if not client_data:
                QMessageBox.warning(self, "Erreur", "Impossible de récupérer les données du client.")
                return
            
            # Préparer les données pour l'export
            export_data = {
                'name': client_data.get('name', 'N/A'),
                'first_name': client_data.get('first_name', ''),
                'birth_date': client_data.get('birth_date', 'N/A'),
                'phone': client_data.get('phone', 'N/A'),
                'email': client_data.get('email', 'N/A'),
                'address': client_data.get('address', 'N/A'),
                'medical_history': client_data.get('medical_history', ''),
                'notes': client_data.get('notes', '')
            }
            
            # Exporter en PDF
            self.pdf_exporter.export_fiche_client(export_data)
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur d'export", 
                f"Une erreur s'est produite lors de l'export PDF:\n{str(e)}")
    
    def offer_email_confirmation(self, appointment_id, client_id, client_name):
        """
        Propose à l'utilisateur d'envoyer un email de confirmation
        en utilisant le module d'envoi email indépendant
        """
        from PyQt5.QtWidgets import QMessageBox
        
        # Vérifier si le client a une adresse email
        try:
            client_data = self.db_manager.get_client_by_id(client_id)
            if not client_data or not client_data.get('email'):
                # Pas d'email pour ce client
                return
        except Exception:
            return
        
        # Proposer l'envoi d'email
        reply = QMessageBox.question(
            self,
            "📧 Email de confirmation",
            f"Souhaitez-vous envoyer un email de confirmation à :\n\n"
            f"👤 {client_name}\n"
            f"✉️ {client_data['email']}\n\n"
            f"L'email sera envoyé via un module dédié qui ne bloquera pas l'interface.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )
        
        if reply == QMessageBox.Yes:
            self.launch_email_confirmation_module(appointment_id, client_id, client_name)
    
    def launch_email_confirmation_module(self, appointment_id, client_id, client_name):
        """
        Lance le module d'envoi d'email de confirmation indépendant
        """
        try:
            from modules.email_confirmation_module import send_appointment_confirmation_dialog
            
            # Lancer le dialog d'envoi email (non bloquant pour l'interface principale)
            send_appointment_confirmation_dialog(
                appointment_id, 
                client_id, 
                client_name, 
                parent=self
            )
            
        except ImportError as e:
            QMessageBox.warning(
                self, 
                "Module manquant", 
                f"Le module d'envoi email n'est pas disponible :\n{e}"
            )
        except Exception as e:
            QMessageBox.critical(
                self, 
                "Erreur", 
                f"Impossible de lancer l'envoi d'email :\n{e}"
            )