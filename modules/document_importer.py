# Fichier : modules/document_importer.py
import os
import logging
from PyQt5.QtWidgets import QFileDialog, QMessageBox
from PyQt5.QtCore import QObject, pyqtSignal
from .document_text_extractor import extract_text

class DocumentImporter(QObject):
    """Gestionnaire d'import de documents dans les notes de suivi"""
    
    import_completed = pyqtSignal(str)  # Signal émis quand l'import est terminé
    import_error = pyqtSignal(str)  # Signal émis en cas d'erreur
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.supported_formats = {
            'Word Documents (*.docx)': ['.docx'],
            'PDF Files (*.pdf)': ['.pdf'],
            'Text Files (*.txt)': ['.txt'],
            'OpenDocument Text (*.odt)': ['.odt'],
            'All Supported Files': ['.docx', '.pdf', '.txt', '.odt']
        }
    
    def import_document(self, parent_widget=None):
        """Lance le dialogue d'import de document"""
        try:
            # Créer le filtre pour les types de fichiers supportés
            file_filter = ";;".join([f"{desc} ({' '.join(exts)})" for desc, exts in self.supported_formats.items()])
            
            file_path, selected_filter = QFileDialog.getOpenFileName(
                parent_widget,
                "Importer un document dans les notes de suivi",
                "",
                file_filter
            )
            
            if not file_path:
                return None
            
            # Extraire le texte selon le type de fichier (délégué au module non-UI)
            content = extract_text(file_path)
            
            if content:
                self.import_completed.emit(content)
                logging.info(f"Document importé avec succès: {file_path}")
                return content
            else:
                self.import_error.emit("Impossible d'extraire le contenu du document")
                return None
                
        except Exception as e:
            error_msg = f"Erreur lors de l'import du document: {str(e)}"
            self.import_error.emit(error_msg)
            logging.error(error_msg)
            return None
    
    def extract_text_from_file(self, file_path):
        """Extrait le texte d'un fichier selon son format"""
        try:
            return extract_text(file_path)
                
        except Exception as e:
            logging.error(f"Erreur extraction texte: {e}")
            return None
    
    def get_supported_formats(self):
        """Retourne la liste des formats supportés"""
        return list(self.supported_formats.keys())
