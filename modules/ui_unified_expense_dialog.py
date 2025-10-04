# Fichier : modules/ui_unified_expense_dialog.py
from PyQt5.QtWidgets import (QWidget, QDialog, QVBoxLayout, QHBoxLayout, QGroupBox, QFormLayout,
                             QPushButton, QLineEdit, QTextEdit, QComboBox, QDoubleSpinBox,
                             QCheckBox, QListWidget, QListWidgetItem, QMessageBox, QSplitter,
                             QLabel, QFrame, QTabWidget, QTableWidget, QTableWidgetItem,
                             QHeaderView, QDateEdit, QSpinBox, QProgressBar)
from PyQt5.QtCore import Qt, pyqtSignal, QDate, QTimer, QDateTime
from PyQt5.QtGui import QFont, QIcon, QColor
import logging
from datetime import datetime, timedelta, date

class UnifiedExpenseDialog(QDialog):
    """Dialogue unifié pour gérer les dépenses et leurs modèles avec récurrence"""
    
    expense_saved = pyqtSignal(dict)  # Signal émis quand une dépense est sauvegardée
    
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.setWindowTitle("Gestion des Dépenses et Modèles")
        self.setModal(True)
        self.resize(900, 700)
        self.init_ui()
        self.load_templates()
        self.setup_recurring_timer()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Titre principal
        title_label = QLabel("💰 Gestion Unifiée des Dépenses et Modèles")
        title_label.setFont(QFont("Arial", 14, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #2c3e50; padding: 10px; background-color: #ecf0f1; border-radius: 5px;")
        layout.addWidget(title_label)
        
        # Widget à onglets
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabPosition(QTabWidget.North)
        
        # Onglet 1: Ajouter Dépense
        self.create_add_expense_tab()
        
        # Onglet 2: Gérer Modèles
        self.create_manage_templates_tab()
        
        # Onglet 3: Dépenses Récurrentes
        self.create_recurring_expenses_tab()
        
        layout.addWidget(self.tab_widget)
        
        # Boutons de fermeture
        button_layout = QHBoxLayout()
        self.close_btn = QPushButton("❌ Fermer")
        self.close_btn.clicked.connect(self.reject)
        button_layout.addStretch()
        button_layout.addWidget(self.close_btn)
        layout.addLayout(button_layout)

    def create_add_expense_tab(self):
        """Crée l'onglet pour ajouter une dépense"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Section sélection de modèle
        model_group = QGroupBox("🎯 Sélection du Modèle")
        model_layout = QHBoxLayout(model_group)
        
        self.template_combo = QComboBox()
        self.template_combo.setToolTip("Sélectionnez un modèle ou créez une nouvelle dépense")
        self.template_combo.currentTextChanged.connect(self.on_template_changed)
        model_layout.addWidget(QLabel("Modèle:"))
        model_layout.addWidget(self.template_combo)
        
        self.manage_templates_btn = QPushButton("📋 Gérer Modèles")
        self.manage_templates_btn.setToolTip("Ouvrir la gestion des modèles")
        self.manage_templates_btn.clicked.connect(self.open_manage_templates)
        model_layout.addWidget(self.manage_templates_btn)
        
        layout.addWidget(model_group)
        
        # Section informations de la dépense
        expense_group = QGroupBox("📝 Informations de la Dépense")
        expense_layout = QFormLayout(expense_group)
        
        self.description_edit = QTextEdit()
        self.description_edit.setMaximumHeight(80)
        self.description_edit.setPlaceholderText("Description de la dépense")
        expense_layout.addRow("Description *:", self.description_edit)
        
        amount_layout = QHBoxLayout()
        self.amount_spin = QDoubleSpinBox()
        self.amount_spin.setRange(0.0, 999999.99)
        self.amount_spin.setDecimals(2)
        self.amount_spin.setSuffix(" €")
        amount_layout.addWidget(self.amount_spin)
        amount_layout.addStretch()
        expense_layout.addRow("Montant *:", amount_layout)
        
        self.category_combo = QComboBox()
        self.category_combo.setEditable(True)
        self.category_combo.addItems([
            "Loyer", "Énergie", "Assurance", "Formation", "Matériel",
            "Marketing", "Prestations", "Transport", "Communication", "Autre"
        ])
        expense_layout.addRow("Catégorie *:", self.category_combo)
        
        self.date_edit = QDateEdit()
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        expense_layout.addRow("Date *:", self.date_edit)
        
        # Section récurrence
        recurring_group = QGroupBox("🔄 Options de Récurrence")
        recurring_layout = QFormLayout(recurring_group)
        
        self.is_recurring_check = QCheckBox("Créer une dépense récurrente")
        self.is_recurring_check.setToolTip("Cocher pour programmer des dépenses automatiques")
        recurring_layout.addRow(self.is_recurring_check)
        
        frequency_layout = QHBoxLayout()
        self.frequency_combo = QComboBox()
        self.frequency_combo.addItems([
            "weekly", "monthly", "quarterly", "yearly"
        ])
        self.frequency_combo.setEnabled(False)
        frequency_layout.addWidget(QLabel("Fréquence:"))
        frequency_layout.addWidget(self.frequency_combo)
        
        self.recurring_count_spin = QSpinBox()
        self.recurring_count_spin.setRange(1, 100)
        self.recurring_count_spin.setValue(12)
        self.recurring_count_spin.setEnabled(False)
        frequency_layout.addWidget(QLabel("Nombre d'occurrences:"))
        frequency_layout.addWidget(self.recurring_count_spin)
        
        recurring_layout.addRow(frequency_layout)
        
        # Connecter le changement de récurrence
        self.is_recurring_check.toggled.connect(self.on_recurring_changed)
        
        layout.addWidget(expense_group)
        layout.addWidget(recurring_group)
        
        # Bouton de sauvegarde
        save_layout = QHBoxLayout()
        self.save_btn = QPushButton("💾 Enregistrer Dépense")
        self.save_btn.setStyleSheet("font-size: 14px; padding: 10px; background-color: #27ae60; color: white;")
        self.save_btn.clicked.connect(self.save_expense)
        save_layout.addStretch()
        save_layout.addWidget(self.save_btn)
        layout.addLayout(save_layout)
        
        self.tab_widget.addTab(tab, "💰 Ajouter Dépense")

    def create_manage_templates_tab(self):
        """Crée l'onglet pour gérer les modèles"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Boutons d'action
        action_layout = QHBoxLayout()
        self.new_template_btn = QPushButton("➕ Nouveau Modèle")
        self.new_template_btn.setStyleSheet("background-color: #3498db; color: white; padding: 8px;")
        self.new_template_btn.clicked.connect(self.create_new_template)
        action_layout.addWidget(self.new_template_btn)
        
        self.edit_template_btn = QPushButton("✏️ Modifier")
        self.edit_template_btn.setEnabled(False)
        self.edit_template_btn.clicked.connect(self.edit_template)
        action_layout.addWidget(self.edit_template_btn)
        
        self.delete_template_btn = QPushButton("🗑️ Supprimer")
        self.delete_template_btn.setEnabled(False)
        self.delete_template_btn.clicked.connect(self.delete_template)
        action_layout.addWidget(self.delete_template_btn)
        
        action_layout.addStretch()
        layout.addLayout(action_layout)
        
        # Liste des modèles
        self.templates_list = QListWidget()
        self.templates_list.setToolTip("Liste des modèles de charges")
        self.templates_list.itemSelectionChanged.connect(self.on_template_selection_changed)
        self.templates_list.itemDoubleClicked.connect(self.edit_template)
        layout.addWidget(self.templates_list)
        
        # Informations du modèle sélectionné
        info_group = QGroupBox("📋 Détails du Modèle Sélectionné")
        info_layout = QFormLayout(info_group)
        
        self.template_name_label = QLabel("")
        self.template_description_label = QLabel("")
        self.template_amount_label = QLabel("")
        self.template_category_label = QLabel("")
        self.template_recurring_label = QLabel("")
        
        info_layout.addRow("Nom:", self.template_name_label)
        info_layout.addRow("Description:", self.template_description_label)
        info_layout.addRow("Montant:", self.template_amount_label)
        info_layout.addRow("Catégorie:", self.template_category_label)
        info_layout.addRow("Récurrent:", self.template_recurring_label)
        
        layout.addWidget(info_group)
        
        self.tab_widget.addTab(tab, "📋 Gérer Modèles")

    def create_recurring_expenses_tab(self):
        """Crée l'onglet pour gérer les dépenses récurrentes"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Informations sur les dépenses récurrentes
        info_label = QLabel("🔄 Gestion des Dépenses Récurrentes Automatiques")
        info_label.setFont(QFont("Arial", 12, QFont.Bold))
        info_label.setStyleSheet("color: #8e44ad; padding: 10px;")
        layout.addWidget(info_label)
        
        # Table des dépenses récurrentes
        self.recurring_table = QTableWidget()
        self.recurring_table.setColumnCount(6)
        self.recurring_table.setHorizontalHeaderLabels([
            "Description", "Montant", "Catégorie", "Fréquence", "Prochaine", "Actions"
        ])
        self.recurring_table.horizontalHeader().setStretchLastSection(True)
        self.recurring_table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.recurring_table)
        
        # Boutons d'action pour les récurrentes
        recurring_action_layout = QHBoxLayout()
        self.refresh_recurring_btn = QPushButton("🔄 Actualiser")
        self.refresh_recurring_btn.clicked.connect(self.load_recurring_expenses)
        recurring_action_layout.addWidget(self.refresh_recurring_btn)
        
        self.process_recurring_btn = QPushButton("⚡ Traiter les Dépenses Récurrentes")
        self.process_recurring_btn.setStyleSheet("background-color: #e67e22; color: white; padding: 8px;")
        self.process_recurring_btn.clicked.connect(self.process_recurring_expenses)
        recurring_action_layout.addWidget(self.process_recurring_btn)
        
        recurring_action_layout.addStretch()
        layout.addLayout(recurring_action_layout)
        
        # Statut du traitement
        self.processing_status = QLabel("✅ Prêt à traiter les dépenses récurrentes")
        self.processing_status.setStyleSheet("color: #27ae60; padding: 5px;")
        layout.addWidget(self.processing_status)
        
        self.tab_widget.addTab(tab, "🔄 Dépenses Récurrentes")

    def setup_recurring_timer(self):
        """Configure le timer pour le traitement automatique des dépenses récurrentes"""
        self.recurring_timer = QTimer()
        self.recurring_timer.timeout.connect(self.auto_process_recurring_expenses)
        # Vérifier chaque jour à 8h00
        self.recurring_timer.start(24 * 60 * 60 * 1000)  # 24 heures

    def load_templates(self):
        """Charge la liste des modèles"""
        self.template_combo.clear()
        self.template_combo.addItem("➕ Nouvelle dépense (sans modèle)", None)
        
        templates = self.db_manager.get_expense_templates()
        for template in templates:
            display_text = f"{template['name']} - {template['amount']:.2f} €"
            self.template_combo.addItem(display_text, template)
        
        # Charger aussi dans la liste des modèles
        self.load_templates_list()

    def load_templates_list(self):
        """Charge la liste des modèles dans l'onglet gestion"""
        self.templates_list.clear()
        templates = self.db_manager.get_expense_templates()

        for template in templates:
            item = QListWidgetItem()
            
            name = template['name']
            amount = f"{template['amount']:.2f} €"
            category = template['category']
            recurring = "🔄" if template['is_recurring'] else "📅"
            default = "⭐" if template['is_default'] else ""
            
            item_text = f"{default} {recurring} {name} - {amount} ({category})"
            item.setText(item_text)
            
            if template['is_default']:
                item.setBackground(QColor(230, 230, 230))
            
            item.setData(Qt.UserRole, template)
            self.templates_list.addItem(item)

    def on_template_changed(self):
        """Appelé quand le modèle sélectionné change"""
        template = self.template_combo.currentData()
        if template:
            description = template['description'] if template['description'] else ''
            self.description_edit.setPlainText(description)
            self.amount_spin.setValue(template['amount'] or 0.0)
            
            category = template['category'] if template['category'] else ''
            index = self.category_combo.findText(category)
            if index >= 0:
                self.category_combo.setCurrentIndex(index)
            else:
                self.category_combo.setCurrentText(category)

    def on_recurring_changed(self, checked):
        """Appelé quand l'option de récurrence change"""
        self.frequency_combo.setEnabled(checked)
        self.recurring_count_spin.setEnabled(checked)

    def on_template_selection_changed(self):
        """Appelé quand la sélection de modèle change"""
        current_item = self.templates_list.currentItem()
        has_selection = current_item is not None
        
        self.edit_template_btn.setEnabled(has_selection)
        self.delete_template_btn.setEnabled(has_selection and not (current_item.data(Qt.UserRole)['is_default'] or False))
        
        if current_item:
            template = current_item.data(Qt.UserRole)
            self.update_template_info_display(template)
        else:
            self.clear_template_info_display()

    def update_template_info_display(self, template):
        """Met à jour l'affichage des informations du modèle"""
        name = template['name'] if template['name'] else ''
        self.template_name_label.setText(name)
        
        description = template['description'] if template['description'] else 'Aucune description'
        self.template_description_label.setText(description)
        
        amount = template['amount'] or 0
        self.template_amount_label.setText(f"{amount:.2f} €")
        
        category = template['category'] if template['category'] else ''
        self.template_category_label.setText(category)
        
        recurring_text = "Non"
        if template['is_recurring'] or False:
            frequency = template['frequency'] if template['frequency'] else 'monthly'
            frequency_map = {
                'monthly': 'Mensuelle',
                'quarterly': 'Trimestrielle', 
                'yearly': 'Annuelle'
            }
            recurring_text = f"Oui ({frequency_map.get(frequency, frequency)})"
        
        self.template_recurring_label.setText(recurring_text)

    def clear_template_info_display(self):
        """Efface l'affichage des informations"""
        self.template_name_label.setText("")
        self.template_description_label.setText("")
        self.template_amount_label.setText("")
        self.template_category_label.setText("")
        self.template_recurring_label.setText("")

    def save_expense(self):
        """Sauvegarde la dépense"""
        description = self.description_edit.toPlainText().strip()
        amount = self.amount_spin.value()
        category = self.category_combo.currentText().strip()
        expense_date = self.date_edit.date().toString("yyyy-MM-dd")

        if not description or not category or amount <= 0:
            QMessageBox.warning(self, "Erreur", "Veuillez remplir tous les champs obligatoires.")
            return

        try:
            # Sauvegarder la dépense
            expense_id = self.db_manager.add_expense(description, amount, expense_date, category)
            if not expense_id:
                QMessageBox.critical(self, "Erreur", "Échec de l'enregistrement de la dépense.")
                return

            # Si récurrence activée, créer les dépenses futures
            if self.is_recurring_check.isChecked():
                self.create_recurring_expenses(expense_id, description, amount, category, expense_date)

            QMessageBox.information(self, "Succès", "Dépense enregistrée avec succès.")
            self.expense_saved.emit({
                'id': expense_id,
                'description': description,
                'amount': amount,
                'category': category,
                'date': expense_date
            })
            
            # Recharger les données
            self.load_recurring_expenses()
            
        except Exception as e:
            logging.error(f"Erreur sauvegarde dépense: {e}")
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la sauvegarde: {e}")

    def create_recurring_expenses(self, base_expense_id, description, amount, category, start_date):
        """Crée les dépenses récurrentes"""
        frequency = self.frequency_combo.currentText()
        count = self.recurring_count_spin.value()
        
        current_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        
        for i in range(count - 1):  # -1 car la première dépense est déjà créée
            if frequency == "weekly":
                current_date += timedelta(weeks=1)
            elif frequency == "monthly":
                # Ajouter un mois (approximation simple)
                if current_date.month == 12:
                    current_date = current_date.replace(year=current_date.year + 1, month=1)
                else:
                    current_date = current_date.replace(month=current_date.month + 1)
            elif frequency == "quarterly":
                # Ajouter 3 mois
                for _ in range(3):
                    if current_date.month == 12:
                        current_date = current_date.replace(year=current_date.year + 1, month=1)
                    else:
                        current_date = current_date.replace(month=current_date.month + 1)
            elif frequency == "yearly":
                current_date = current_date.replace(year=current_date.year + 1)
            
            # Créer la dépense récurrente
            self.db_manager.add_expense(
                f"{description} (Récurrente {i+2})",
                amount,
                current_date.isoformat(),
                category
            )

    def create_new_template(self):
        """Crée un nouveau modèle"""
        dialog = ExpenseTemplateDialog(self.db_manager, parent=self)
        if dialog.exec_() == QDialog.Accepted:
            self.load_templates()

    def edit_template(self):
        """Modifie le modèle sélectionné"""
        current_item = self.templates_list.currentItem()
        if not current_item:
            return
        
        template = current_item.data(Qt.UserRole)
        dialog = ExpenseTemplateDialog(self.db_manager, template, parent=self)
        if dialog.exec_() == QDialog.Accepted:
            self.load_templates()

    def delete_template(self):
        """Supprime le modèle sélectionné"""
        current_item = self.templates_list.currentItem()
        if not current_item:
            return
        
        template = current_item.data(Qt.UserRole)
        
        if template['is_default'] or False:
            QMessageBox.warning(self, "Erreur", "Impossible de supprimer un modèle par défaut.")
            return
        
        reply = QMessageBox.question(
            self, "Confirmation", 
            f"Êtes-vous sûr de vouloir supprimer le modèle '{template['name']}' ?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            success = self.db_manager.delete_expense_template(template['id'])
            if success:
                QMessageBox.information(self, "Succès", "Modèle supprimé avec succès.")
                self.load_templates()
            else:
                QMessageBox.critical(self, "Erreur", "Échec de la suppression du modèle.")

    def open_manage_templates(self):
        """Ouvre l'onglet de gestion des modèles"""
        self.tab_widget.setCurrentIndex(1)

    def load_recurring_expenses(self):
        """Charge les dépenses récurrentes dans le tableau"""
        try:
            # Récupérer les dépenses récurrentes (ceci nécessiterait une nouvelle table)
            # Pour l'instant, on simule avec les modèles récurrents
            templates = self.db_manager.get_expense_templates()
            recurring_templates = [t for t in templates if t['is_recurring'] or False]
            
            self.recurring_table.setRowCount(len(recurring_templates))
            
            for row, template in enumerate(recurring_templates):
                self.recurring_table.setItem(row, 0, QTableWidgetItem(template['name']))
                self.recurring_table.setItem(row, 1, QTableWidgetItem(f"{template['amount']:.2f} €"))
                self.recurring_table.setItem(row, 2, QTableWidgetItem(template['category']))
                
                frequency = template['frequency'] if template['frequency'] else 'monthly'
                frequency_map = {
                    'monthly': 'Mensuelle',
                    'quarterly': 'Trimestrielle', 
                    'yearly': 'Annuelle'
                }
                self.recurring_table.setItem(row, 3, QTableWidgetItem(frequency_map.get(frequency, frequency)))
                
                # Simuler la prochaine occurrence
                next_date = QDate.currentDate().addMonths(1)
                self.recurring_table.setItem(row, 4, QTableWidgetItem(next_date.toString("dd/MM/yyyy")))
                
                # Bouton d'action
                action_btn = QPushButton("⚡ Traiter")
                action_btn.clicked.connect(lambda checked, t=template: self.process_single_recurring(t))
                self.recurring_table.setCellWidget(row, 5, action_btn)
                
        except Exception as e:
            logging.error(f"Erreur chargement dépenses récurrentes: {e}")

    def process_single_recurring(self, template):
        """Traite une seule dépense récurrente"""
        try:
            today = QDate.currentDate().toString("yyyy-MM-dd")
            description = f"{template['name']} (Récurrente - {today})"
            
            expense_id = self.db_manager.add_expense(
                description,
                template['amount'],
                today,
                template['category']
            )
            
            if expense_id:
                QMessageBox.information(self, "Succès", f"Dépense récurrente '{template['name']}' traitée avec succès.")
                self.load_recurring_expenses()
            else:
                QMessageBox.critical(self, "Erreur", "Échec du traitement de la dépense récurrente.")
                
        except Exception as e:
            logging.error(f"Erreur traitement dépense récurrente: {e}")
            QMessageBox.critical(self, "Erreur", f"Erreur lors du traitement: {e}")

    def process_recurring_expenses(self):
        """Traite toutes les dépenses récurrentes dues"""
        try:
            self.processing_status.setText("🔄 Traitement en cours...")
            self.processing_status.setStyleSheet("color: #f39c12; padding: 5px;")
            
            # Simuler le traitement
            templates = self.db_manager.get_expense_templates()
            recurring_templates = [t for t in templates if t['is_recurring'] or False]
            
            processed_count = 0
            for template in recurring_templates:
                today = QDate.currentDate().toString("yyyy-MM-dd")
                description = f"{template['name']} (Récurrente - {today})"
                
                expense_id = self.db_manager.add_expense(
                    description,
                    template['amount'],
                    today,
                    template['category']
                )
                
                if expense_id:
                    processed_count += 1
            
            self.processing_status.setText(f"✅ {processed_count} dépenses récurrentes traitées avec succès")
            self.processing_status.setStyleSheet("color: #27ae60; padding: 5px;")
            
            QMessageBox.information(
                self, 
                "Traitement Terminé", 
                f"{processed_count} dépenses récurrentes ont été traitées avec succès."
            )
            
            self.load_recurring_expenses()
            
        except Exception as e:
            logging.error(f"Erreur traitement dépenses récurrentes: {e}")
            self.processing_status.setText("❌ Erreur lors du traitement")
            self.processing_status.setStyleSheet("color: #e74c3c; padding: 5px;")
            QMessageBox.critical(self, "Erreur", f"Erreur lors du traitement: {e}")

    def auto_process_recurring_expenses(self):
        """Traitement automatique des dépenses récurrentes (appelé par le timer)"""
        try:
            # Vérifier l'heure (8h00)
            current_time = QDateTime.currentDateTime()
            if current_time.time().hour() == 8 and current_time.time().minute() < 5:
                self.process_recurring_expenses()
        except Exception as e:
            logging.error(f"Erreur traitement automatique: {e}")


# Import de la classe ExpenseTemplateDialog depuis le fichier existant
from modules.ui_expense_templates_dialog import ExpenseTemplateDialog
