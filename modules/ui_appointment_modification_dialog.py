# Fichier : modules/ui_appointment_modification_dialog.py

from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, 
                            QLabel, QLineEdit, QDateTimeEdit, QTextEdit, 
                            QComboBox, QDialogButtonBox, QMessageBox, QGroupBox)
from PyQt5.QtCore import Qt, QDateTime, pyqtSignal
from PyQt5.QtGui import QFont
from datetime import datetime, timedelta
import logging

class AppointmentModificationDialog(QDialog):
    """Dialogue pour modifier un rendez-vous existant"""
    
    # Signal émis quand le rendez-vous est modifié avec succès
    appointmentModified = pyqtSignal(dict, dict)  # (old_data, new_data)
    
    def __init__(self, event_data, db_manager, parent=None):
        super().__init__(parent)
        self.event_data = event_data
        self.db_manager = db_manager
        self.original_data = event_data.copy()
        
        self.setWindowTitle("Modifier le rendez-vous")
        self.setModal(True)
        self.resize(500, 400)
        
        self.init_ui()
        self.load_current_data()
    
    def init_ui(self):
        """Initialise l'interface utilisateur"""
        layout = QVBoxLayout(self)
        
        # Titre
        title_label = QLabel("Modification du rendez-vous")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Informations client (lecture seule)
        client_group = QGroupBox("Informations du client")
        client_layout = QFormLayout(client_group)
        
        self.client_name_label = QLabel()
        self.client_email_label = QLabel()
        
        client_layout.addRow("Client:", self.client_name_label)
        client_layout.addRow("Email:", self.client_email_label)
        layout.addWidget(client_group)
        
        # Détails du rendez-vous
        details_group = QGroupBox("Détails du rendez-vous")
        details_layout = QFormLayout(details_group)
        
        # Titre du rendez-vous
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Titre du rendez-vous...")
        details_layout.addRow("Titre:", self.title_edit)
        
        # Date et heure de début
        self.start_datetime_edit = QDateTimeEdit()
        self.start_datetime_edit.setCalendarPopup(True)
        self.start_datetime_edit.setDisplayFormat("dddd dd MMMM yyyy - hh:mm")
        details_layout.addRow("Début:", self.start_datetime_edit)
        
        # Date et heure de fin
        self.end_datetime_edit = QDateTimeEdit()
        self.end_datetime_edit.setCalendarPopup(True)
        self.end_datetime_edit.setDisplayFormat("dddd dd MMMM yyyy - hh:mm")
        details_layout.addRow("Fin:", self.end_datetime_edit)
        
        # Durée calculée automatiquement
        self.duration_label = QLabel()
        details_layout.addRow("Durée:", self.duration_label)
        
        # Notes
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Notes sur le rendez-vous...")
        self.notes_edit.setMaximumHeight(100)
        details_layout.addRow("Notes:", self.notes_edit)
        
        layout.addWidget(details_group)
        
        # Connecter les signaux pour calculer la durée automatiquement
        self.start_datetime_edit.dateTimeChanged.connect(self.update_duration)
        self.end_datetime_edit.dateTimeChanged.connect(self.update_duration)
        
        # Boutons
        buttons = QDialogButtonBox(
            QDialogButtonBox.Save | QDialogButtonBox.Cancel,
            Qt.Horizontal,
            self
        )
        buttons.accepted.connect(self.save_changes)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        
        # Style
        self.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #cccccc;
                border-radius: 5px;
                margin-top: 1ex;
                padding: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QLineEdit, QTextEdit, QDateTimeEdit {
                padding: 8px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 12px;
            }
            QLineEdit:focus, QTextEdit:focus, QDateTimeEdit:focus {
                border: 2px solid #3498db;
            }
        """)
    
    def load_current_data(self):
        """Charge les données actuelles du rendez-vous"""
        try:
            # Récupérer les détails complets depuis la base de données
            if self.event_data['type'] == 'appointment':
                appointment = self.db_manager.get_appointment_by_id(self.event_data['id'])
                if appointment:
                    # Informations client
                    self.client_name_label.setText(appointment['client_name'])
                    self.client_email_label.setText(appointment.get('client_email', 'Non renseigné'))
                    
                    # Détails du rendez-vous
                    self.title_edit.setText(appointment['title'])
                    self.notes_edit.setPlainText(appointment.get('notes', ''))
                    
                    # Dates et heures
                    start_dt = datetime.fromisoformat(appointment['start_time'])
                    end_dt = datetime.fromisoformat(appointment['end_time'])
                    
                    self.start_datetime_edit.setDateTime(QDateTime.fromString(
                        start_dt.strftime("%Y-%m-%d %H:%M:%S"), "yyyy-MM-dd hh:mm:ss"))
                    self.end_datetime_edit.setDateTime(QDateTime.fromString(
                        end_dt.strftime("%Y-%m-%d %H:%M:%S"), "yyyy-MM-dd hh:mm:ss"))
                    
                    self.update_duration()
            
        except Exception as e:
            logging.error(f"Erreur chargement données rendez-vous: {e}")
            QMessageBox.critical(self, "Erreur", 
                               f"Erreur lors du chargement des données: {str(e)}")
    
    def update_duration(self):
        """Met à jour l'affichage de la durée"""
        try:
            start_dt = self.start_datetime_edit.dateTime().toPyDateTime()
            end_dt = self.end_datetime_edit.dateTime().toPyDateTime()
            
            if end_dt > start_dt:
                duration = end_dt - start_dt
                hours = duration.seconds // 3600
                minutes = (duration.seconds % 3600) // 60
                
                if hours > 0:
                    self.duration_label.setText(f"{hours}h {minutes}min")
                else:
                    self.duration_label.setText(f"{minutes} minutes")
                    
                self.duration_label.setStyleSheet("color: #2ecc71; font-weight: bold;")
            else:
                self.duration_label.setText("⚠️ Heure de fin invalide")
                self.duration_label.setStyleSheet("color: #e74c3c; font-weight: bold;")
                
        except Exception as e:
            self.duration_label.setText("Erreur calcul durée")
            self.duration_label.setStyleSheet("color: #e74c3c;")
    
    def validate_inputs(self):
        """Valide les entrées utilisateur"""
        # Vérifier les champs obligatoires
        if not self.title_edit.text().strip():
            QMessageBox.warning(self, "Champ obligatoire", 
                              "Le titre du rendez-vous est obligatoire.")
            return False
        
        # Vérifier les dates
        start_dt = self.start_datetime_edit.dateTime().toPyDateTime()
        end_dt = self.end_datetime_edit.dateTime().toPyDateTime()
        
        if end_dt <= start_dt:
            QMessageBox.warning(self, "Dates invalides", 
                              "La date de fin doit être postérieure à la date de début.")
            return False
        
        # Vérifier les conflits horaires
        if self.check_time_conflicts(start_dt, end_dt):
            reply = QMessageBox.question(self, "Conflit horaire détecté",
                                       "Il y a déjà un rendez-vous prévu à ce créneau.\n"
                                       "Voulez-vous continuer quand même ?",
                                       QMessageBox.Yes | QMessageBox.No,
                                       QMessageBox.No)
            if reply == QMessageBox.No:
                return False
        
        return True
    
    def check_time_conflicts(self, start_dt, end_dt):
        """Vérifie s'il y a des conflits horaires"""
        try:
            conflicts = self.db_manager.check_appointment_conflicts(
                start_dt.isoformat(),
                end_dt.isoformat(),
                exclude_id=self.event_data['id']
            )
            return len(conflicts) > 0
        except Exception as e:
            logging.error(f"Erreur vérification conflits: {e}")
            return False
    
    def save_changes(self):
        """Sauvegarde les modifications"""
        if not self.validate_inputs():
            return
        
        try:
            # Préparer les nouvelles données
            new_data = {
                'id': self.event_data['id'],
                'title': self.title_edit.text().strip(),
                'start_time': self.start_datetime_edit.dateTime().toPyDateTime().isoformat(),
                'end_time': self.end_datetime_edit.dateTime().toPyDateTime().isoformat(),
                'notes': self.notes_edit.toPlainText().strip()
            }
            
            # Mettre à jour en base de données
            if self.event_data['type'] == 'appointment':
                success = self.db_manager.update_appointment(
                    self.event_data['id'],
                    new_data['title'],
                    new_data['start_time'],
                    new_data['end_time'],
                    new_data['notes']
                )
                
                if success:
                    # Émettre le signal de modification
                    self.appointmentModified.emit(self.original_data, new_data)
                    
                    QMessageBox.information(self, "Succès", 
                                          "Le rendez-vous a été modifié avec succès.")
                    self.accept()
                else:
                    QMessageBox.critical(self, "Erreur", 
                                       "Impossible de modifier le rendez-vous.")
            
        except Exception as e:
            logging.error(f"Erreur sauvegarde modifications: {e}")
            QMessageBox.critical(self, "Erreur", 
                               f"Erreur lors de la sauvegarde: {str(e)}")


class TherapistEventModificationDialog(QDialog):
    """Dialogue pour modifier un événement thérapeute"""
    
    # Signal émis quand l'événement est modifié
    eventModified = pyqtSignal(dict, dict)  # (old_data, new_data)
    
    def __init__(self, event_data, db_manager, parent=None):
        super().__init__(parent)
        self.event_data = event_data
        self.db_manager = db_manager
        self.original_data = event_data.copy()
        
        self.setWindowTitle("Modifier l'événement thérapeute")
        self.setModal(True)
        self.resize(500, 350)
        
        self.init_ui()
        self.load_current_data()
    
    def init_ui(self):
        """Initialise l'interface utilisateur"""
        layout = QVBoxLayout(self)
        
        # Titre
        title_label = QLabel("Modification de l'événement thérapeute")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Détails de l'événement
        details_group = QGroupBox("Détails de l'événement")
        details_layout = QFormLayout(details_group)
        
        # Type d'événement
        self.event_type_combo = QComboBox()
        self.event_type_combo.addItems([
            "Formation", "Réunion", "Pause", "Congés", 
            "Déjeuner", "Tâche administrative", "Autre"
        ])
        details_layout.addRow("Type:", self.event_type_combo)
        
        # Titre de l'événement
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Titre de l'événement...")
        details_layout.addRow("Titre:", self.title_edit)
        
        # Date et heure de début
        self.start_datetime_edit = QDateTimeEdit()
        self.start_datetime_edit.setCalendarPopup(True)
        self.start_datetime_edit.setDisplayFormat("dddd dd MMMM yyyy - hh:mm")
        details_layout.addRow("Début:", self.start_datetime_edit)
        
        # Date et heure de fin
        self.end_datetime_edit = QDateTimeEdit()
        self.end_datetime_edit.setCalendarPopup(True)
        self.end_datetime_edit.setDisplayFormat("dddd dd MMMM yyyy - hh:mm")
        details_layout.addRow("Fin:", self.end_datetime_edit)
        
        # Durée calculée
        self.duration_label = QLabel()
        details_layout.addRow("Durée:", self.duration_label)
        
        # Description
        self.description_edit = QTextEdit()
        self.description_edit.setPlaceholderText("Description de l'événement...")
        self.description_edit.setMaximumHeight(80)
        details_layout.addRow("Description:", self.description_edit)
        
        layout.addWidget(details_group)
        
        # Connecter les signaux
        self.start_datetime_edit.dateTimeChanged.connect(self.update_duration)
        self.end_datetime_edit.dateTimeChanged.connect(self.update_duration)
        
        # Boutons
        buttons = QDialogButtonBox(
            QDialogButtonBox.Save | QDialogButtonBox.Cancel,
            Qt.Horizontal,
            self
        )
        buttons.accepted.connect(self.save_changes)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        
        # Style identique à AppointmentModificationDialog
        self.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #cccccc;
                border-radius: 5px;
                margin-top: 1ex;
                padding: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QLineEdit, QTextEdit, QDateTimeEdit, QComboBox {
                padding: 8px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 12px;
            }
            QLineEdit:focus, QTextEdit:focus, QDateTimeEdit:focus, QComboBox:focus {
                border: 2px solid #3498db;
            }
        """)
    
    def load_current_data(self):
        """Charge les données actuelles de l'événement"""
        try:
            # Récupérer les détails depuis la base de données
            event = self.db_manager.get_personal_event_by_id(self.event_data['id'])
            if event:
                # Type d'événement
                event_type = event.get('event_type', 'Autre')
                index = self.event_type_combo.findText(event_type)
                if index >= 0:
                    self.event_type_combo.setCurrentIndex(index)
                
                # Titre et description
                self.title_edit.setText(event.get('title', ''))
                self.description_edit.setPlainText(event.get('description', ''))
                
                # Dates et heures
                start_dt = datetime.fromisoformat(event['start_time'])
                end_dt = datetime.fromisoformat(event['end_time'])
                
                self.start_datetime_edit.setDateTime(QDateTime.fromString(
                    start_dt.strftime("%Y-%m-%d %H:%M:%S"), "yyyy-MM-dd hh:mm:ss"))
                self.end_datetime_edit.setDateTime(QDateTime.fromString(
                    end_dt.strftime("%Y-%m-%d %H:%M:%S"), "yyyy-MM-dd hh:mm:ss"))
                
                self.update_duration()
                
        except Exception as e:
            logging.error(f"Erreur chargement données événement: {e}")
            QMessageBox.critical(self, "Erreur", 
                               f"Erreur lors du chargement des données: {str(e)}")
    
    def update_duration(self):
        """Met à jour l'affichage de la durée"""
        try:
            start_dt = self.start_datetime_edit.dateTime().toPyDateTime()
            end_dt = self.end_datetime_edit.dateTime().toPyDateTime()
            
            if end_dt > start_dt:
                duration = end_dt - start_dt
                hours = duration.seconds // 3600
                minutes = (duration.seconds % 3600) // 60
                
                if hours > 0:
                    self.duration_label.setText(f"{hours}h {minutes}min")
                else:
                    self.duration_label.setText(f"{minutes} minutes")
                    
                self.duration_label.setStyleSheet("color: #2ecc71; font-weight: bold;")
            else:
                self.duration_label.setText("⚠️ Heure de fin invalide")
                self.duration_label.setStyleSheet("color: #e74c3c; font-weight: bold;")
                
        except Exception as e:
            self.duration_label.setText("Erreur calcul durée")
            self.duration_label.setStyleSheet("color: #e74c3c;")
    
    def validate_inputs(self):
        """Valide les entrées utilisateur"""
        if not self.title_edit.text().strip():
            QMessageBox.warning(self, "Champ obligatoire", 
                              "Le titre de l'événement est obligatoire.")
            return False
        
        start_dt = self.start_datetime_edit.dateTime().toPyDateTime()
        end_dt = self.end_datetime_edit.dateTime().toPyDateTime()
        
        if end_dt <= start_dt:
            QMessageBox.warning(self, "Dates invalides", 
                              "La date de fin doit être postérieure à la date de début.")
            return False
        
        return True
    
    def save_changes(self):
        """Sauvegarde les modifications"""
        if not self.validate_inputs():
            return
        
        try:
            new_data = {
                'id': self.event_data['id'],
                'event_type': self.event_type_combo.currentText(),
                'title': self.title_edit.text().strip(),
                'start_time': self.start_datetime_edit.dateTime().toPyDateTime().isoformat(),
                'end_time': self.end_datetime_edit.dateTime().toPyDateTime().isoformat(),
                'description': self.description_edit.toPlainText().strip()
            }
            
            # Mettre à jour en base
            success = self.db_manager.update_personal_event(
                self.event_data['id'],
                new_data['title'],
                new_data['start_time'],
                new_data['end_time'],
                new_data['description'],
                new_data['event_type'],
                self.event_data.get('color', '#9370DB')
            )
            
            if success:
                self.eventModified.emit(self.original_data, new_data)
                QMessageBox.information(self, "Succès", 
                                      "L'événement a été modifié avec succès.")
                self.accept()
            else:
                QMessageBox.critical(self, "Erreur", 
                                   "Impossible de modifier l'événement.")
                
        except Exception as e:
            logging.error(f"Erreur sauvegarde événement: {e}")
            QMessageBox.critical(self, "Erreur", 
                               f"Erreur lors de la sauvegarde: {str(e)}")