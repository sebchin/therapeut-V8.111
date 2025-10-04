# Fichier : modules/ui_template_editor_widget.py
from PyQt5.QtWidgets import (QDialog, QHBoxLayout, QVBoxLayout, QListWidget, 
                             QListWidgetItem, QPushButton, QGroupBox, QFormLayout, 
                             QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView,
                             QComboBox, QMessageBox, QLabel, QMenu)
from PyQt5.QtCore import Qt
import json

class TemplateEditorDialog(QDialog):
    def __init__(self, templates, db_manager, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Éditeur de Modèles de Notes")
        self.setMinimumSize(800, 500)
        self.templates = templates
        self.db_manager = db_manager
        
        main_layout = QHBoxLayout(self)
        
        left_panel = QVBoxLayout()
        self.template_list = QListWidget()
        self.template_list.currentItemChanged.connect(self.load_template_for_editing)
        self.template_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.template_list.customContextMenuRequested.connect(self.show_context_menu)
        
        new_template_button = QPushButton("Nouveau Modèle")
        new_template_button.clicked.connect(self.start_new_template)
        
        delete_template_button = QPushButton("Supprimer le Modèle Sélectionné")
        delete_template_button.clicked.connect(self.delete_selected_template)
        
        left_panel.addWidget(QLabel("Modèles Existants:"))
        left_panel.addWidget(self.template_list)
        left_panel.addWidget(new_template_button)
        left_panel.addWidget(delete_template_button)

        right_panel = QVBoxLayout()
        self.editor_group = QGroupBox("Éditeur de Modèle")
        self.editor_group.setEnabled(False)
        editor_layout = QVBoxLayout(self.editor_group)
        
        form_layout = QFormLayout()
        self.template_name_input = QLineEdit()
        form_layout.addRow("Nom du Modèle:", self.template_name_input)
        
        self.fields_table = QTableWidget()
        self.fields_table.setColumnCount(2)
        self.fields_table.setHorizontalHeaderLabels(["Nom du Champ", "Type de Champ"])
        self.fields_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        
        # Types de champs traduits
        self.field_types = {
            "textarea": "Zone de texte (multiligne)",
            "lineedit": "Ligne de texte (une ligne)"
        }
        
        buttons_layout = QHBoxLayout()
        add_field_button = QPushButton("Ajouter un champ")
        add_field_button.clicked.connect(self.add_field)
        remove_field_button = QPushButton("Supprimer le champ")
        remove_field_button.clicked.connect(self.remove_field)
        buttons_layout.addStretch()
        buttons_layout.addWidget(add_field_button)
        buttons_layout.addWidget(remove_field_button)
        
        self.save_button = QPushButton("Sauvegarder le Modèle")
        self.save_button.clicked.connect(self.save_template)

        editor_layout.addLayout(form_layout)
        editor_layout.addWidget(self.fields_table)
        editor_layout.addLayout(buttons_layout)
        editor_layout.addWidget(self.save_button)
        right_panel.addWidget(self.editor_group)
        
        main_layout.addLayout(left_panel, 1)
        main_layout.addLayout(right_panel, 2)
        
        self.populate_template_list()
        self.current_template_id = None

    def populate_template_list(self):
        self.template_list.clear()
        for t in self.templates:
            item = QListWidgetItem(t['name'])
            item.setData(Qt.UserRole, t)
            self.template_list.addItem(item)
            
    def start_new_template(self):
        self.template_list.clearSelection()
        self.current_template_id = None
        self.template_name_input.clear()
        self.fields_table.setRowCount(0)
        self.editor_group.setEnabled(True)
        self.template_name_input.setFocus()

    def load_template_for_editing(self, current_item, previous_item):
        if not current_item:
            self.editor_group.setEnabled(False)
            return
            
        template_data = current_item.data(Qt.UserRole)
        self.current_template_id = template_data['id']
        self.template_name_input.setText(template_data['name'])
        
        structure = json.loads(template_data['structure'])
        self.fields_table.setRowCount(len(structure))
        
        for row, field in enumerate(structure):
            self.fields_table.setItem(row, 0, QTableWidgetItem(field['label']))
            
            combo = QComboBox()
            combo.addItems(list(self.field_types.values()))
            field_type = field.get('type', 'lineedit')
            combo.setCurrentText(self.field_types.get(field_type, self.field_types['lineedit']))
            self.fields_table.setCellWidget(row, 1, combo)
            
        self.editor_group.setEnabled(True)

    def add_field(self):
        row = self.fields_table.rowCount()
        self.fields_table.insertRow(row)
        self.fields_table.setItem(row, 0, QTableWidgetItem("Nouveau Champ"))
        combo = QComboBox()
        combo.addItems(list(self.field_types.values()))
        combo.setCurrentText(self.field_types['lineedit'])
        self.fields_table.setCellWidget(row, 1, combo)

    def remove_field(self):
        current_row = self.fields_table.currentRow()
        if current_row >= 0:
            self.fields_table.removeRow(current_row)

    def save_template(self):
        name = self.template_name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Nom requis", "Le nom du modèle ne peut pas être vide.")
            return

        structure = []
        for row in range(self.fields_table.rowCount()):
            label_item = self.fields_table.item(row, 0)
            type_combo = self.fields_table.cellWidget(row, 1)
            
            if not label_item or not label_item.text().strip():
                QMessageBox.warning(self, "Champ vide", f"Le nom du champ à la ligne {row+1} est vide.")
                return
            
            # Convertir le type affiché vers le type interne
            displayed_type = type_combo.currentText()
            internal_type = None
            for key, value in self.field_types.items():
                if value == displayed_type:
                    internal_type = key
                    break
            
            structure.append({
                "label": label_item.text().strip(),
                "type": internal_type or "lineedit"
            })
        
        structure_json = json.dumps(structure)
        
        if self.current_template_id:
            success = self.db_manager.update_note_template(self.current_template_id, name, structure_json)
        else:
            success = self.db_manager.add_note_template(name, structure_json)
        
        if success:
            QMessageBox.information(self, "Succès", f"Le modèle '{name}' a été sauvegardé.")
            self.populate_template_list()
            self.start_new_template()
        else:
            QMessageBox.critical(self, "Erreur", "Une erreur est survenue lors de la sauvegarde.")

    def show_context_menu(self, position):
        """Affiche le menu contextuel pour la liste des modèles"""
        item = self.template_list.itemAt(position)
        if not item:
            return
            
        menu = QMenu(self)
        delete_action = menu.addAction("Supprimer ce modèle")
        delete_action.triggered.connect(self.delete_selected_template)
        menu.exec_(self.template_list.mapToGlobal(position))

    def delete_selected_template(self):
        """Supprime le modèle sélectionné"""
        current_item = self.template_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Aucune sélection", "Veuillez sélectionner un modèle à supprimer.")
            return
            
        template_data = current_item.data(Qt.UserRole)
        template_name = template_data['name']
        
        reply = QMessageBox.question(
            self, 
            "Confirmer la suppression", 
            f"Êtes-vous sûr de vouloir supprimer le modèle '{template_name}' ?\n\nCette action est irréversible.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            success = self.db_manager.delete_note_template(template_data['id'])
            if success:
                QMessageBox.information(self, "Succès", f"Le modèle '{template_name}' a été supprimé.")
                self.populate_template_list()
                self.start_new_template()
            else:
                QMessageBox.critical(self, "Erreur", "Une erreur est survenue lors de la suppression.")