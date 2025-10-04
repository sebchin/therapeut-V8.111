# Fichier : modules/ui_import_document_dialog.py
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, 
                             QLabel, QPushButton, QDateEdit, QLineEdit, 
                             QDialogButtonBox, QMessageBox, QFileDialog,
                             QTextEdit, QGroupBox, QComboBox)
from PyQt5.QtCore import Qt, QDate, pyqtSignal
from PyQt5.QtGui import QFont
from datetime import datetime
import os

from modules.document_importer import DocumentImporter

class ImportDocumentDialog(QDialog):
    """Dialogue pour importer un document dans l'historique des séances"""
    
    document_imported = pyqtSignal(dict)  # Signal émis quand un document est importé
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("📄 Importer Document dans l'Historique")
        self.setMinimumSize(600, 500)
        self.document_importer = DocumentImporter(self)
        self.document_path = None
        self.document_content = None
        
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Titre
        title_label = QLabel("Importer un Document")
        title_label.setFont(QFont("Arial", 14, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #2c3e50; padding: 10px; background-color: #ecf0f1; border-radius: 5px;")
        layout.addWidget(title_label)
        
        # Section sélection du fichier
        file_group = QGroupBox("📁 Sélection du Document")
        file_layout = QVBoxLayout(file_group)
        
        file_selection_layout = QHBoxLayout()
        self.file_path_label = QLabel("Aucun fichier sélectionné")
        self.file_path_label.setStyleSheet("border: 1px solid #bdc3c7; padding: 8px; background-color: #f8f9fa;")
        file_selection_layout.addWidget(self.file_path_label, 1)
        
        self.select_file_btn = QPushButton("📄 Choisir Document")
        self.select_file_btn.setToolTip("Sélectionner un document Word, PDF, TXT ou ODT")
        self.select_file_btn.clicked.connect(self.select_document)
        file_selection_layout.addWidget(self.select_file_btn)
        
        file_layout.addLayout(file_selection_layout)
        
        # Formats supportés
        formats_label = QLabel("Formats supportés : Word (.docx), PDF (.pdf), Texte (.txt), OpenDocument (.odt)")
        formats_label.setStyleSheet("color: #7f8c8d; font-size: 10px;")
        file_layout.addWidget(formats_label)
        
        layout.addWidget(file_group)
        
        # Section informations du document
        info_group = QGroupBox("📋 Informations du Document")
        info_layout = QFormLayout(info_group)
        
        # Date de la séance
        self.session_date_edit = QDateEdit()
        self.session_date_edit.setDate(QDate.currentDate())
        self.session_date_edit.setCalendarPopup(True)
        self.session_date_edit.setToolTip("Date de la séance ou de création du document")
        info_layout.addRow("Date de la séance:", self.session_date_edit)
        
        # Type de document
        self.document_type_combo = QComboBox()
        self.document_type_combo.addItems([
            "Note de séance",
            "Compte-rendu",
            "Évaluation",
            "Rapport",
            "Correspondance",
            "Document médical",
            "Autre"
        ])
        self.document_type_combo.setToolTip("Type de document importé")
        info_layout.addRow("Type de document:", self.document_type_combo)
        
        # Titre/Description
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Titre ou description du document")
        self.title_edit.setToolTip("Titre ou description du document")
        info_layout.addRow("Titre/Description:", self.title_edit)
        
        layout.addWidget(info_group)
        
        # Aperçu du contenu
        preview_group = QGroupBox("👁️ Aperçu du Contenu")
        preview_layout = QVBoxLayout(preview_group)
        
        self.content_preview = QTextEdit()
        self.content_preview.setMaximumHeight(150)
        self.content_preview.setPlaceholderText("Le contenu du document apparaîtra ici après sélection...")
        self.content_preview.setReadOnly(True)
        preview_layout.addWidget(self.content_preview)
        
        layout.addWidget(preview_group)
        
        # Boutons
        button_box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        button_box.button(QDialogButtonBox.Save).setText("📥 Importer")
        button_box.button(QDialogButtonBox.Cancel).setText("❌ Annuler")
        button_box.accepted.connect(self.accept_import)
        button_box.rejected.connect(self.reject)
        
        layout.addWidget(button_box)
    
    def select_document(self):
        """Sélectionne un document à importer"""
        try:
            # Créer le filtre pour les types de fichiers supportés
            file_filter = ";;".join([
                "Word Documents (*.docx)",
                "PDF Files (*.pdf)", 
                "Text Files (*.txt)",
                "OpenDocument Text (*.odt)",
                "All Supported Files (*.docx *.pdf *.txt *.odt)"
            ])
            
            file_path, selected_filter = QFileDialog.getOpenFileName(
                self,
                "Sélectionner un document à importer",
                "",
                file_filter
            )
            
            if file_path:
                self.document_path = file_path
                
                # Mettre à jour l'affichage du chemin
                filename = os.path.basename(file_path)
                self.file_path_label.setText(f"📄 {filename}")
                self.file_path_label.setStyleSheet("border: 1px solid #27ae60; padding: 8px; background-color: #d5f4e6; color: #27ae60;")
                
                # Extraire le contenu du document
                self.document_content = self.document_importer.extract_text_from_file(file_path)
                
                if self.document_content:
                    # Afficher un aperçu du contenu (premiers caractères)
                    preview_text = self.document_content[:500]
                    if len(self.document_content) > 500:
                        preview_text += "\n\n... (contenu tronqué)"
                    
                    self.content_preview.setPlainText(preview_text)
                    
                    # Essayer d'extraire la date du nom de fichier ou des métadonnées
                    self.extract_date_from_filename(filename)
                    
                    # Suggérer un titre basé sur le nom de fichier
                    if not self.title_edit.text():
                        suggested_title = os.path.splitext(filename)[0]
                        self.title_edit.setText(suggested_title)
                    
                    QMessageBox.information(self, "Document chargé", 
                        f"Document '{filename}' chargé avec succès !\n\n"
                        f"Contenu extrait : {len(self.document_content)} caractères")
                else:
                    QMessageBox.warning(self, "Erreur", 
                        "Impossible d'extraire le contenu du document.")
                    self.document_content = None
                    
        except Exception as e:
            QMessageBox.critical(self, "Erreur", 
                f"Une erreur s'est produite lors de la sélection du document:\n{str(e)}")
    
    def extract_date_from_filename(self, filename):
        """Essaie d'extraire une date du nom de fichier"""
        try:
            # Formats de date courants dans les noms de fichiers
            import re
            
            # Rechercher des patterns de date : YYYY-MM-DD, DD-MM-YYYY, etc.
            date_patterns = [
                r'(\d{4})-(\d{2})-(\d{2})',  # 2024-09-14
                r'(\d{2})-(\d{2})-(\d{4})',  # 14-09-2024
                r'(\d{2})/(\d{2})/(\d{4})',  # 14/09/2024
                r'(\d{4})(\d{2})(\d{2})',    # 20240914
            ]
            
            for pattern in date_patterns:
                match = re.search(pattern, filename)
                if match:
                    groups = match.groups()
                    
                    if len(groups) == 3:
                        # Déterminer le format selon le pattern
                        if pattern.startswith(r'(\d{4})'):  # Format YYYY-MM-DD ou YYYYMMDD
                            year, month, day = groups
                        else:  # Format DD-MM-YYYY ou DD/MM/YYYY
                            day, month, year = groups
                        
                        try:
                            extracted_date = QDate(int(year), int(month), int(day))
                            if extracted_date.isValid():
                                self.session_date_edit.setDate(extracted_date)
                                return
                        except:
                            continue
                            
        except Exception:
            pass  # Si l'extraction échoue, on garde la date par défaut
    
    def accept_import(self):
        """Valide et importe le document"""
        if not self.document_path or not self.document_content:
            QMessageBox.warning(self, "Document requis", 
                "Veuillez sélectionner un document valide.")
            return
        
        title = self.title_edit.text().strip()
        if not title:
            QMessageBox.warning(self, "Titre requis", 
                "Veuillez saisir un titre ou une description pour le document.")
            return
        
        try:
            # Préparer les données du document
            document_data = {
                'file_path': self.document_path,
                'filename': os.path.basename(self.document_path),
                'content': self.document_content,
                'title': title,
                'document_type': self.document_type_combo.currentText(),
                'session_date': self.session_date_edit.date().toString("yyyy-MM-dd"),
                'import_date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'file_size': os.path.getsize(self.document_path)
            }
            
            # Émettre le signal avec les données
            self.document_imported.emit(document_data)
            
            QMessageBox.information(self, "Import réussi", 
                f"Document '{title}' importé avec succès dans l'historique !")
            
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur d'import", 
                f"Une erreur s'est produite lors de l'import:\n{str(e)}")
    
    def get_document_data(self):
        """Retourne les données du document pour l'import"""
        return {
            'file_path': self.document_path,
            'content': self.document_content,
            'title': self.title_edit.text(),
            'document_type': self.document_type_combo.currentText(),
            'session_date': self.session_date_edit.date().toString("yyyy-MM-dd")
        }
