# Fichier : modules/ui_expense_templates_dialog.py
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QGroupBox, QFormLayout,
                             QPushButton, QLineEdit, QTextEdit, QComboBox, QDoubleSpinBox,
                             QCheckBox, QListWidget, QListWidgetItem, QMessageBox, QSplitter,
                             QLabel, QFrame)
from PyQt5.QtCore import Qt, pyqtSignal, QDate
from PyQt5.QtGui import QFont, QIcon
import logging

class ExpenseTemplateDialog(QDialog):
    """Dialogue pour créer ou modifier un modèle de charge"""
    
    def __init__(self, db_manager, template_data=None, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.template_data = template_data
        self.setWindowTitle("Modèle de Charge" if template_data else "Nouveau Modèle de Charge")
        self.setModal(True)
        self.resize(500, 400)
        self.init_ui()
        self.load_template_data()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Informations du modèle
        info_group = QGroupBox("Informations du Modèle")
        info_layout = QFormLayout(info_group)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Nom du modèle (ex: Loyer cabinet)")
        self.name_edit.setToolTip("Nom court et descriptif du modèle de charge")
        info_layout.addRow("Nom *:", self.name_edit)

        self.description_edit = QTextEdit()
        self.description_edit.setMaximumHeight(80)
        self.description_edit.setPlaceholderText("Description détaillée du modèle")
        self.description_edit.setToolTip("Description optionnelle du modèle")
        info_layout.addRow("Description:", self.description_edit)

        # Montant et catégorie
        amount_layout = QHBoxLayout()
        self.amount_spin = QDoubleSpinBox()
        self.amount_spin.setRange(0.0, 999999.99)
        self.amount_spin.setDecimals(2)
        self.amount_spin.setSuffix(" €")
        self.amount_spin.setToolTip("Montant par défaut pour ce modèle")
        amount_layout.addWidget(self.amount_spin)
        amount_layout.addStretch()
        info_layout.addRow("Montant *:", amount_layout)

        self.category_combo = QComboBox()
        self.category_combo.setEditable(True)
        self.category_combo.addItems([
            "Loyer", "Énergie", "Assurance", "Formation", "Matériel",
            "Marketing", "Prestations", "Transport", "Communication", "Autre"
        ])
        self.category_combo.setToolTip("Catégorie de la charge")
        info_layout.addRow("Catégorie *:", self.category_combo)

        # Options récurrentes
        recurring_group = QGroupBox("Options de Récurrence")
        recurring_layout = QFormLayout(recurring_group)

        self.is_recurring_check = QCheckBox("Charge récurrente")
        self.is_recurring_check.setToolTip("Cocher si cette charge se répète régulièrement")
        recurring_layout.addRow(self.is_recurring_check)

        self.frequency_combo = QComboBox()
        self.frequency_combo.addItems(["monthly", "quarterly", "yearly"])
        self.frequency_combo.setToolTip("Fréquence de récurrence")
        recurring_layout.addRow("Fréquence:", self.frequency_combo)

        # Désactiver la fréquence si pas récurrent
        self.is_recurring_check.toggled.connect(self.frequency_combo.setEnabled)

        layout.addWidget(info_group)
        layout.addWidget(recurring_group)

        # Boutons
        button_layout = QHBoxLayout()
        self.save_btn = QPushButton("💾 Sauvegarder")
        self.save_btn.clicked.connect(self.save_template)
        self.cancel_btn = QPushButton("❌ Annuler")
        self.cancel_btn.clicked.connect(self.reject)

        button_layout.addStretch()
        button_layout.addWidget(self.save_btn)
        button_layout.addWidget(self.cancel_btn)

        layout.addLayout(button_layout)

    def load_template_data(self):
        """Charge les données du modèle si on est en mode édition"""
        if self.template_data:
            # Utiliser l'accès par clé pour sqlite3.Row
            name = self.template_data['name'] if self.template_data['name'] else ''
            self.name_edit.setText(name)
            
            description = self.template_data['description'] if self.template_data['description'] else ''
            self.description_edit.setPlainText(description)
            
            self.amount_spin.setValue(self.template_data['amount'] or 0.0)
            
            category = self.template_data['category'] if self.template_data['category'] else ''
            index = self.category_combo.findText(category)
            if index >= 0:
                self.category_combo.setCurrentIndex(index)
            else:
                self.category_combo.setCurrentText(category)
            
            self.is_recurring_check.setChecked(self.template_data['is_recurring'] or False)
            
            frequency = self.template_data['frequency'] if self.template_data['frequency'] else 'monthly'
            index = self.frequency_combo.findText(frequency)
            if index >= 0:
                self.frequency_combo.setCurrentIndex(index)

    def save_template(self):
        """Sauvegarde le modèle"""
        name = self.name_edit.text().strip()
        description = self.description_edit.toPlainText().strip()
        amount = self.amount_spin.value()
        category = self.category_combo.currentText().strip()
        is_recurring = self.is_recurring_check.isChecked()
        frequency = self.frequency_combo.currentText()

        if not name or not category or amount <= 0:
            QMessageBox.warning(self, "Erreur", "Veuillez remplir tous les champs obligatoires (nom, catégorie, montant).")
            return

        try:
            if self.template_data:
                # Mode édition
                success = self.db_manager.update_expense_template(
                    self.template_data['id'], name, description, amount, 
                    category, is_recurring, frequency
                )
                if success:
                    QMessageBox.information(self, "Succès", "Modèle de charge mis à jour avec succès.")
                    self.accept()
                else:
                    QMessageBox.critical(self, "Erreur", "Échec de la mise à jour du modèle.")
            else:
                # Mode création
                template_id = self.db_manager.add_expense_template(
                    name, description, amount, category, is_recurring, frequency
                )
                if template_id:
                    QMessageBox.information(self, "Succès", "Modèle de charge créé avec succès.")
                    self.accept()
                else:
                    QMessageBox.critical(self, "Erreur", "Échec de la création du modèle.")
        except Exception as e:
            logging.error(f"Erreur sauvegarde modèle: {e}")
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la sauvegarde: {e}")

class ExpenseTemplatesManagerDialog(QDialog):
    """Dialogue pour gérer tous les modèles de charges"""
    
    template_selected = pyqtSignal(dict)  # Signal émis quand un modèle est sélectionné

    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.setWindowTitle("Gestion des Modèles de Charges")
        self.setModal(True)
        self.resize(800, 600)
        self.init_ui()
        self.load_templates()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Titre et boutons d'action
        header_layout = QHBoxLayout()
        title_label = QLabel("📋 Modèles de Charges")
        title_label.setFont(QFont("Arial", 14, QFont.Bold))
        header_layout.addWidget(title_label)
        header_layout.addStretch()

        self.new_btn = QPushButton("➕ Nouveau Modèle")
        self.new_btn.setToolTip("Créer un nouveau modèle de charge")
        self.new_btn.clicked.connect(self.create_new_template)
        header_layout.addWidget(self.new_btn)

        self.edit_btn = QPushButton("✏️ Modifier")
        self.edit_btn.setToolTip("Modifier le modèle sélectionné")
        self.edit_btn.clicked.connect(self.edit_template)
        self.edit_btn.setEnabled(False)
        header_layout.addWidget(self.edit_btn)

        self.delete_btn = QPushButton("🗑️ Supprimer")
        self.delete_btn.setToolTip("Supprimer le modèle sélectionné")
        self.delete_btn.clicked.connect(self.delete_template)
        self.delete_btn.setEnabled(False)
        header_layout.addWidget(self.delete_btn)

        layout.addLayout(header_layout)

        # Liste des modèles
        self.templates_list = QListWidget()
        self.templates_list.setToolTip("Liste des modèles de charges disponibles")
        self.templates_list.itemSelectionChanged.connect(self.on_selection_changed)
        self.templates_list.itemDoubleClicked.connect(self.select_template)
        layout.addWidget(self.templates_list)

        # Informations du modèle sélectionné
        info_group = QGroupBox("Détails du Modèle Sélectionné")
        info_layout = QFormLayout(info_group)

        self.name_label = QLabel("")
        self.description_label = QLabel("")
        self.amount_label = QLabel("")
        self.category_label = QLabel("")
        self.recurring_label = QLabel("")

        info_layout.addRow("Nom:", self.name_label)
        info_layout.addRow("Description:", self.description_label)
        info_layout.addRow("Montant:", self.amount_label)
        info_layout.addRow("Catégorie:", self.category_label)
        info_layout.addRow("Récurrent:", self.recurring_label)

        layout.addWidget(info_group)

        # Boutons de fermeture
        button_layout = QHBoxLayout()
        self.select_btn = QPushButton("✅ Sélectionner ce Modèle")
        self.select_btn.setToolTip("Utiliser ce modèle pour créer une dépense")
        self.select_btn.clicked.connect(self.select_template)
        self.select_btn.setEnabled(False)
        button_layout.addWidget(self.select_btn)

        button_layout.addStretch()

        self.close_btn = QPushButton("❌ Fermer")
        self.close_btn.clicked.connect(self.reject)
        button_layout.addWidget(self.close_btn)

        layout.addLayout(button_layout)

    def load_templates(self):
        """Charge la liste des modèles"""
        self.templates_list.clear()
        templates = self.db_manager.get_expense_templates()

        for template in templates:
            item = QListWidgetItem()
            
            # Format du texte avec icônes
            name = template['name']
            amount = f"{template['amount']:.2f} €"
            category = template['category']
            recurring = "🔄" if template['is_recurring'] else "📅"
            default = "⭐" if template['is_default'] else ""
            
            item_text = f"{default} {recurring} {name} - {amount} ({category})"
            item.setText(item_text)
            
            # Couleur différente pour les modèles par défaut
            if template['is_default']:
                item.setBackground(Qt.lightGray)
            
            item.setData(Qt.UserRole, template)
            self.templates_list.addItem(item)

    def on_selection_changed(self):
        """Appelé quand la sélection change"""
        current_item = self.templates_list.currentItem()
        has_selection = current_item is not None
        
        self.edit_btn.setEnabled(has_selection)
        self.delete_btn.setEnabled(has_selection and not (current_item.data(Qt.UserRole)['is_default'] or False))
        self.select_btn.setEnabled(has_selection)
        
        if current_item:
            template = current_item.data(Qt.UserRole)
            self.update_template_info(template)
        else:
            self.clear_template_info()

    def update_template_info(self, template):
        """Met à jour l'affichage des informations du modèle"""
        # Utiliser l'accès par clé pour sqlite3.Row
        name = template['name'] if template['name'] else ''
        self.name_label.setText(name)
        
        description = template['description'] if template['description'] else 'Aucune description'
        self.description_label.setText(description)
        
        amount = template['amount'] or 0
        self.amount_label.setText(f"{amount:.2f} €")
        
        category = template['category'] if template['category'] else ''
        self.category_label.setText(category)
        
        recurring_text = "Non"
        if template['is_recurring'] or False:
            frequency = template['frequency'] if template['frequency'] else 'monthly'
            frequency_map = {
                'monthly': 'Mensuelle',
                'quarterly': 'Trimestrielle', 
                'yearly': 'Annuelle'
            }
            recurring_text = f"Oui ({frequency_map.get(frequency, frequency)})"
        
        self.recurring_label.setText(recurring_text)

    def clear_template_info(self):
        """Efface l'affichage des informations"""
        self.name_label.setText("")
        self.description_label.setText("")
        self.amount_label.setText("")
        self.category_label.setText("")
        self.recurring_label.setText("")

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
        
        # Vérifier si c'est un modèle par défaut
        if template['is_default'] or False:
            QMessageBox.warning(self, "Erreur", "Impossible de supprimer un modèle par défaut.")
            return
        
        # Demander confirmation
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

    def select_template(self):
        """Sélectionne le modèle pour l'utiliser"""
        current_item = self.templates_list.currentItem()
        if not current_item:
            return
        
        template = current_item.data(Qt.UserRole)
        self.template_selected.emit(template)
        self.accept()

class ExpenseDialog(QDialog):
    """Dialogue pour ajouter une dépense avec sélection de modèle"""
    
    def __init__(self, db_manager, template_data=None, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.template_data = template_data
        self.setWindowTitle("Nouvelle Dépense")
        self.setModal(True)
        self.resize(500, 400)
        self.init_ui()
        self.load_template_data()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Sélection du modèle
        template_group = QGroupBox("Sélection du Modèle")
        template_layout = QHBoxLayout(template_group)

        self.template_combo = QComboBox()
        self.template_combo.setToolTip("Sélectionnez un modèle ou 'Nouvelle dépense'")
        self.template_combo.currentTextChanged.connect(self.on_template_changed)
        template_layout.addWidget(self.template_combo)

        self.manage_templates_btn = QPushButton("📋 Gérer Modèles")
        self.manage_templates_btn.setToolTip("Gérer les modèles de charges")
        self.manage_templates_btn.clicked.connect(self.manage_templates)
        template_layout.addWidget(self.manage_templates_btn)

        layout.addWidget(template_group)

        # Informations de la dépense
        expense_group = QGroupBox("Informations de la Dépense")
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

        self.date_edit = QLineEdit()
        self.date_edit.setText(QDate.currentDate().toString("yyyy-MM-dd"))
        self.date_edit.setPlaceholderText("YYYY-MM-DD")
        expense_layout.addRow("Date *:", self.date_edit)

        layout.addWidget(expense_group)

        # Boutons
        button_layout = QHBoxLayout()
        self.save_btn = QPushButton("💾 Enregistrer Dépense")
        self.save_btn.clicked.connect(self.save_expense)
        self.cancel_btn = QPushButton("❌ Annuler")
        self.cancel_btn.clicked.connect(self.reject)

        button_layout.addStretch()
        button_layout.addWidget(self.save_btn)
        button_layout.addWidget(self.cancel_btn)

        layout.addLayout(button_layout)

        # Charger les modèles
        self.load_templates()

    def load_templates(self):
        """Charge la liste des modèles dans le combo"""
        self.template_combo.clear()
        self.template_combo.addItem("➕ Nouvelle dépense (sans modèle)", None)
        
        templates = self.db_manager.get_expense_templates()
        for template in templates:
            display_text = f"{template['name']} - {template['amount']:.2f} €"
            self.template_combo.addItem(display_text, template)

    def load_template_data(self):
        """Charge les données du modèle si fourni"""
        if self.template_data:
            # Trouver et sélectionner le modèle
            for i in range(self.template_combo.count()):
                if self.template_combo.itemData(i) and self.template_combo.itemData(i)['id'] == self.template_data['id']:
                    self.template_combo.setCurrentIndex(i)
                    break

    def on_template_changed(self):
        """Appelé quand le modèle sélectionné change"""
        template = self.template_combo.currentData()
        if template:
            # Utiliser l'accès par clé pour sqlite3.Row
            description = template['description'] if template['description'] else ''
            self.description_edit.setPlainText(description)
            self.amount_spin.setValue(template['amount'] or 0.0)
            
            category = template['category'] if template['category'] else ''
            index = self.category_combo.findText(category)
            if index >= 0:
                self.category_combo.setCurrentIndex(index)
            else:
                self.category_combo.setCurrentText(category)

    def manage_templates(self):
        """Ouvre le gestionnaire de modèles"""
        dialog = ExpenseTemplatesManagerDialog(self.db_manager, parent=self)
        dialog.exec_()
        # Recharger les modèles après fermeture
        self.load_templates()

    def save_expense(self):
        """Sauvegarde la dépense"""
        description = self.description_edit.toPlainText().strip()
        amount = self.amount_spin.value()
        category = self.category_combo.currentText().strip()
        date = self.date_edit.text().strip()

        if not description or not category or amount <= 0 or not date:
            QMessageBox.warning(self, "Erreur", "Veuillez remplir tous les champs obligatoires.")
            return

        # Valider le format de date
        try:
            from datetime import datetime
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            QMessageBox.warning(self, "Erreur", "Format de date invalide. Utilisez YYYY-MM-DD.")
            return

        try:
            expense_id = self.db_manager.add_expense(description, amount, date, category)
            if expense_id:
                QMessageBox.information(self, "Succès", "Dépense enregistrée avec succès.")
                self.accept()
            else:
                QMessageBox.critical(self, "Erreur", "Échec de l'enregistrement de la dépense.")
        except Exception as e:
            logging.error(f"Erreur sauvegarde dépense: {e}")
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la sauvegarde: {e}")
