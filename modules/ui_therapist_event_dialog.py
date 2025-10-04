#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dialogue de création d'événements pour le thérapeute
Permet de créer des événements personnels (formation, supervision, vacances, etc.)
"""

from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTextEdit, QComboBox, QLineEdit,
                             QDateTimeEdit, QGroupBox, QFormLayout, QColorDialog)
from PyQt5.QtGui import QColor
from PyQt5.QtCore import QDateTime, QTime, Qt
from PyQt5.QtGui import QFont, QColor
from datetime import datetime, timedelta

class TherapistEventDialog(QDialog):
    """Dialogue pour créer des événements thérapeute"""
    
    # Types d'événements avec couleurs associées
    EVENT_TYPES = {
        'formation': {'label': '📚 Formation', 'color': '#3498db', 'description': 'Formation professionnelle'},
        'supervision': {'label': '👨‍🏫 Supervision', 'color': '#e74c3c', 'description': 'Séance de supervision'},
        'vacances': {'label': '🏖️ Vacances', 'color': '#f39c12', 'description': 'Période de vacances'},
        'temps_libre': {'label': '⏰ Temps libre', 'color': '#2ecc71', 'description': 'Temps personnel'},
        'seminaire': {'label': '🎓 Séminaire', 'color': '#9b59b6', 'description': 'Séminaire ou conférence'},
        'autre': {'label': '📝 Autre', 'color': '#95a5a6', 'description': 'Autre événement'}
    }
    
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.selected_color = None
        self.init_ui()
        
    def init_ui(self):
        """Initialise l'interface utilisateur"""
        self.setWindowTitle("Créer un événement thérapeute")
        self.setModal(True)
        self.resize(500, 600)
        
        layout = QVBoxLayout(self)
        
        # Titre
        title = QLabel("📅 Nouvel Événement Thérapeute")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #2c3e50; padding: 10px; background-color: #ecf0f1; border-radius: 5px; margin-bottom: 10px;")
        layout.addWidget(title)
        
        # Informations principales
        info_group = QGroupBox("📋 Informations de l'événement")
        info_layout = QFormLayout(info_group)
        
        # Type d'événement
        self.event_type_combo = QComboBox()
        for key, value in self.EVENT_TYPES.items():
            self.event_type_combo.addItem(value['label'], key)
        self.event_type_combo.currentTextChanged.connect(self.on_type_changed)
        info_layout.addRow("Type:", self.event_type_combo)
        
        # Titre personnalisé
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Titre de l'événement...")
        info_layout.addRow("Titre:", self.title_input)
        
        layout.addWidget(info_group)
        
        # Dates et heures
        datetime_group = QGroupBox("🕐 Horaires")
        datetime_layout = QFormLayout(datetime_group)
        
        # Date et heure de début
        start_layout = QHBoxLayout()
        self.start_datetime = QDateTimeEdit()
        # Définir une heure par défaut raisonnable (9h00 aujourd'hui)
        default_start = QDateTime.currentDateTime()
        default_start.setTime(QTime(9, 0))  # 9h00
        self.start_datetime.setDateTime(default_start)
        self.start_datetime.setDisplayFormat("dd/MM/yyyy hh:mm")
        self.start_datetime.setCalendarPopup(True)
        self.start_datetime.setTimeSpec(Qt.LocalTime)
        start_layout.addWidget(self.start_datetime)
        
        # Boutons d'heures rapides pour le début
        start_quick_hours = QHBoxLayout()
        for hour, label in [(8, "8h"), (9, "9h"), (14, "14h"), (16, "16h"), (18, "18h")]:
            btn = QPushButton(label)
            btn.setMaximumWidth(30)
            btn.clicked.connect(lambda checked, h=hour: self.set_start_hour(h))
            start_quick_hours.addWidget(btn)
        start_layout.addLayout(start_quick_hours)
        datetime_layout.addRow("Début:", start_layout)
        
        # Date et heure de fin
        end_layout = QHBoxLayout()
        self.end_datetime = QDateTimeEdit()
        # Définir une heure de fin par défaut (10h00 aujourd'hui)
        default_end = QDateTime.currentDateTime()
        default_end.setTime(QTime(10, 0))  # 10h00
        self.end_datetime.setDateTime(default_end)
        self.end_datetime.setDisplayFormat("dd/MM/yyyy hh:mm")
        self.end_datetime.setCalendarPopup(True)
        self.end_datetime.setTimeSpec(Qt.LocalTime)
        end_layout.addWidget(self.end_datetime)
        
        # Boutons d'heures rapides pour la fin
        end_quick_hours = QHBoxLayout()
        for hour, label in [(10, "10h"), (12, "12h"), (17, "17h"), (19, "19h"), (20, "20h")]:
            btn = QPushButton(label)
            btn.setMaximumWidth(30)
            btn.clicked.connect(lambda checked, h=hour: self.set_end_hour(h))
            end_quick_hours.addWidget(btn)
        end_layout.addLayout(end_quick_hours)
        datetime_layout.addRow("Fin:", end_layout)
        
        layout.addWidget(datetime_group)
        
        # Couleur
        color_group = QGroupBox("🎨 Apparence")
        color_layout = QHBoxLayout(color_group)
        
        color_layout.addWidget(QLabel("Couleur:"))
        self.color_button = QPushButton("Choisir une couleur")
        self.color_button.setStyleSheet("QPushButton { padding: 8px; border: 2px solid #bdc3c7; }")
        self.color_button.clicked.connect(self.choose_color)
        color_layout.addWidget(self.color_button)
        color_layout.addStretch()
        
        layout.addWidget(color_group)
        
        # Notes
        notes_group = QGroupBox("📝 Notes")
        notes_layout = QVBoxLayout(notes_group)
        
        self.notes_input = QTextEdit()
        self.notes_input.setPlaceholderText("Description ou notes supplémentaires...")
        self.notes_input.setMaximumHeight(100)
        notes_layout.addWidget(self.notes_input)
        
        layout.addWidget(notes_group)
        
        # Boutons
        buttons_layout = QHBoxLayout()
        
        self.create_button = QPushButton("✅ Créer l'événement")
        self.create_button.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                font-weight: bold;
                padding: 10px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #2ecc71;
            }
        """)
        self.create_button.clicked.connect(self.accept)
        
        self.cancel_button = QPushButton("❌ Annuler")
        self.cancel_button.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                font-weight: bold;
                padding: 10px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        self.cancel_button.clicked.connect(self.reject)
        
        buttons_layout.addWidget(self.create_button)
        buttons_layout.addWidget(self.cancel_button)
        
        layout.addLayout(buttons_layout)
        
        # Initialiser la couleur par défaut
        self.on_type_changed()
        
    def on_type_changed(self):
        """Met à jour la couleur par défaut selon le type sélectionné"""
        current_type = self.event_type_combo.currentData()
        if current_type and current_type in self.EVENT_TYPES:
            default_color = self.EVENT_TYPES[current_type]['color']
            self.selected_color = default_color
            self.update_color_button()
            
            # Mettre à jour le titre par défaut si vide
            if not self.title_input.text():
                default_title = self.EVENT_TYPES[current_type]['description']
                self.title_input.setText(default_title)
                
    def choose_color(self):
        """Ouvre le sélecteur de couleur"""
        color = QColorDialog.getColor(QColor(self.selected_color or "#3498db"), self)
        if color.isValid():
            self.selected_color = color.name()
            self.update_color_button()
            
    def update_color_button(self):
        """Met à jour l'apparence du bouton couleur"""
        if self.selected_color:
            self.color_button.setStyleSheet(f"""
                QPushButton {{
                    background-color: {self.selected_color};
                    color: white;
                    font-weight: bold;
                    padding: 8px;
                    border: 2px solid #2c3e50;
                    border-radius: 4px;
                }}
                QPushButton:hover {{
                    opacity: 0.8;
                }}
            """)
            self.color_button.setText(f"Couleur: {self.selected_color}")
    
    def set_start_hour(self, hour):
        """Définit l'heure de début"""
        current_datetime = self.start_datetime.dateTime()
        new_time = QTime(hour, 0)
        current_datetime.setTime(new_time)
        self.start_datetime.setDateTime(current_datetime)
        
        # Ajuster automatiquement l'heure de fin (+1 heure)
        end_datetime = current_datetime.addSecs(3600)  # +1 heure
        self.end_datetime.setDateTime(end_datetime)
    
    def set_end_hour(self, hour):
        """Définit l'heure de fin"""
        current_datetime = self.end_datetime.dateTime()
        new_time = QTime(hour, 0)
        current_datetime.setTime(new_time)
        self.end_datetime.setDateTime(current_datetime)
            
    def get_data(self):
        """Retourne les données saisies"""
        return {
            'type': self.event_type_combo.currentData(),
            'title': self.title_input.text() or self.EVENT_TYPES[self.event_type_combo.currentData()]['description'],
            'start_time': self.start_datetime.dateTime().toPyDateTime(),
            'end_time': self.end_datetime.dateTime().toPyDateTime(),
            'notes': self.notes_input.toPlainText(),
            'color': self.selected_color or '#3498db'
        }
        
    def accept(self):
        """Validation avant fermeture"""
        # Vérifier que les dates sont cohérentes
        if self.end_datetime.dateTime() <= self.start_datetime.dateTime():
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Erreur de dates", 
                              "La date de fin doit être postérieure à la date de début.")
            return
            
        # Vérifier qu'un titre existe
        if not self.title_input.text().strip():
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Titre requis", 
                              "Veuillez saisir un titre pour l'événement.")
            return
            
        super().accept()