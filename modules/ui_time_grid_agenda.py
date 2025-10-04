# Fichier : modules/ui_time_grid_agenda.py

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, 
                            QLabel, QPushButton, QScrollArea, QFrame, QSizePolicy,
                            QMessageBox, QDialog, QFormLayout, QLineEdit, QDateTimeEdit,
                            QSpinBox, QTextEdit, QComboBox, QDialogButtonBox, QStackedLayout,
                            QCalendarWidget, QTableWidget, QTableWidgetItem, QHeaderView,
                            QDateEdit, QMenu, QGroupBox, QTimeEdit)
from PyQt5.QtCore import Qt, QTime, QDateTime, QDate, pyqtSignal, QPoint, QRect
from PyQt5.QtGui import QFont, QColor, QPalette, QPainter, QPen, QBrush, QRadialGradient
from datetime import datetime, timedelta, date
from modules.ui_custom_calendar_widget import CustomCalendarWidget
from modules.ui_personal_event_dialog import PersonalEventDialog
from modules.ui_draggable_event_widget import DraggableEventWidget, DropTargetWidget
from modules.ui_appointment_modification_dialog import AppointmentModificationDialog, TherapistEventModificationDialog
from modules.email_appointment_notification import show_appointment_notification
import hashlib
import logging
import json

class ClickableEventWidget(QLabel):
    """Widget d'événement cliquable pour la vue semaine"""
    
    eventSelected = pyqtSignal(dict)  # Signal émis quand l'événement est sélectionné
    eventDoubleClicked = pyqtSignal(dict)  # Signal émis lors du double-clic
    eventRightClicked = pyqtSignal(dict, QPoint)  # Signal émis lors du clic droit
    
    def __init__(self, event_data, text=""):
        super().__init__(text)
        self.event_data = event_data
        self.is_selected = False
        self.last_click_time = 0
        self.double_click_delay = 300
        
    def mousePressEvent(self, event):
        import time
        current_time = int(time.time() * 1000)
        
        if event.button() == Qt.LeftButton:
            # Vérifier si c'est un double-clic
            if current_time - self.last_click_time < self.double_click_delay:
                # Double-clic
                self.eventDoubleClicked.emit(self.event_data)
            else:
                # Clic simple - sélectionner l'événement
                self.is_selected = True
                self.update_style()
                self.eventSelected.emit(self.event_data)
            
            self.last_click_time = current_time
            
        elif event.button() == Qt.RightButton:
            if self.is_selected:
                # Clic droit sur événement sélectionné
                self.eventRightClicked.emit(self.event_data, event.globalPos())
        
        super().mousePressEvent(event)
    
    def update_style(self):
        """Met à jour le style selon l'état de sélection"""
        if self.is_selected:
            # Style sélectionné (bordure plus épaisse)
            current_style = self.styleSheet()
            if "border:" not in current_style:
                # Ajouter une bordure de sélection
                new_style = current_style.replace("}", "border: 2px solid #fff; }")
                self.setStyleSheet(new_style)
        else:
            # Style normal
            current_style = self.styleSheet()
            new_style = current_style.replace("border: 2px solid #fff;", "")
            self.setStyleSheet(new_style)
    
    def deselect(self):
        """Désélectionne l'événement"""
        self.is_selected = False
        self.update_style()

class TimeSelectorWidget(QWidget):
    """Widget simple de sélection d'heure"""
    
    time_changed = pyqtSignal(QTime)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        
    def init_ui(self):
        layout = QHBoxLayout(self)
        
        # Contrôles numériques
        controls_layout = QVBoxLayout()
        
        # Heure
        hour_layout = QHBoxLayout()
        hour_layout.addWidget(QLabel("Heure:"))
        self.hour_spinbox = QSpinBox()
        self.hour_spinbox.setRange(0, 23)
        self.hour_spinbox.setValue(QTime.currentTime().hour())
        self.hour_spinbox.valueChanged.connect(self.on_time_changed)
        hour_layout.addWidget(self.hour_spinbox)
        
        # Minutes
        minute_layout = QHBoxLayout()
        minute_layout.addWidget(QLabel("Minutes:"))
        self.minute_spinbox = QSpinBox()
        self.minute_spinbox.setRange(0, 59)
        self.minute_spinbox.setValue(QTime.currentTime().minute())
        self.minute_spinbox.valueChanged.connect(self.on_time_changed)
        minute_layout.addWidget(self.minute_spinbox)
        
        controls_layout.addLayout(hour_layout)
        controls_layout.addLayout(minute_layout)
        
        layout.addLayout(controls_layout)
        
    def on_time_changed(self):
        """Émet le signal quand l'heure change"""
        time = QTime(self.hour_spinbox.value(), self.minute_spinbox.value())
        self.time_changed.emit(time)
        
    def get_time(self):
        """Retourne l'heure sélectionnée"""
        return QTime(self.hour_spinbox.value(), self.minute_spinbox.value())
        
    def set_time(self, time):
        """Définit l'heure"""
        self.hour_spinbox.setValue(time.hour())
        self.minute_spinbox.setValue(time.minute())
        
    def get_selected_datetime(self, date):
        """Retourne un QDateTime avec la date fournie et l'heure sélectionnée"""
        from PyQt5.QtCore import QDateTime
        time = self.get_time()
        return QDateTime(date, time)

class TimeSlotWidget(QWidget):
    """Widget pour un créneau horaire dans l'agenda"""
    
    def __init__(self, hour, parent=None):
        super().__init__(parent)
        self.hour = hour
        self.events = []
        self.init_ui()
        
    def init_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(2, 2, 2, 2)
        self.layout.setSpacing(1)
        
        # Étiquette de l'heure
        hour_label = QLabel(f"{self.hour:02d}:00")
        hour_label.setStyleSheet("font-weight: bold; color: #666;")
        self.layout.addWidget(hour_label)
        
        # Zone des événements
        self.events_widget = QWidget()
        self.events_layout = QVBoxLayout(self.events_widget)
        self.events_layout.setContentsMargins(0, 0, 0, 0)
        self.events_layout.setSpacing(1)
        
        scroll = QScrollArea()
        scroll.setWidget(self.events_widget)
        scroll.setWidgetResizable(True)
        scroll.setMaximumHeight(100)
        self.layout.addWidget(scroll)
        
    def add_event(self, event_data):
        """Ajoute un événement au créneau"""
        self.events.append(event_data)
        
        # Créer le widget d'événement
        event_widget = QLabel()
        
        if event_data.get('is_personal', False):
            # Événement personnel du thérapeute
            text = f"Thérapeute\n{event_data.get('title', 'Événement')}"
            bg_color = "#8e44ad"  # Violet pour le thérapeute
        else:
            # Rendez-vous client
            client_name = event_data.get('client_name', 'Client')
            text = f"{client_name}\n{event_data.get('title', 'RDV')}"
            bg_color = self.get_client_color(client_name)
        
        event_widget.setText(text)
        event_widget.setStyleSheet(f"""
            QLabel {{
                background-color: {bg_color};
                color: white;
                border-radius: 4px;
                padding: 4px;
                font-size: 10px;
                font-weight: bold;
            }}
        """)
        event_widget.setAlignment(Qt.AlignCenter)
        event_widget.setMaximumHeight(30)
        
        self.events_layout.addWidget(event_widget)
        
    def get_client_color(self, client_name):
        """Génère une couleur unique et visible pour chaque client"""
        if not client_name:
            return "#e74c3c"  # Rouge vif par défaut
        
        # Palette de couleurs vives et contrastées
        colors = [
            "#e74c3c",  # Rouge vif
            "#3498db",  # Bleu vif
            "#2ecc71",  # Vert vif
            "#f39c12",  # Orange vif
            "#9b59b6",  # Violet vif
            "#1abc9c",  # Turquoise vif
            "#e67e22",  # Orange foncé
            "#34495e",  # Bleu-gris foncé
            "#f1c40f",  # Jaune vif
            "#e91e63",  # Rose vif
            "#00bcd4",  # Cyan vif
            "#ff5722",  # Rouge-orange vif
            "#795548",  # Marron
            "#607d8b",  # Bleu-gris
            "#ff9800",  # Orange ambré
        ]
        
        # Utiliser le hash du nom pour sélectionner une couleur
        hash_object = hashlib.md5(client_name.encode())
        color_index = int(hash_object.hexdigest(), 16) % len(colors)
        
        return colors[color_index]
        
    def clear_events(self):
        """Supprime tous les événements du créneau"""
        self.events.clear()
        for i in reversed(range(self.events_layout.count())):
            child = self.events_layout.itemAt(i).widget()
            if child:
                child.setParent(None)

class TimeGridAgenda(QWidget):
    """Widget principal de l'agenda avec vue temporelle"""
    
    # Signal émis lors de la création d'un événement personnel
    personal_event_created = pyqtSignal(dict)
    
    def __init__(self, db_manager=None, email_manager=None, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.email_manager = email_manager
        self.current_date = date.today()
        self.current_view = "mois"  # jour, semaine, mois (démarrer en vue mois)
        
        self.time_slots = {}  # Stockage des créneaux horaires
        
        # Variables pour la gestion des événements sélectionnés
        self.selected_event_widget = None
        self.selected_event_data = None
        
        self.init_ui()
        self.set_view("mois")  # Forcer l'affichage en vue mois au démarrage
        self.load_events()
        
    def init_ui(self):
        main_layout = QVBoxLayout(self)
        
        # Barre de navigation
        nav_layout = QHBoxLayout()
        
        # Boutons de vue
        self.day_btn = QPushButton("Jour")
        self.week_btn = QPushButton("Semaine")
        self.month_btn = QPushButton("Mois")
        
        self.day_btn.clicked.connect(lambda: self.set_view("jour"))
        self.week_btn.clicked.connect(lambda: self.set_view("semaine"))
        self.month_btn.clicked.connect(lambda: self.set_view("mois"))
        
        nav_layout.addWidget(self.day_btn)
        nav_layout.addWidget(self.week_btn)
        nav_layout.addWidget(self.month_btn)
        
        # Navigation de date
        nav_layout.addStretch()
        
        prev_btn = QPushButton("◀ Précédent")
        next_btn = QPushButton("Suivant ▶")
        
        prev_btn.clicked.connect(self.previous_period)
        next_btn.clicked.connect(self.next_period)
        
        nav_layout.addWidget(prev_btn)
        nav_layout.addWidget(next_btn)
        
        main_layout.addLayout(nav_layout)
        
        # Zone d'affichage principal
        self.stacked_layout = QStackedLayout()
        
        # Vue jour
        self.day_widget = self.create_day_view()
        self.stacked_layout.addWidget(self.day_widget)
        
        # Vue semaine
        self.week_widget = self.create_week_view()
        self.stacked_layout.addWidget(self.week_widget)
        
        # Vue mois
        self.month_widget = self.create_month_view()
        self.stacked_layout.addWidget(self.month_widget)
        
        main_layout.addLayout(self.stacked_layout)
        
        # SUPPRIMÉ: Section des prochains événements (maintenant dans la sidebar)
        # self.create_upcoming_events_section(main_layout)
        
        # Définir la vue par défaut
        self.set_view("jour")
        
    def create_day_view(self):
        """Crée la vue journalière"""
        day_widget = QWidget()
        layout = QVBoxLayout(day_widget)
        
        # Titre de la date
        self.day_title = QLabel()
        self.day_title.setAlignment(Qt.AlignCenter)
        self.day_title.setStyleSheet("font-size: 16px; font-weight: bold; margin: 10px;")
        layout.addWidget(self.day_title)
        
        # Grille horaire
        scroll = QScrollArea()
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        
        # Créer les créneaux horaires de 8h à 20h
        for hour in range(8, 21):
            time_slot = TimeSlotWidget(hour)
            self.time_slots[hour] = time_slot
            scroll_layout.addWidget(time_slot)
            
        scroll.setWidget(scroll_widget)
        scroll.setWidgetResizable(True)
        layout.addWidget(scroll)
        
        return day_widget
        
    def create_week_view(self):
        """Crée la vue semaine avec grille 5 jours"""
        week_widget = QWidget()
        layout = QVBoxLayout(week_widget)
        
        # Titre de la semaine
        self.week_title = QLabel()
        self.week_title.setAlignment(Qt.AlignCenter)
        self.week_title.setStyleSheet("font-size: 16px; font-weight: bold; margin: 10px;")
        layout.addWidget(self.week_title)
        
        # Grille semaine
        scroll = QScrollArea()
        scroll_widget = QWidget()
        main_grid_layout = QVBoxLayout(scroll_widget)
        
        # En-têtes des jours
        days_header = QHBoxLayout()
        days_header.addWidget(QLabel("Heure"))  # Colonne des heures
        
        # Stocker les labels des jours pour mise à jour dynamique
        self.week_day_labels = []
        days_names = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
        for day_name in days_names:
            day_label = QLabel(day_name)
            day_label.setAlignment(Qt.AlignCenter)
            day_label.setStyleSheet("font-weight: bold; padding: 10px; background-color: #f0f0f0;")
            days_header.addWidget(day_label)
            self.week_day_labels.append(day_label)
            
        main_grid_layout.addLayout(days_header)
        
        # Grille horaire pour la semaine avec support drag & drop
        self.week_time_slots = {}  # {(hour, day_index): QVBoxLayout}
        self.week_drop_zones = {}  # {(hour, day_index): DropTargetWidget}
        
        for hour in range(8, 21):
            hour_layout = QHBoxLayout()
            
            # Colonne de l'heure
            hour_label = QLabel(f"{hour:02d}:00")
            hour_label.setStyleSheet("font-weight: bold; color: #666; padding: 5px; min-width: 60px;")
            hour_label.setAlignment(Qt.AlignCenter)
            hour_layout.addWidget(hour_label)
            
            # Créneaux pour chaque jour avec support drag & drop
            for day_idx in range(7):  # Lundi à Dimanche
                # Créer une zone de drop
                drop_zone = DropTargetWidget(hour, day_idx)
                drop_zone.eventDropped.connect(self.handle_event_drop)
                
                slot_layout = QVBoxLayout(drop_zone)
                slot_layout.setContentsMargins(2, 2, 2, 2)
                slot_layout.setSpacing(1)
                
                self.week_time_slots[(hour, day_idx)] = slot_layout
                self.week_drop_zones[(hour, day_idx)] = drop_zone
                hour_layout.addWidget(drop_zone)
                
            main_grid_layout.addLayout(hour_layout)
            
        scroll.setWidget(scroll_widget)
        scroll.setWidgetResizable(True)
        layout.addWidget(scroll)
        
        return week_widget
        
    def create_month_view(self):
        """Crée la vue mois avec calendrier"""
        month_widget = QWidget()
        layout = QVBoxLayout(month_widget)
        
        # Titre du mois
        self.month_title = QLabel()
        self.month_title.setAlignment(Qt.AlignCenter)
        self.month_title.setStyleSheet("font-size: 18px; font-weight: bold; margin: 10px;")
        layout.addWidget(self.month_title)
        
        # Calendrier personnalisé avec pastilles
        self.calendar_widget = CustomCalendarWidget()
        # Configurer la synchronisation de navigation
        self.calendar_widget.set_parent_agenda(self)
        self.calendar_widget.dateSelected.connect(lambda qd: self.on_calendar_date_selected(qd))
        self.calendar_widget.dateDoubleClicked.connect(lambda qd: self.on_calendar_date_double_clicked(qd))
        self.calendar_widget.eventDeleteRequested.connect(self.on_event_delete_requested)
        self.calendar_widget.personalEventRequested.connect(self.create_personal_event)
        layout.addWidget(self.calendar_widget)
        
        # Zone d'informations sur les événements du jour sélectionné
        info_group = QGroupBox("Événements du jour sélectionné")
        info_layout = QVBoxLayout(info_group)
        
        self.selected_day_events = QLabel("Sélectionnez une date pour voir les événements")
        self.selected_day_events.setWordWrap(True)
        self.selected_day_events.setStyleSheet("padding: 10px; background-color: #f8f9fa; border-radius: 5px;")
        info_layout.addWidget(self.selected_day_events)
        
        layout.addWidget(info_group)
        
        return month_widget
        
    def create_upcoming_events_section(self, main_layout):
        """SUPPRIMÉ: Crée la section des prochains événements (maintenant dans la sidebar CabinetDashboard)"""
        # Cette méthode n'est plus utilisée car la section "Prochains Événements" 
        # a été déplacée vers la sidebar gauche du CabinetDashboard pour libérer 
        # de l'espace dans l'agenda principal
        pass
        
    def set_view(self, view):
        """Change la vue de l'agenda"""
        self.current_view = view
        
        # Mettre à jour les boutons
        self.day_btn.setStyleSheet("" if view != "jour" else "background-color: #3498db; color: white;")
        self.week_btn.setStyleSheet("" if view != "semaine" else "background-color: #3498db; color: white;")
        self.month_btn.setStyleSheet("" if view != "mois" else "background-color: #3498db; color: white;")
        
        # Changer la vue
        if view == "jour":
            self.stacked_layout.setCurrentIndex(0)
            self.update_day_title()
        elif view == "semaine":
            self.stacked_layout.setCurrentIndex(1)
            self.update_week_title()
        elif view == "mois":
            self.stacked_layout.setCurrentIndex(2)
            self.update_month_title()
            
        self.load_events()
        
    def update_day_title(self):
        """Met à jour le titre de la vue jour"""
        date_str = self.current_date.strftime("%A %d %B %Y")
        self.day_title.setText(date_str)
        
    def update_week_title(self):
        """Met à jour le titre de la vue semaine"""
        # Calculer le début et la fin de la semaine
        start_week = self.current_date - timedelta(days=self.current_date.weekday())
        end_week = start_week + timedelta(days=6)  # Dimanche
        
        week_str = f"Semaine du {start_week.strftime('%d %B')} au {end_week.strftime('%d %B %Y')}"
        self.week_title.setText(week_str)
        
        # Mettre à jour les en-têtes des jours avec les dates
        self.update_week_day_headers()
    
    def update_week_day_headers(self):
        """Met à jour les en-têtes des jours de la semaine avec les dates"""
        if not hasattr(self, 'week_day_labels'):
            return
            
        # Calculer le début de la semaine (lundi)
        start_week = self.current_date - timedelta(days=self.current_date.weekday())
        days_names = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
        
        for i, day_label in enumerate(self.week_day_labels):
            current_day = start_week + timedelta(days=i)
            day_name = days_names[i]
            day_date = current_day.strftime('%d/%m')
            
            # Texte avec nom du jour et date
            day_text = f"{day_name}\n{day_date}"
            day_label.setText(day_text)
        
    def update_month_title(self):
        """Met à jour le titre de la vue mois"""
        month_str = self.current_date.strftime("%B %Y")
        self.month_title.setText(month_str)
        
        # Mettre à jour le calendrier
        qdate = QDate(self.current_date.year, self.current_date.month, self.current_date.day)
        self.calendar_widget.selected_date = qdate
        # Mettre à jour l'affichage du calendrier pour refléter la nouvelle date
        self.calendar_widget.current_month = self.current_date.month
        self.calendar_widget.current_year = self.current_date.year
        self.calendar_widget.update_calendar()
        self.calendar_widget.update_selected_date_label(qdate)
        
    def previous_period(self):
        """Navigue vers la période précédente"""
        if self.current_view == "jour":
            self.current_date -= timedelta(days=1)
        elif self.current_view == "semaine":
            self.current_date -= timedelta(weeks=1)
        elif self.current_view == "mois":
            # Mois précédent
            if self.current_date.month == 1:
                self.current_date = self.current_date.replace(year=self.current_date.year-1, month=12)
            else:
                self.current_date = self.current_date.replace(month=self.current_date.month-1)
                
        if self.current_view == "jour":
            self.update_day_title()
        elif self.current_view == "semaine":
            self.update_week_title()
        elif self.current_view == "mois":
            self.update_month_title()
            
        self.load_events()
        
    def next_period(self):
        """Navigue vers la période suivante"""
        if self.current_view == "jour":
            self.current_date += timedelta(days=1)
        elif self.current_view == "semaine":
            self.current_date += timedelta(weeks=1)
        elif self.current_view == "mois":
            # Mois suivant
            if self.current_date.month == 12:
                self.current_date = self.current_date.replace(year=self.current_date.year+1, month=1)
            else:
                self.current_date = self.current_date.replace(month=self.current_date.month+1)
                
        if self.current_view == "jour":
            self.update_day_title()
        elif self.current_view == "semaine":
            self.update_week_title()
        elif self.current_view == "mois":
            self.update_month_title()
            
        self.load_events()
        
    def load_events(self):
        """Charge les événements selon la vue actuelle (temporairement simplifié pour debug)"""
        try:
            # Charger la vue courante
            if self.current_view == "jour":
                self.load_day_events()
            elif self.current_view == "semaine":
                self.load_week_events()
            elif self.current_view == "mois":
                self.load_month_events()

            # SUPPRIMÉ: Chargement prochains événements (maintenant dans sidebar)
            # try:
            #     self.load_upcoming_events()
            # except Exception:
            #     logging.exception("Erreur lors du chargement des prochains événements")
        except Exception as e:
            logging.error(f"Erreur load_events: {e}")
        
    def load_day_events(self):
        """Charge les événements pour la vue jour"""
        # Vider les créneaux existants
        for time_slot in self.time_slots.values():
            time_slot.clear_events()
            
        if not self.db_manager:
            return
            
        try:
            # Charger les rendez-vous clients
            conn = self.db_manager.get_connection()
            conn.row_factory = lambda cursor, row: dict(zip([col[0] for col in cursor.description], row))
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT a.*, c.name as client_name 
                FROM appointments a
                JOIN clients c ON a.client_id = c.id
                WHERE DATE(a.start_time) = ?
                ORDER BY a.start_time
            """, (self.current_date.strftime('%Y-%m-%d'),))
            
            appointments = cursor.fetchall()
            
            # Charger les événements thérapeute pour ce jour
            therapist_events = []
            try:
                therapist_events = self.db_manager.get_therapist_events_for_calendar(
                    self.current_date.strftime('%Y-%m-%d'), 
                    self.current_date.strftime('%Y-%m-%d')
                )
            except Exception:
                pass
            
            # Afficher les rendez-vous clients
            for appointment in appointments:
                start_dt = datetime.fromisoformat(appointment['start_time'])
                end_dt = datetime.fromisoformat(appointment['end_time'])
                
                # Calculer toutes les heures couvertes par le rendez-vous
                start_hour = start_dt.hour
                end_hour = end_dt.hour
                
                # Si l'événement se termine exactement à l'heure pile, ne pas inclure cette heure
                if end_dt.minute == 0:
                    end_hour -= 1
                
                # Ajouter l'événement à tous les créneaux horaires couverts
                for hour in range(start_hour, end_hour + 1):
                    if 8 <= hour <= 20 and hour in self.time_slots:
                        event_data = {
                            'title': appointment['title'],
                            'client_name': appointment['client_name'],
                            'start_time': start_dt.time(),
                            'is_personal': False,
                            'is_therapist_event': False
                        }
                        self.time_slots[hour].add_event(event_data)
            
            # Afficher les événements thérapeute avec leurs couleurs
            for tev in therapist_events:
                start_dt = datetime.fromisoformat(tev['start_time'])
                end_dt = datetime.fromisoformat(tev['end_time'])
                
                # Calculer toutes les heures couvertes par l'événement thérapeute
                start_hour = start_dt.hour
                end_hour = end_dt.hour
                
                # Si l'événement se termine exactement à l'heure pile, ne pas inclure cette heure
                if end_dt.minute == 0:
                    end_hour -= 1
                
                # Ajouter l'événement à tous les créneaux horaires couverts
                for hour in range(start_hour, end_hour + 1):
                    if 8 <= hour <= 20 and hour in self.time_slots:
                        event_data = {
                            'title': f"{tev['event_type']} - {tev['title']}",
                            'client_name': 'Thérapeute',
                            'start_time': start_dt.time(),
                            'is_personal': True,
                            'is_therapist_event': True,
                            'color': tev.get('color', '#9370DB'),
                            'event_type': tev['event_type']
                        }
                        self.time_slots[hour].add_event(event_data)
                    
        except Exception as e:
            logging.error(f"Erreur lors du chargement des événements jour: {e}")
            
    def load_week_events(self):
        """Charge les événements pour la vue semaine"""
        # Vider les créneaux existants
        for slot_layout in self.week_time_slots.values():
            for i in reversed(range(slot_layout.count())):
                child = slot_layout.itemAt(i).widget()
                if child:
                    child.setParent(None)
                    
        if not self.db_manager:
            return
            
        try:
            # Calculer le début et la fin de la semaine
            start_week = self.current_date - timedelta(days=self.current_date.weekday())
            end_week = start_week + timedelta(days=6)  # Dimanche
            
            conn = self.db_manager.get_connection()
            conn.row_factory = lambda cursor, row: dict(zip([col[0] for col in cursor.description], row))
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT a.*, c.name as client_name 
                FROM appointments a
                JOIN clients c ON a.client_id = c.id
                WHERE DATE(a.start_time) >= ? AND DATE(a.start_time) <= ?
                ORDER BY a.start_time
            """, (start_week.strftime('%Y-%m-%d'), end_week.strftime('%Y-%m-%d')))
            
            appointments = cursor.fetchall()
            
            # Charger les événements thérapeute pour la semaine
            therapist_events = []
            try:
                therapist_events = self.db_manager.get_therapist_events_for_calendar(
                    start_week.strftime('%Y-%m-%d'), end_week.strftime('%Y-%m-%d')
                )
            except Exception:
                pass
            
            # Traiter les rendez-vous clients
            for appointment in appointments:
                start_dt = datetime.fromisoformat(appointment['start_time'])
                end_dt = datetime.fromisoformat(appointment['end_time'])
                
                # Calculer les créneaux couverts
                start_hour = start_dt.hour
                end_hour = end_dt.hour
                if end_dt.minute == 0:
                    end_hour -= 1
                
                day_idx = (start_dt.date() - start_week).days
                
                # Créer un widget pour chaque heure couverte
                for hour in range(start_hour, end_hour + 1):
                    if 8 <= hour <= 20 and 0 <= day_idx <= 6 and (hour, day_idx) in self.week_time_slots:
                        # Créer le widget d'événement cliquable pour la semaine
                        client_name = appointment['client_name']
                        
                        # Préparer les données de l'événement
                        event_data = {
                            'id': appointment['id'],
                            'type': 'appointment',
                            'client_name': client_name,
                            'title': appointment.get('title', 'Rendez-vous'),
                            'start_time': appointment['start_time'],
                            'end_time': appointment['end_time'],
                            'date': start_dt.date()
                        }
                        
                        # Afficher l'heure seulement sur le premier créneau
                        if hour == start_hour:
                            text = f"{client_name}\n{start_dt.strftime('%H:%M')}"
                        else:
                            text = f"{client_name}\n(suite)"
                        
                        # Créer le widget glissable
                        event_widget = DraggableEventWidget(event_data, text)
                        
                        # Connecter les nouveaux signaux
                        event_widget.eventMoved.connect(self.handle_event_moved)
                        event_widget.eventModifyRequested.connect(self.handle_event_modify)
                        event_widget.eventDeleteRequested.connect(self.handle_event_delete)
                        event_widget.eventSelected.connect(self.on_week_event_selected)
                        
                        event_widget.setAlignment(Qt.AlignCenter)
                        event_widget.setMaximumHeight(25)
                        
                        self.week_time_slots[(hour, day_idx)].addWidget(event_widget)
            
            # Traiter les événements thérapeute
            for tev in therapist_events:
                start_dt = datetime.fromisoformat(tev['start_time'])
                end_dt = datetime.fromisoformat(tev['end_time'])
                
                # Calculer les créneaux couverts
                start_hour = start_dt.hour
                end_hour = end_dt.hour
                if end_dt.minute == 0:
                    end_hour -= 1
                
                day_idx = (start_dt.date() - start_week).days
                
                # Créer un widget pour chaque heure couverte
                for hour in range(start_hour, end_hour + 1):
                    if 8 <= hour <= 20 and 0 <= day_idx <= 6 and (hour, day_idx) in self.week_time_slots:
                        # Créer le widget d'événement thérapeute cliquable
                        event_type = tev.get('event_type', 'Événement')
                        color = tev.get('color', '#9370DB')
                        
                        # Préparer les données de l'événement thérapeute
                        event_data = {
                            'id': tev['id'],
                            'type': 'therapist_event',
                            'event_type': event_type,
                            'title': tev.get('title', event_type),
                            'start_time': tev['start_time'],
                            'end_time': tev['end_time'],
                            'color': color,
                            'date': start_dt.date()
                        }
                        
                        # Afficher l'heure seulement sur le premier créneau
                        if hour == start_hour:
                            text = f"🧘 {event_type}\n{start_dt.strftime('%H:%M')}"
                        else:
                            text = f"🧘 {event_type}\n(suite)"
                        
                        # Créer le widget glissable pour événement thérapeute
                        event_widget = DraggableEventWidget(event_data, text)
                        
                        # Connecter les nouveaux signaux
                        event_widget.eventMoved.connect(self.handle_event_moved)
                        event_widget.eventModifyRequested.connect(self.handle_event_modify)
                        event_widget.eventDeleteRequested.connect(self.handle_event_delete)
                        event_widget.eventSelected.connect(self.on_week_event_selected)
                        
                        event_widget.setAlignment(Qt.AlignCenter)
                        event_widget.setMaximumHeight(25)
                        
                        self.week_time_slots[(hour, day_idx)].addWidget(event_widget)
                    
        except Exception as e:
            logging.error(f"Erreur lors du chargement des événements semaine: {e}")
            
    def load_month_events(self):
        """Charge les événements pour la vue mois"""
        if not self.db_manager:
            return
            
        try:
            # Calculer le début et la fin du mois
            start_month = self.current_date.replace(day=1)
            if self.current_date.month == 12:
                end_month = start_month.replace(year=self.current_date.year+1, month=1) - timedelta(days=1)
            else:
                end_month = start_month.replace(month=self.current_date.month+1) - timedelta(days=1)
            
            conn = self.db_manager.get_connection()
            conn.row_factory = lambda cursor, row: dict(zip([col[0] for col in cursor.description], row))
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT a.*, c.name as client_name 
                FROM appointments a
                JOIN clients c ON a.client_id = c.id
                WHERE DATE(a.start_time) >= ? AND DATE(a.start_time) <= ?
                ORDER BY a.start_time
            """, (start_month.strftime('%Y-%m-%d'), end_month.strftime('%Y-%m-%d')))
            appointments = cursor.fetchall()

            # Charger aussi les événements personnels du mois
            personal = []
            try:
                personal = self.db_manager.get_personal_events(
                    start_month.strftime('%Y-%m-%d'), end_month.strftime('%Y-%m-%d')
                )
                # La structure est déjà correcte avec get_personal_events
            except Exception:
                pass
            
            # Alimenter la CustomCalendar avec tous les événements du mois
            by_date = {}
            # Ajouter les rendez-vous clients
            for a in appointments:
                try:
                    dt = datetime.fromisoformat(a['start_time']).date()
                    a['is_personal'] = False
                    a['is_therapist_event'] = False
                    by_date.setdefault(dt, []).append(a)
                except Exception:
                    continue
            # Ajouter les événements personnels
            for ev in personal:
                try:
                    dt = datetime.fromisoformat(ev['start_time']).date()
                    ev['is_therapist_event'] = False
                    by_date.setdefault(dt, []).append(ev)
                except Exception:
                    continue
            
            # Charger les événements thérapeute
            therapist_events = []
            try:
                therapist_events = self.db_manager.get_therapist_events_for_calendar(
                    start_month.strftime('%Y-%m-%d'), end_month.strftime('%Y-%m-%d')
                )
            except Exception:
                pass
                
            # Ajouter les événements thérapeute
            for tev in therapist_events:
                try:
                    dt = datetime.fromisoformat(tev['start_time']).date()
                    tev['is_personal'] = True  # Pour la compatibilité avec le système existant
                    tev['is_therapist_event'] = True
                    by_date.setdefault(dt, []).append(tev)
                except Exception:
                    continue
            # Appliquer dans le widget
            self.calendar_widget.appointments_by_date = by_date
            self.calendar_widget.update_calendar()
            self.calendar_widget.update_appointments_list()  # Mettre à jour la liste à droite
            
            # Mettre à jour les événements du jour actuellement sélectionné
            self.update_selected_day_events()
            
        except Exception as e:
            logging.error(f"Erreur lors du chargement des événements mois: {e}")
            
    def on_calendar_date_selected(self, qdate):
        """Gère le clic simple sur une date du calendrier - sélectionne juste le jour"""
        # Convertir QDate en date Python
        clicked_date = date(qdate.year(), qdate.month(), qdate.day())
        
        # Mettre à jour les événements du jour sélectionné (sans changer de vue)
        self.update_selected_day_events(clicked_date)
    
    def on_calendar_date_double_clicked(self, qdate):
        """Gère le double-clic sur une date du calendrier - bascule en vue jour"""
        # Convertir QDate en date Python
        clicked_date = date(qdate.year(), qdate.month(), qdate.day())
        
        # Changer la date courante et basculer en vue jour
        self.current_date = clicked_date
        self.set_view("jour")

    def on_event_delete_requested(self, payload: dict):
        """Suppression par clic gauche dans la liste: événement client ou personnel."""
        try:
            if not payload or 'id' not in payload:
                return
            if payload.get('is_personal'):
                self.db_manager.delete_personal_event(int(payload['id']))
            else:
                # Suppression d'un rendez-vous client
                self.db_manager.delete_appointment(int(payload['id']))
            self.refresh_current_view()
        except Exception:
            logging.exception("Suppression d'événement échouée")
        
    def update_selected_day_events(self, selected_date=None):
        """Met à jour l'affichage des événements du jour sélectionné"""
        if selected_date is None:
            selected_date = self.current_date
            
        if not self.db_manager:
            self.selected_day_events.setText("Aucune connexion à la base de données")
            return
            
        try:
            conn = self.db_manager.get_connection()
            conn.row_factory = lambda cursor, row: dict(zip([col[0] for col in cursor.description], row))
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT a.*, c.name as client_name 
                FROM appointments a
                JOIN clients c ON a.client_id = c.id
                WHERE DATE(a.start_time) = ?
                ORDER BY a.start_time
            """, (selected_date.strftime('%Y-%m-%d'),))
            
            appointments = cursor.fetchall()

            # Événements personnels du jour
            personal = []
            try:
                personal = self.db_manager.get_personal_events_for_date(selected_date.strftime('%Y-%m-%d'))
            except Exception:
                pass
            
            # Événements thérapeute du jour
            therapist_events = []
            try:
                therapist_events = self.db_manager.get_therapist_events_for_calendar(
                    selected_date.strftime('%Y-%m-%d'),
                    selected_date.strftime('%Y-%m-%d')
                )
            except Exception:
                pass
            
            has_events = appointments or personal or therapist_events
            
            if not has_events:
                self.selected_day_events.setText(f"Aucun événement le {selected_date.strftime('%d/%m/%Y')}")
            else:
                events_text = f"Événements du {selected_date.strftime('%d/%m/%Y')}:\n\n"
                
                # Ajouter les rendez-vous clients
                if appointments:
                    events_text += "📋 Rendez-vous clients:\n"
                    for appointment in appointments:
                        start_dt = datetime.fromisoformat(appointment['start_time'])
                        events_text += f"• {start_dt.strftime('%H:%M')} - {appointment['client_name']}: {appointment['title']}\n"
                
                # Ajouter les événements thérapeute
                if therapist_events:
                    if appointments:
                        events_text += "\n"
                    events_text += "🧘 Événements thérapeute:\n"
                    for tev in therapist_events:
                        start_dt = datetime.fromisoformat(tev['start_time'])
                        event_type = tev.get('event_type', 'Événement')
                        events_text += f"• {start_dt.strftime('%H:%M')} - {event_type}: {tev.get('title','')}\n"
                
                # Ajouter les événements personnels
                if personal:
                    if appointments or therapist_events:
                        events_text += "\n"
                    events_text += "📝 Événements personnels:\n"
                    for ev in personal:
                        start_dt = datetime.fromisoformat(ev['start_time'])
                        events_text += f"• {start_dt.strftime('%H:%M')} - {ev.get('name','Événement')}\n"
                
                self.selected_day_events.setText(events_text)
                
        except Exception as e:
            logging.error(f"Erreur lors de la mise à jour des événements du jour: {e}")
            self.selected_day_events.setText("Erreur lors du chargement des événements")
    
    def on_week_event_selected(self, event_data):
        """Gère la sélection d'un événement dans la vue semaine"""
        # Désélectionner l'événement précédent s'il y en a un
        if self.selected_event_widget:
            self.selected_event_widget.deselect()
        
        # Trouver le widget correspondant à cet événement
        for slot_layout in self.week_time_slots.values():
            for i in range(slot_layout.count()):
                widget = slot_layout.itemAt(i).widget()
                if isinstance(widget, ClickableEventWidget) and widget.event_data == event_data:
                    self.selected_event_widget = widget
                    self.selected_event_data = event_data
                    break
        
        # Mettre à jour l'affichage des événements du jour sélectionné
        if 'date' in event_data:
            self.update_selected_day_events(event_data['date'])
    
    def on_week_event_double_clicked(self, event_data):
        """Gère le double-clic sur un événement dans la vue semaine - bascule en vue jour"""
        if 'date' in event_data:
            # Changer la date courante et basculer en vue jour
            self.current_date = event_data['date']
            self.set_view("jour")
    
    def on_week_event_right_clicked(self, event_data, global_pos):
        """Gère le clic droit sur un événement sélectionné - affiche le menu contextuel"""
        # Créer le menu contextuel
        menu = QMenu(self)
        
        # Action Modifier
        modify_action = menu.addAction("Modifier")
        modify_action.triggered.connect(lambda: self.modify_selected_event(event_data))
        
        # Action Supprimer
        delete_action = menu.addAction("Supprimer")
        delete_action.triggered.connect(lambda: self.delete_selected_event(event_data))
        
        # Afficher le menu à la position de la souris
        menu.exec_(global_pos)
    
    def modify_selected_event(self, event_data):
        """Modifie l'événement sélectionné"""
        try:
            if event_data['type'] == 'appointment':
                # Ouvrir la boîte de dialogue de modification pour un rendez-vous client
                QMessageBox.information(self, "Modification", 
                                      f"Modification du rendez-vous avec {event_data['client_name']}\n"
                                      f"Cette fonctionnalité sera implémentée prochainement.")
            elif event_data['type'] == 'therapist_event':
                # Ouvrir la boîte de dialogue de modification pour un événement thérapeute
                QMessageBox.information(self, "Modification", 
                                      f"Modification de l'événement thérapeute: {event_data['event_type']}\n"
                                      f"Cette fonctionnalité sera implémentée prochainement.")
        except Exception as e:
            logging.error(f"Erreur lors de la modification de l'événement: {e}")
    
    def delete_selected_event(self, event_data):
        """Supprime l'événement sélectionné"""
        try:
            # Demander confirmation
            reply = QMessageBox.question(self, "Confirmer la suppression",
                                       f"Êtes-vous sûr de vouloir supprimer cet événement ?\n"
                                       f"{event_data.get('title', 'Événement sans titre')}",
                                       QMessageBox.Yes | QMessageBox.No,
                                       QMessageBox.No)
            
            if reply == QMessageBox.Yes:
                if event_data['type'] == 'appointment':
                    # Supprimer le rendez-vous client
                    self.db_manager.delete_appointment(event_data['id'])
                elif event_data['type'] == 'therapist_event':
                    # Supprimer l'événement thérapeute
                    self.db_manager.delete_personal_event(event_data['id'])
                
                # Recharger la vue
                self.load_events()
                
                # Désélectionner
                if self.selected_event_widget:
                    self.selected_event_widget = None
                    self.selected_event_data = None
                    
                QMessageBox.information(self, "Succès", "Événement supprimé avec succès.")
                
        except Exception as e:
            logging.error(f"Erreur lors de la suppression de l'événement: {e}")
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la suppression: {str(e)}")
            
    def load_upcoming_events(self):
        """SUPPRIMÉ: Charge les prochains événements (maintenant dans sidebar CabinetDashboard)"""
        # Cette méthode n'est plus utilisée car la section "Prochains Événements" 
        # a été déplacée vers la sidebar gauche du CabinetDashboard pour libérer 
        # de l'espace dans l'agenda principal
        pass
            
    def create_upcoming_tile(self, event_data, is_personal=False):
        """SUPPRIMÉ: Crée une tuile pour un événement à venir (maintenant dans sidebar CabinetDashboard)"""
        # Cette méthode n'est plus utilisée car la fonctionnalité a été déplacée 
        # vers la sidebar gauche du CabinetDashboard
        pass
        
    def refresh_current_view(self):
        """Rafraîchit la vue actuelle"""
        self.load_events()
        
    def create_personal_event(self):
        """Ouvre le dialogue pour créer un événement personnel"""
        dialog = PersonalEventDialog(self)
        dialog.event_created.connect(self.on_personal_event_created)
        dialog.exec_()
    
    def on_personal_event_created(self, event_data):
        """Gère la création d'un événement personnel"""
        try:
            # Ajouter l'événement à la base de données via le db_manager
            if hasattr(self, 'db_manager') and self.db_manager:
                # Créer l'événement personnel dans la base de données
                success = self.db_manager.add_personal_event(
                    title=event_data['title'],
                    start_time=event_data['start_time'],
                    end_time=event_data['end_time'],
                    description=event_data.get('description', ''),
                    event_type=event_data['type'],
                    color=event_data['color']
                )
                
                if success:
                    # Rafraîchir l'affichage
                    self.refresh_current_view()
                    
                    # Afficher un message de confirmation
                    from PyQt5.QtWidgets import QMessageBox
                    QMessageBox.information(self, "Succès", f"Événement '{event_data['title']}' créé avec succès.")
                else:
                    from PyQt5.QtWidgets import QMessageBox
                    QMessageBox.warning(self, "Erreur", "Impossible de créer l'événement.")
            else:
                from PyQt5.QtWidgets import QMessageBox
                QMessageBox.warning(self, "Erreur", "Gestionnaire de base de données non disponible.")
                
        except Exception as e:
            logging.error(f"Erreur lors de la création de l'événement personnel: {e}")
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la création de l'événement: {str(e)}")
    
    def handle_event_drop(self, drag_data, drop_info):
        """Gère le déplacement d'un événement par drag & drop"""
        try:
            logging.info(f"Drop événement: {drag_data} vers {drop_info}")
            
            # Calculer la nouvelle date/heure
            new_datetime = self.calculate_new_datetime(drop_info)
            if not new_datetime:
                QMessageBox.warning(self, "Erreur", "Impossible de calculer la nouvelle date/heure.")
                return
            
            # Récupérer les données complètes de l'événement
            event_id = drag_data['event_id']
            event_type = drag_data['type']
            
            if event_type == 'appointment':
                # Déplacer un rendez-vous client
                self.move_appointment(event_id, new_datetime, drag_data)
            elif event_type == 'therapist_event':
                # Déplacer un événement thérapeute
                self.move_therapist_event(event_id, new_datetime, drag_data)
                
        except Exception as e:
            logging.error(f"Erreur lors du drop: {e}")
            QMessageBox.critical(self, "Erreur", f"Erreur lors du déplacement: {str(e)}")
    
    def calculate_new_datetime(self, drop_info):
        """Calcule la nouvelle date/heure basée sur la position de drop"""
        try:
            hour = drop_info['hour']
            day_index = drop_info['day_index']
            
            # Calculer la date basée sur la vue actuelle
            if self.current_view == "semaine":
                # Calculer le début de la semaine (lundi)
                start_week = self.current_date - timedelta(days=self.current_date.weekday())
                target_date = start_week + timedelta(days=day_index)
            else:
                # Pour les autres vues, utiliser la date courante
                target_date = self.current_date
            
            # Créer le nouveau datetime (par défaut au début de l'heure)
            new_datetime = datetime.combine(target_date, datetime.min.time().replace(hour=hour, minute=0))
            
            return new_datetime
            
        except Exception as e:
            logging.error(f"Erreur calcul nouvelle datetime: {e}")
            return None
    
    def move_appointment(self, appointment_id, new_datetime, drag_data):
        """Déplace un rendez-vous client"""
        try:
            # Récupérer les données complètes du rendez-vous
            appointment = self.db_manager.get_appointment_by_id(appointment_id)
            if not appointment:
                QMessageBox.critical(self, "Erreur", "Rendez-vous introuvable.")
                return
            
            # Calculer la durée originale
            old_start = datetime.fromisoformat(appointment['start_time'])
            old_end = datetime.fromisoformat(appointment['end_time'])
            duration = old_end - old_start
            
            # Calculer la nouvelle heure de fin
            new_end_datetime = new_datetime + duration
            
            # Vérifier les conflits
            conflicts = self.db_manager.check_appointment_conflicts(
                new_datetime.isoformat(),
                new_end_datetime.isoformat(),
                exclude_id=appointment_id
            )
            
            if conflicts:
                reply = QMessageBox.question(self, "Conflit détecté",
                    f"Ce créneau horaire est déjà occupé par:\n"
                    f"• {conflicts[0]['title']}\n\n"
                    f"Voulez-vous continuer quand même ?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No)
                if reply == QMessageBox.No:
                    return
            
            # Mettre à jour en base de données
            success = self.db_manager.update_appointment_time(
                appointment_id,
                new_datetime.isoformat(),
                new_end_datetime.isoformat()
            )
            
            if success:
                # Proposer l'envoi d'email de notification
                client_data = self.db_manager.get_client_by_id(appointment['client_id'])
                if client_data and self.email_manager:
                    show_appointment_notification(
                        'moved',
                        {
                            'id': appointment_id,
                            'title': appointment['title'],
                            'start_time': new_datetime.isoformat(),
                            'end_time': new_end_datetime.isoformat()
                        },
                        client_data,
                        self.db_manager,
                        self.email_manager,
                        {
                            'start_time': appointment['start_time'],
                            'end_time': appointment['end_time']
                        },
                        self
                    )
                
                # Rafraîchir l'affichage
                self.load_events()
                
                QMessageBox.information(self, "Succès", 
                    f"Le rendez-vous a été déplacé au {new_datetime.strftime('%d/%m/%Y à %H:%M')}")
            else:
                QMessageBox.critical(self, "Erreur", "Impossible de déplacer le rendez-vous.")
                
        except Exception as e:
            logging.error(f"Erreur déplacement rendez-vous: {e}")
            QMessageBox.critical(self, "Erreur", f"Erreur lors du déplacement: {str(e)}")
    
    def move_therapist_event(self, event_id, new_datetime, drag_data):
        """Déplace un événement thérapeute"""
        try:
            # Récupérer les données complètes de l'événement
            event = self.db_manager.get_personal_event_by_id(event_id)
            if not event:
                QMessageBox.critical(self, "Erreur", "Événement introuvable.")
                return
            
            # Calculer la durée originale
            old_start = datetime.fromisoformat(event['start_time'])
            old_end = datetime.fromisoformat(event['end_time'])
            duration = old_end - old_start
            
            # Calculer la nouvelle heure de fin
            new_end_datetime = new_datetime + duration
            
            # Mettre à jour en base de données
            success = self.db_manager.update_personal_event_time(
                event_id,
                new_datetime.isoformat(),
                new_end_datetime.isoformat()
            )
            
            if success:
                # Rafraîchir l'affichage
                self.load_events()
                
                QMessageBox.information(self, "Succès", 
                    f"L'événement a été déplacé au {new_datetime.strftime('%d/%m/%Y à %H:%M')}")
            else:
                QMessageBox.critical(self, "Erreur", "Impossible de déplacer l'événement.")
                
        except Exception as e:
            logging.error(f"Erreur déplacement événement thérapeute: {e}")
            QMessageBox.critical(self, "Erreur", f"Erreur lors du déplacement: {str(e)}")
    
    def handle_event_modify(self, event_data):
        """Gère la demande de modification d'un événement"""
        try:
            if event_data['type'] == 'appointment':
                # Ouvrir le dialogue de modification pour rendez-vous
                dialog = AppointmentModificationDialog(event_data, self.db_manager, self)
                dialog.appointmentModified.connect(self.on_appointment_modified)
                dialog.exec_()
            elif event_data['type'] == 'therapist_event':
                # Ouvrir le dialogue de modification pour événement thérapeute
                dialog = TherapistEventModificationDialog(event_data, self.db_manager, self)
                dialog.eventModified.connect(self.on_therapist_event_modified)
                dialog.exec_()
                
        except Exception as e:
            logging.error(f"Erreur ouverture dialogue modification: {e}")
            QMessageBox.critical(self, "Erreur", f"Erreur lors de l'ouverture du dialogue: {str(e)}")
    
    def handle_event_delete(self, event_data):
        """Gère la demande de suppression d'un événement"""
        try:
            if event_data['type'] == 'appointment':
                # Supprimer le rendez-vous
                success = self.db_manager.delete_appointment(event_data['id'])
                if success:
                    # Proposer l'envoi d'email de notification
                    appointment = self.db_manager.get_appointment_by_id(event_data['id'])
                    if not appointment:  # Normal, il vient d'être supprimé
                        # Utiliser les données du widget
                        appointment = event_data
                    
                    # Récupérer les données client pour l'email
                    client_data = None
                    if 'client_id' in event_data:
                        client_data = self.db_manager.get_client_by_id(event_data['client_id'])
                    elif 'client_name' in event_data:
                        # Essayer de trouver le client par nom (moins fiable)
                        clients = self.db_manager.get_all_clients()
                        for client in clients:
                            if client['name'] == event_data['client_name']:
                                client_data = client
                                break
                    
                    if client_data and self.email_manager:
                        show_appointment_notification(
                            'deleted',
                            event_data,
                            client_data,
                            self.db_manager,
                            self.email_manager,
                            None,
                            self
                        )
                    
                    self.load_events()
                    QMessageBox.information(self, "Succès", "Rendez-vous supprimé avec succès.")
                else:
                    QMessageBox.critical(self, "Erreur", "Impossible de supprimer le rendez-vous.")
                    
            elif event_data['type'] == 'therapist_event':
                # Supprimer l'événement thérapeute
                success = self.db_manager.delete_personal_event(event_data['id'])
                if success:
                    self.load_events()
                    QMessageBox.information(self, "Succès", "Événement supprimé avec succès.")
                else:
                    QMessageBox.critical(self, "Erreur", "Impossible de supprimer l'événement.")
                    
        except Exception as e:
            logging.error(f"Erreur suppression événement: {e}")
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la suppression: {str(e)}")
    
    def on_appointment_modified(self, old_data, new_data):
        """Gère la notification après modification d'un rendez-vous"""
        try:
            # Proposer l'envoi d'email de notification
            appointment = self.db_manager.get_appointment_by_id(new_data['id'])
            if appointment:
                client_data = self.db_manager.get_client_by_id(appointment['client_id'])
                if client_data and self.email_manager:
                    show_appointment_notification(
                        'modified',
                        new_data,
                        client_data,
                        self.db_manager,
                        self.email_manager,
                        old_data,
                        self
                    )
            
            # Rafraîchir l'affichage
            self.load_events()
            
        except Exception as e:
            logging.error(f"Erreur après modification rendez-vous: {e}")
    
    def on_therapist_event_modified(self, old_data, new_data):
        """Gère la notification après modification d'un événement thérapeute"""
        try:
            # Rafraîchir l'affichage
            self.load_events()
            
        except Exception as e:
            logging.error(f"Erreur après modification événement thérapeute: {e}")
    
    def handle_event_moved(self, event_data, new_position):
        """Gère les événements déplacés (appelé par le signal eventMoved)"""
        # Cette méthode peut être utilisée pour des actions supplémentaires
        # après déplacement, mais la logique principale est dans handle_event_drop
        pass