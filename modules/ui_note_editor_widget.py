# Fichier : modules/ui_note_editor_widget.py
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QListWidget, QListWidgetItem, 
                             QDialogButtonBox, QScrollArea, QWidget, QFormLayout, 
                             QLabel, QLineEdit, QTextEdit, QPushButton, QHBoxLayout,
                             QMessageBox)
from PyQt5.QtCore import Qt
import json
from datetime import datetime
from modules.document_importer import DocumentImporter
from modules.pdf_exporter import PDFExporter

class SelectTemplateDialog(QDialog):
    def __init__(self, templates, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Choisir un Modèle de Note")
        self.templates = templates
        
        layout = QVBoxLayout(self)
        self.template_list = QListWidget()
        for t in self.templates:
            item = QListWidgetItem(t['name'])
            item.setData(Qt.UserRole, t)
            self.template_list.addItem(item)
        
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        
        layout.addWidget(QLabel("Quel modèle souhaitez-vous utiliser pour cette note ?"))
        layout.addWidget(self.template_list)
        layout.addWidget(button_box)
        
    def get_selected_template(self):
        selected_item = self.template_list.currentItem()
        if selected_item:
            template_data = selected_item.data(Qt.UserRole)
            return template_data['id'], json.loads(template_data['structure'])
        return None, None

class NoteEditorDialog(QDialog):
    def __init__(self, template_structure, parent=None, read_only=False, db_manager=None):
        super().__init__(parent)
        self.setWindowTitle("Note de Séance" if not read_only else "Note de Séance (Lecture seule)")
        self.setMinimumSize(700, 600)
        self.template_structure = template_structure
        self.field_widgets = {}
        self.read_only = read_only
        self.document_importer = DocumentImporter(self)
        self.pdf_exporter = PDFExporter(db_manager, self) if db_manager else None

        main_layout = QVBoxLayout(self)
        
        # Barre d'outils pour l'import/export de documents
        toolbar_layout = QHBoxLayout()
        if not read_only:
            import_btn = QPushButton("📄 Importer Document")
            import_btn.setToolTip("Importer un document Word, PDF, TXT ou ODT dans les notes")
            import_btn.clicked.connect(self.import_document)
            toolbar_layout.addWidget(import_btn)
        
        if self.pdf_exporter:
            export_btn = QPushButton("📋 Exporter Note PDF")
            export_btn.setToolTip("Exporter cette note de suivi en PDF")
            export_btn.clicked.connect(self.export_note_pdf)
            toolbar_layout.addWidget(export_btn)
        
        toolbar_layout.addStretch()
        main_layout.addLayout(toolbar_layout)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content_widget = QWidget()
        self.form_layout = QFormLayout(content_widget)

        self.build_form()

        scroll.setWidget(content_widget)
        
        if not read_only:
            button_box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
            button_box.accepted.connect(self.accept)
            button_box.rejected.connect(self.reject)
        else:
            button_box = QDialogButtonBox(QDialogButtonBox.Ok)
            button_box.accepted.connect(self.accept)

        main_layout.addWidget(scroll)
        main_layout.addWidget(button_box)

    def build_form(self):
        for field in self.template_structure:
            label_text = field.get("label", "Champ sans nom")
            field_type = field.get("type", "lineedit")
            
            widget = QTextEdit() if field_type == "textarea" else QLineEdit()
            if isinstance(widget, QTextEdit):
                widget.setMinimumHeight(100)
            
            # Rendre les champs en lecture seule si nécessaire
            if self.read_only:
                widget.setReadOnly(True)
                widget.setStyleSheet("background-color: #f0f0f0;")
            
            self.form_layout.addRow(label_text + ":", widget)
            self.field_widgets[label_text] = widget

    def get_note_data(self):
        data = {}
        for label, widget in self.field_widgets.items():
            if isinstance(widget, QLineEdit):
                data[label] = widget.text()
            elif isinstance(widget, QTextEdit):
                data[label] = widget.toPlainText()
        return data

    def set_note_data(self, note_data):
        """Pré-remplit les champs avec les données de la note"""
        for label, value in note_data.items():
            if label in self.field_widgets:
                widget = self.field_widgets[label]
                if isinstance(widget, QLineEdit):
                    widget.setText(str(value))
                elif isinstance(widget, QTextEdit):
                    widget.setPlainText(str(value))
    
    def import_document(self):
        """Importe un document dans le champ de texte actuel"""
        try:
            # Obtenir le contenu du document
            content = self.document_importer.import_document(self)
            
            if content:
                # Trouver le premier champ textarea pour y insérer le contenu
                textarea_widget = None
                for label, widget in self.field_widgets.items():
                    if isinstance(widget, QTextEdit):
                        textarea_widget = widget
                        break
                
                if textarea_widget:
                    # Ajouter le contenu au début du champ
                    current_text = textarea_widget.toPlainText()
                    if current_text.strip():
                        new_text = f"[CONTENU IMPORTÉ]\n\n{content}\n\n[CONTENU EXISTANT]\n\n{current_text}"
                    else:
                        new_text = f"[CONTENU IMPORTÉ]\n\n{content}"
                    
                    textarea_widget.setPlainText(new_text)
                    textarea_widget.setFocus()
                    
                    QMessageBox.information(self, "Import réussi", 
                        "Le document a été importé avec succès dans le premier champ de texte.")
                else:
                    QMessageBox.warning(self, "Import impossible", 
                        "Aucun champ de texte disponible pour l'import.")
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur d'import", 
                f"Une erreur s'est produite lors de l'import du document:\n{str(e)}")
    
    def export_note_pdf(self):
        """Exporte la note de suivi en PDF"""
        if not self.pdf_exporter:
            QMessageBox.warning(self, "Erreur", "Export PDF non disponible")
            return
        
        try:
            # Collecter les données de la note
            note_data = self.get_note_data()
            
            # Préparer les données pour l'export
            export_data = {
                'client_name': 'Client (à déterminer)',  # TODO: Récupérer le nom du client
                'date': datetime.now().strftime('%Y-%m-%d'),
                'session_type': 'Séance de suivi',
                'duration': 60,  # TODO: Récupérer la durée de la séance
                'content': '\n\n'.join([f"{label}: {value}" for label, value in note_data.items()]),
                'objectives': note_data.get('Objectifs de la séance', ''),
                'observations': note_data.get('Observations', '')
            }
            
            # Exporter en PDF
            self.pdf_exporter.export_note_suivi(export_data)
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur d'export", 
                f"Une erreur s'est produite lors de l'export PDF:\n{str(e)}")