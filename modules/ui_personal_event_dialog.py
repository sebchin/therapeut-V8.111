# modules/ui_personal_event_dialog.py
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, 
                             QLabel, QLineEdit, QTextEdit, QComboBox, QDateTimeEdit, 
                             QPushButton, QMessageBox, QSpinBox, QGroupBox)
from PyQt5.QtCore import Qt, QDateTime, pyqtSignal
from PyQt5.QtGui import QFont
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class PersonalEventDialog(QDialog):
    """Dialogue pour créer des événements personnels (formation, supervision, temps off, etc.)"""
    
    event_created = pyqtSignal(dict)  # Signal émis quand un événement est créé
    
    def __init__(self, parent=None, event_data=None):
        super().__init__(parent)
        self.event_data = event_data  # Si None, création d'un nouvel événement
        self.is_editing = event_data is not None
        self.init_ui()
        self.load_event_data()
    
    def init_ui(self):
        self.setWindowTitle("Modifier l'événement personnel" if self.is_editing else "Nouvel événement personnel")
        self.setModal(True)
        self.setMinimumWidth(500)
        
        layout = QVBoxLayout(self)
        
        # Titre
        title_label = QLabel("Créer un événement personnel" if not self.is_editing else "Modifier l'événement personnel")
        title_label.setFont(QFont("Arial", 12, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Formulaire
        form_group = QGroupBox("Détails de l'événement")
        form_layout = QFormLayout(form_group)
        
        # Type d'événement
        self.event_type_combo = QComboBox()
        self.event_type_combo.addItems([
            "Formation",
            "Supervision", 
            "Temps off",
            "Vacances",
            "Congé",
            "Réunion",
            "Conférence",
            "Autre"
        ])
        form_layout.addRow("Type d'événement :", self.event_type_combo)
        
        # Titre personnalisé
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Ex: Formation DBT, Supervision groupe, Jour de repos...")
        form_layout.addRow("Titre :", self.title_edit)
        
        # Date et heure de début
        self.start_datetime = QDateTimeEdit()
        self.start_datetime.setDateTime(QDateTime.currentDateTime())
        self.start_datetime.setDisplayFormat("dd/MM/yyyy hh:mm")
        form_layout.addRow("Date et heure de début :", self.start_datetime)
        
        # Durée
        duration_layout = QHBoxLayout()
        self.duration_hours = QSpinBox()
        self.duration_hours.setRange(0, 24)
        self.duration_hours.setValue(1)
        self.duration_minutes = QSpinBox()
        self.duration_minutes.setRange(0, 59)
        self.duration_minutes.setValue(0)
        
        duration_layout.addWidget(QLabel("Heures:"))
        duration_layout.addWidget(self.duration_hours)
        duration_layout.addWidget(QLabel("Minutes:"))
        duration_layout.addWidget(self.duration_minutes)
        form_layout.addRow("Durée :", duration_layout)
        
        # Description
        self.description_edit = QTextEdit()
        self.description_edit.setPlaceholderText("Description optionnelle de l'événement...")
        self.description_edit.setMaximumHeight(100)
        form_layout.addRow("Description :", self.description_edit)
        
        # Couleur de l'événement
        self.color_combo = QComboBox()
        self.color_combo.addItems([
            "🔵 Bleu (Formation)",
            "🟢 Vert (Supervision)",
            "🟡 Jaune (Temps off)",
            "🟠 Orange (Vacances)",
            "🔴 Rouge (Congé)",
            "🟣 Violet (Réunion)",
            "⚫ Gris (Autre)"
        ])
        form_layout.addRow("Couleur :", self.color_combo)
        
        layout.addWidget(form_group)
        
        # Boutons
        button_layout = QHBoxLayout()
        
        self.cancel_btn = QPushButton("Annuler")
        self.cancel_btn.clicked.connect(self.reject)
        
        self.save_btn = QPushButton("Modifier" if self.is_editing else "Créer")
        self.save_btn.clicked.connect(self.save_event)
        self.save_btn.setDefault(True)
        
        button_layout.addWidget(self.cancel_btn)
        button_layout.addWidget(self.save_btn)
        
        layout.addLayout(button_layout)
        
        # Connecter les changements pour auto-remplir le titre
        self.event_type_combo.currentTextChanged.connect(self.auto_fill_title)
        self.start_datetime.dateTimeChanged.connect(self.auto_fill_title)
    
    def auto_fill_title(self):
        """Auto-remplit le titre basé sur le type et la date"""
        if not self.title_edit.text():  # Seulement si le titre est vide
            event_type = self.event_type_combo.currentText()
            date = self.start_datetime.date().toString("dd/MM")
            
            if event_type == "Formation":
                self.title_edit.setText(f"Formation - {date}")
            elif event_type == "Supervision":
                self.title_edit.setText(f"Supervision - {date}")
            elif event_type == "Temps off":
                self.title_edit.setText(f"Temps off - {date}")
            elif event_type == "Vacances":
                self.title_edit.setText(f"Vacances - {date}")
            elif event_type == "Congé":
                self.title_edit.setText(f"Congé - {date}")
            elif event_type == "Réunion":
                self.title_edit.setText(f"Réunion - {date}")
            elif event_type == "Conférence":
                self.title_edit.setText(f"Conférence - {date}")
    
    def load_event_data(self):
        """Charge les données de l'événement si on est en mode édition"""
        if self.event_data:
            self.event_type_combo.setCurrentText(self.event_data.get('type', 'Autre'))
            self.title_edit.setText(self.event_data.get('title', ''))
            
            # Charger la date/heure de début
            start_time = self.event_data.get('start_time')
            if start_time:
                try:
                    if isinstance(start_time, str):
                        dt = datetime.fromisoformat(start_time)
                    else:
                        dt = start_time
                    self.start_datetime.setDateTime(QDateTime(dt))
                except:
                    self.start_datetime.setDateTime(QDateTime.currentDateTime())
            
            # Charger la durée
            duration = self.event_data.get('duration_minutes', 60)
            hours = duration // 60
            minutes = duration % 60
            self.duration_hours.setValue(hours)
            self.duration_minutes.setValue(minutes)
            
            # Charger la description
            self.description_edit.setPlainText(self.event_data.get('description', ''))
            
            # Charger la couleur
            color = self.event_data.get('color', '🔵 Bleu (Formation)')
            index = self.color_combo.findText(color)
            if index >= 0:
                self.color_combo.setCurrentIndex(index)
    
    def save_event(self):
        """Sauvegarde l'événement personnel"""
        # Validation
        title = self.title_edit.text().strip()
        if not title:
            QMessageBox.warning(self, "Erreur", "Veuillez saisir un titre pour l'événement.")
            return
        
        # Calculer la durée en minutes
        duration_minutes = (self.duration_hours.value() * 60) + self.duration_minutes.value()
        if duration_minutes <= 0:
            QMessageBox.warning(self, "Erreur", "La durée doit être supérieure à 0.")
            return
        
        # Calculer la date/heure de fin
        start_dt = self.start_datetime.dateTime().toPyDateTime()
        end_dt = start_dt + timedelta(minutes=duration_minutes)
        
        # Préparer les données de l'événement
        event_data = {
            'title': title,
            'type': self.event_type_combo.currentText(),
            'start_time': start_dt.isoformat(),
            'end_time': end_dt.isoformat(),
            'duration_minutes': duration_minutes,
            'description': self.description_edit.toPlainText().strip(),
            'color': self.color_combo.currentText(),
            'is_personal': True,
            'client_id': None,  # Pas de client pour les événements personnels
            'client_name': 'Événement personnel'
        }
        
        # Si on édite, ajouter l'ID
        if self.event_data and 'id' in self.event_data:
            event_data['id'] = self.event_data['id']
        
        # Émettre le signal
        self.event_created.emit(event_data)
        
        # Fermer le dialogue
        self.accept()
