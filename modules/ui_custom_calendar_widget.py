# modules/ui_custom_calendar_widget.py
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QCalendarWidget, 
                             QListWidget, QListWidgetItem, QLabel, QGridLayout, 
                             QPushButton, QScrollArea, QFrame)
from PyQt5.QtCore import Qt, QDate, pyqtSignal, QTimer
from PyQt5.QtGui import QTextCharFormat, QColor, QFont, QPainter, QPen, QBrush
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class CustomCalendarWidget(QWidget):
    """Widget calendrier personnalisé qui affiche les rendez-vous dans les blocs de jour"""
    
    dateSelected = pyqtSignal(QDate)  # Signal émis quand une date est sélectionnée
    dateDoubleClicked = pyqtSignal(QDate)  # Signal émis quand une date est double-cliquée
    eventDeleteRequested = pyqtSignal(dict)  # {id, is_personal}
    personalEventRequested = pyqtSignal()  # Signal émis pour créer un événement personnel
    
    def __init__(self):
        super().__init__()
        self.appointments_by_date = {}
        self.current_month = datetime.now().month
        self.current_year = datetime.now().year
        self.selected_date = QDate.currentDate()
        # Variables pour gérer les double-clics
        self.last_click_time = 0
        self.last_clicked_date = None
        self.double_click_delay = 300  # ms
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # En-tête avec navigation
        header_layout = QHBoxLayout()
        
        self.prev_month_btn = QPushButton("◀")
        self.prev_month_btn.clicked.connect(self.previous_month)
        self.prev_month_btn.setFixedSize(30, 30)
        
        self.month_year_label = QLabel()
        self.month_year_label.setAlignment(Qt.AlignCenter)
        self.month_year_label.setFont(QFont("Arial", 14, QFont.Bold))
        
        self.next_month_btn = QPushButton("▶")
        self.next_month_btn.clicked.connect(self.next_month)
        self.next_month_btn.setFixedSize(30, 30)
        
        header_layout.addWidget(self.prev_month_btn)
        header_layout.addWidget(self.month_year_label)
        header_layout.addWidget(self.next_month_btn)
        
        # Grille du calendrier
        self.calendar_grid = QGridLayout()
        self.calendar_grid.setSpacing(1)
        
        # En-têtes des jours de la semaine (plus petits)
        days = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
        for i, day in enumerate(days):
            day_label = QLabel(day)
            day_label.setAlignment(Qt.AlignCenter)
            day_label.setFont(QFont("Arial", 8, QFont.Bold))
            day_label.setStyleSheet("background-color: #f0f0f0; padding: 2px;")
            day_label.setFixedHeight(20)  # Hauteur réduite
            self.calendar_grid.addWidget(day_label, 0, i)
        
        # Créer les cellules du calendrier
        self.day_cells = []
        for week in range(6):  # Maximum 6 semaines
            for day in range(7):  # 7 jours
                cell = DayCell()
                cell.clicked.connect(self.on_day_clicked)
                self.calendar_grid.addWidget(cell, week + 1, day)
                self.day_cells.append(cell)
        
        # Panneau de détails à droite
        right_panel = QVBoxLayout()
        self.selected_date_label = QLabel()
        self.selected_date_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        right_panel.addWidget(self.selected_date_label)
        
        self.appointments_list = QListWidget()
        self.appointments_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.appointments_list.setSelectionMode(QListWidget.SingleSelection)
        self.appointments_list.itemClicked.connect(self.on_list_item_clicked)
        right_panel.addWidget(self.appointments_list)
        
        # Layout principal
        main_layout = QHBoxLayout()
        calendar_widget = QWidget()
        calendar_widget.setLayout(self.calendar_grid)
        main_layout.addWidget(calendar_widget, 2)
        main_layout.addLayout(right_panel, 1)
        
        layout.addLayout(header_layout)
        layout.addLayout(main_layout)
        
        self.update_calendar()
        self.update_selected_date_label(self.selected_date)

    def on_list_item_clicked(self, item):
        """Clic gauche sur une ligne = demande de suppression"""
        payload = item.data(Qt.UserRole)
        if isinstance(payload, dict) and 'id' in payload:
            self.eventDeleteRequested.emit(payload)
    
    def set_parent_agenda(self, parent_agenda):
        """Définit l'agenda parent pour synchroniser la navigation"""
        self.parent_agenda = parent_agenda
    
    def previous_month(self):
        """Passe au mois précédent - utilise l'agenda parent si disponible"""
        if hasattr(self, 'parent_agenda') and self.parent_agenda:
            self.parent_agenda.previous_period()
        else:
            # Méthode de fallback
            if self.current_month == 1:
                self.current_month = 12
                self.current_year -= 1
            else:
                self.current_month -= 1
            self.update_calendar()
    
    def next_month(self):
        """Passe au mois suivant - utilise l'agenda parent si disponible"""
        if hasattr(self, 'parent_agenda') and self.parent_agenda:
            self.parent_agenda.next_period()
        else:
            # Méthode de fallback
            if self.current_month == 12:
                self.current_month = 1
                self.current_year += 1
            else:
                self.current_month += 1
            self.update_calendar()
    

    def update_calendar(self):
        """Met à jour l'affichage du calendrier"""
        # Mettre à jour le label du mois/année
        month_names = [
            "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
            "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"
        ]
        self.month_year_label.setText(f"{month_names[self.current_month - 1]} {self.current_year}")
        
        # Calculer le premier jour du mois et le nombre de jours
        first_day = datetime(self.current_year, self.current_month, 1)
        if self.current_month == 12:
            next_month = datetime(self.current_year + 1, 1, 1)
        else:
            next_month = datetime(self.current_year, self.current_month + 1, 1)
        
        last_day = (next_month - timedelta(days=1)).day
        
        # Calculer le premier lundi du mois (ou du mois précédent si nécessaire)
        first_monday = first_day - timedelta(days=first_day.weekday())
        
        # Remplir les cellules
        current_date = first_monday
        for i, cell in enumerate(self.day_cells):
            if current_date.month == self.current_month:
                # Jour du mois courant
                cell.set_date(current_date.date(), is_current_month=True)
                cell.set_appointments(self.get_appointments_for_date(current_date.date()))
            else:
                # Jour du mois précédent/suivant
                cell.set_date(current_date.date(), is_current_month=False)
                cell.set_appointments([])
            
            current_date += timedelta(days=1)
    
    def get_appointments_for_date(self, date):
        """Récupère les rendez-vous pour une date donnée"""
        if hasattr(date, 'toPyDate'):
            date_key = date.toPyDate()
        else:
            # Si c'est déjà un objet date Python
            date_key = date
        return self.appointments_by_date.get(date_key, [])
    
    def on_day_clicked(self, date):
        """Gère le clic sur un jour (simple ou double)"""
        import time
        current_time = int(time.time() * 1000)  # temps en ms
        
        if hasattr(date, 'toPyDate'):
            clicked_qdate = date
        else:
            clicked_qdate = QDate(date)
        
        # Vérifier si c'est un double-clic
        if (self.last_clicked_date == clicked_qdate and 
            current_time - self.last_click_time < self.double_click_delay):
            # Double-clic détecté
            self.dateDoubleClicked.emit(clicked_qdate)
        else:
            # Clic simple - sélectionner le jour et mettre à jour l'affichage
            self.selected_date = clicked_qdate
            self.update_selected_date_label(self.selected_date)
            self.update_appointments_list()
            self.dateSelected.emit(self.selected_date)
        
        # Sauvegarder pour détecter le prochain double-clic
        self.last_clicked_date = clicked_qdate
        self.last_click_time = current_time
    
    def update_selected_date_label(self, date):
        """Met à jour le label de la date sélectionnée"""
        days_fr = {
            'Monday': 'Lundi', 'Tuesday': 'Mardi', 'Wednesday': 'Mercredi',
            'Thursday': 'Jeudi', 'Friday': 'Vendredi', 'Saturday': 'Samedi', 'Sunday': 'Dimanche'
        }
        months_fr = {
            'January': 'Janvier', 'February': 'Février', 'March': 'Mars', 'April': 'Avril',
            'May': 'Mai', 'June': 'Juin', 'July': 'Juillet', 'August': 'Août',
            'September': 'Septembre', 'October': 'Octobre', 'November': 'Novembre', 'December': 'Décembre'
        }
        
        date_str = date.toString('dddd d MMMM yyyy')
        for en, fr in days_fr.items():
            date_str = date_str.replace(en, fr)
        for en, fr in months_fr.items():
            date_str = date_str.replace(en, fr)
        
        # Afficher tous les rendez-vous du mois au lieu du jour
        month_name = date.toString('MMMM yyyy')
        # Traduire le mois en français
        for en, fr in months_fr.items():
            month_name = month_name.replace(en, fr)
        self.selected_date_label.setText(f"Tous les rendez-vous de {month_name}")
    
    def update_appointments_list(self):
        """Met à jour la liste des rendez-vous pour tout le mois affiché"""
        # Récupérer tous les rendez-vous du mois affiché (current_month/current_year)
        all_appointments = []
        
        # Parcourir tous les jours du mois pour récupérer tous les rendez-vous
        for date_key, appointments in self.appointments_by_date.items():
            # Convertir date_key en date Python si nécessaire
            if hasattr(date_key, 'toPyDate'):
                date_obj = date_key.toPyDate()
            elif hasattr(date_key, 'year') and hasattr(date_key, 'month'):
                date_obj = date_key
            else:
                continue
            
            # Vérifier si la date appartient au mois affiché
            if (hasattr(date_obj, 'month') and date_obj.month == self.current_month and 
                date_obj.year == self.current_year):
                all_appointments.extend(appointments)
        
        self.appointments_list.clear()
        
        if not all_appointments:
            item = QListWidgetItem("Aucun rendez-vous pour ce mois.")
            item.setFlags(item.flags() & ~Qt.ItemIsSelectable)
            self.appointments_list.addItem(item)
            return
        
        # Trier les rendez-vous par date et heure
        sorted_appointments = sorted(all_appointments, key=lambda x: datetime.fromisoformat(x.get('start_time', '')))
        
        for appt in sorted_appointments:
            try:
                start_time_str = appt.get('start_time')
                end_time_str = appt.get('end_time')
                client_name = appt.get('client_name', 'Client inconnu')
                title = appt.get('title', 'Titre inconnu')
                appt_id = appt.get('id')

                if not all([start_time_str, end_time_str, appt_id is not None]):
                    continue

                start_time = datetime.fromisoformat(start_time_str)
                end_time = datetime.fromisoformat(end_time_str)
                
                # Ajouter la date pour l'affichage mensuel
                date_str = start_time.strftime('%d/%m')
                time_str = f"{start_time.strftime('%H:%M')} - {end_time.strftime('%H:%M')}"
                duration = int((end_time - start_time).total_seconds() / 60)
                
                # Différencier les types d'événements
                if appt.get('is_therapist_event'):
                    event_type = appt.get('event_type', 'Événement')
                    item_text = f"📅 {date_str} - 🕐 {time_str} ({duration}min)\n🧘 Thérapeute - {event_type}\n� {title}"
                else:
                    item_text = f"📅 {date_str} - 🕐 {time_str} ({duration}min)\n�👤 {client_name}\n📋 {title}"
                
                if appt.get('notes'):
                    notes = appt['notes'][:40] + "..." if len(appt['notes']) > 40 else appt['notes']
                    item_text += f"\n💬 {notes}"
                
                item = QListWidgetItem(item_text)
                # Stocker les informations pour permettre la suppression côté parent
                item.setData(Qt.UserRole, {
                    'id': appt_id,
                    'is_personal': bool(appt.get('is_personal', False)),
                    'is_therapist_event': bool(appt.get('is_therapist_event', False))
                })
                
                # Colorer l'item selon le type
                if appt.get('is_therapist_event'):
                    color = appt.get('color', '#9370DB')
                    item.setBackground(QColor(color).lighter(180))
                elif appt.get('is_personal'):
                    item.setBackground(QColor('#8e44ad').lighter(180))
                else:
                    item.setBackground(QColor('#3498db').lighter(180))
                item.setFlags(item.flags() | Qt.ItemIsSelectable)
                self.appointments_list.addItem(item)

            except (ValueError, TypeError) as e:
                logging.error(f"Erreur traitement rendez-vous: {e}")
    
    def update_appointments(self, appointments):
        """Met à jour tous les rendez-vous"""
        self.appointments_by_date.clear()
        
        for appt in appointments:
            try:
                start_time = datetime.fromisoformat(appt.get('start_time', ''))
                date_key = start_time.date()
                if date_key not in self.appointments_by_date:
                    self.appointments_by_date[date_key] = []
                self.appointments_by_date[date_key].append(appt)
            except (ValueError, TypeError):
                continue
        
        self.update_calendar()
        self.update_appointments_list()


class DayCell(QFrame):
    """Cellule représentant un jour dans le calendrier"""
    
    clicked = pyqtSignal(QDate)
    
    def __init__(self):
        super().__init__()
        self.date = None
        self.is_current_month = True
        self.appointments = []
        self.is_selected = False
        self.setFixedSize(140, 100)  # Cases plus grandes
        self.setFrameStyle(QFrame.Box)
        self.setLineWidth(1)
        self.setStyleSheet("""
            DayCell {
                border: 1px solid #ddd;
                background-color: white;
            }
            DayCell:hover {
                background-color: #f0f0f0;
            }
        """)
    
    def set_date(self, date, is_current_month=True):
        """Définit la date de cette cellule"""
        self.date = date
        self.is_current_month = is_current_month
        self.update()
    
    def set_appointments(self, appointments):
        """Définit les rendez-vous pour cette cellule"""
        self.appointments = appointments
        self.update()
    
    def set_selected(self, selected):
        """Marque cette cellule comme sélectionnée"""
        self.is_selected = selected
        self.update()
    
    def paintEvent(self, event):
        """Dessine le contenu de la cellule"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Couleur de fond
        if self.is_selected:
            painter.fillRect(self.rect(), QColor(200, 220, 255))
        elif not self.is_current_month:
            painter.fillRect(self.rect(), QColor(240, 240, 240))
        else:
            painter.fillRect(self.rect(), QColor(255, 255, 255))
        
        # Bordure
        painter.setPen(QPen(QColor(200, 200, 200), 1))
        painter.drawRect(self.rect().adjusted(0, 0, -1, -1))
        
        if not self.date:
            return
        
        # Numéro du jour et mois (en haut à droite)
        if hasattr(self.date, 'day') and callable(self.date.day):
            day_number = self.date.day()
            month_number = self.date.month()
        elif hasattr(self.date, 'day'):
            day_number = self.date.day
            month_number = self.date.month
        else:
            day_number = 1
            month_number = 1
        
        # Couleurs selon le mois courant
        text_color = QColor(0, 0, 0) if self.is_current_month else QColor(150, 150, 150)
        painter.setPen(text_color)
        
        # Affichage du numéro du jour (gros)
        painter.setFont(QFont("Arial", 14, QFont.Bold))
        painter.drawText(self.rect().width() - 25, 18, str(day_number))
        
        # Affichage du mois (petit, sous le jour)
        month_names = ["", "Jan", "Fév", "Mar", "Avr", "Mai", "Jun", 
                      "Jul", "Aoû", "Sep", "Oct", "Nov", "Déc"]
        month_text = month_names[month_number] if month_number < len(month_names) else str(month_number)
        painter.setFont(QFont("Arial", 8))
        painter.drawText(self.rect().width() - 25, 30, month_text)
        
        # Pastilles colorées par événement (client = couleur client, perso = violet)
        if self.appointments:
            # Calculer une couleur par client
            def color_for_client(name: str) -> QColor:
                # Palette cohérente
                palette = [
                    QColor("#e74c3c"), QColor("#3498db"), QColor("#2ecc71"), QColor("#f39c12"),
                    QColor("#9b59b6"), QColor("#1abc9c"), QColor("#e67e22"), QColor("#34495e"),
                    QColor("#f1c40f"), QColor("#e91e63"), QColor("#00bcd4"), QColor("#ff5722"),
                    QColor("#795548"), QColor("#607d8b"), QColor("#ff9800")
                ]
                if not name:
                    return QColor("#e74c3c")
                import hashlib
                idx = int(hashlib.md5(name.encode()).hexdigest(), 16) % len(palette)
                return palette[idx]

            # Regrouper par client pour limiter le nombre de pastilles
            colors = []
            for appt in self.appointments:
                if appt.get('is_therapist_event'):
                    # Utiliser la couleur spécifique de l'événement thérapeute
                    event_color = appt.get('color', '#9370DB')
                    colors.append(QColor(event_color))
                elif appt.get('is_personal'):
                    colors.append(QColor("#8e44ad"))  # violet pour perso
                else:
                    colors.append(color_for_client(appt.get('client_name', '')))

            # Limiter à 8 pastilles
            max_dots = 8
            dots = colors[:max_dots]

            radius = 5
            spacing = 4
            total_width = len(dots) * (2 * radius) + (len(dots) - 1) * spacing
            start_x = max(4, (self.rect().width() - total_width) // 2)
            y = 26  # sous le numéro du jour

            for i, col in enumerate(dots):
                center_x = start_x + i * (2 * radius + spacing) + radius
                painter.setBrush(QBrush(col))
                painter.setPen(QPen(col))
                painter.drawEllipse(center_x - radius, y - radius, 2 * radius, 2 * radius)
            # Indicateur s'il y a plus d'événements
            if len(self.appointments) > max_dots:
                painter.setPen(QPen(QColor(120, 120, 120)))
                painter.setFont(QFont("Arial", 7))
                painter.drawText(4, y + 12, f"+{len(self.appointments) - max_dots}")
    
    def mousePressEvent(self, event):
        """Gère le clic sur la cellule"""
        if event.button() == Qt.LeftButton and self.date:
            if hasattr(self.date, 'toPyDate'):
                self.clicked.emit(self.date)
            else:
                # Convertir en QDate si nécessaire
                from PyQt5.QtCore import QDate
                qdate = QDate(self.date.year, self.date.month, self.date.day)
                self.clicked.emit(qdate)
        super().mousePressEvent(event)
