# Fichier : modules/ui_calendar_widget.py
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QCalendarWidget, QListWidget, QListWidgetItem, QLabel
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QTextCharFormat, QColor, QFont
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class CalendarWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QHBoxLayout(self)
        
        self.calendar = QCalendarWidget()
        self.calendar.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
        
        self.appointments_list = QListWidget()
        self.appointments_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.appointments_list.setSelectionMode(QListWidget.SingleSelection)
        
        right_panel = QVBoxLayout()
        self.selected_date_label = QLabel()
        self.selected_date_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        right_panel.addWidget(self.selected_date_label)
        right_panel.addWidget(self.appointments_list)

        layout.addWidget(self.calendar, 1)
        layout.addLayout(right_panel, 1)
        
        self.update_selected_date_label(QDate.currentDate())

    def update_selected_date_label(self, date):
        self.selected_date_label.setText(f"Rendez-vous du {date.toString('dddd d MMMM yyyy')}")

    def update_appointments(self, appointments):
        self.appointments_list.clear()
        if not appointments:
            item = QListWidgetItem("Aucun rendez-vous pour cette date.")
            item.setFlags(item.flags() & ~Qt.ItemIsSelectable)
            self.appointments_list.addItem(item)
            return
            
        for appt in appointments:
            try:
                start_time_str = appt.get('start_time')
                end_time_str = appt.get('end_time')
                client_name = appt.get('client_name', 'Client inconnu')
                title = appt.get('title', 'Titre inconnu')
                appt_id = appt.get('id')

                if not all([start_time_str, end_time_str, appt_id is not None]):
                    logging.warning(f"Données de rendez-vous incomplètes ignorées : {appt}")
                    continue

                start_time = datetime.fromisoformat(start_time_str)
                end_time = datetime.fromisoformat(end_time_str)
                
                # Format amélioré avec icônes et mise en forme
                time_str = f"{start_time.strftime('%H:%M')} - {end_time.strftime('%H:%M')}"
                duration = int((end_time - start_time).total_seconds() / 60)
                
                item_text = f"🕐 {time_str} ({duration}min)\n👤 {client_name}\n📋 {title}"
                
                # Ajouter les notes si disponibles
                if appt.get('notes'):
                    notes = appt['notes'][:40] + "..." if len(appt['notes']) > 40 else appt['notes']
                    item_text += f"\n💬 {notes}"
                
                item = QListWidgetItem(item_text)
                item.setData(Qt.UserRole, appt_id)
                item.setFlags(item.flags() | Qt.ItemIsSelectable)
                self.appointments_list.addItem(item)

            except (ValueError, TypeError) as e:
                logging.error(f"Erreur traitement rendez-vous: {e}")
    
    def highlight_days_with_appointments(self, all_appointments):
        """Met en évidence les jours qui ont des rendez-vous et affiche les infos dans les blocs"""
        # Réinitialiser le formatage
        self.calendar.setDateTextFormat(QDate(), QTextCharFormat())
        
        if not all_appointments:
            return
        
        # Créer un format pour les jours avec rendez-vous
        appointment_format = QTextCharFormat()
        appointment_format.setBackground(QColor(173, 216, 230))  # Bleu clair
        appointment_format.setForeground(QColor(0, 0, 139))      # Bleu foncé
        appointment_format.setFontWeight(700)  # Gras
        
        # Grouper les rendez-vous par date
        appointments_by_date = {}
        for appt in all_appointments:
            try:
                start_time = datetime.fromisoformat(appt.get('start_time', ''))
                date_key = start_time.date()
                if date_key not in appointments_by_date:
                    appointments_by_date[date_key] = []
                appointments_by_date[date_key].append(appt)
            except (ValueError, TypeError):
                continue
        
        # Appliquer le formatage et les infos aux jours avec rendez-vous
        for date, appointments in appointments_by_date.items():
            qdate = QDate(date.year, date.month, date.day)
            
            # Trier les rendez-vous par heure
            sorted_appointments = sorted(appointments, key=lambda x: datetime.fromisoformat(x.get('start_time', '')))
            
            # Créer le texte à afficher dans le bloc de jour
            day_text = self._format_day_appointments(sorted_appointments)
            
            # Créer un format personnalisé avec le texte des rendez-vous
            custom_format = QTextCharFormat()
            custom_format.setBackground(QColor(173, 216, 230))  # Bleu clair
            custom_format.setForeground(QColor(0, 0, 139))      # Bleu foncé
            custom_format.setFontWeight(700)  # Gras
            
            # Appliquer le formatage
            self.calendar.setDateTextFormat(qdate, custom_format)
            
            # Stocker les informations des rendez-vous pour affichage personnalisé
            self._set_day_tooltip(qdate, day_text)
    
    def _format_day_appointments(self, appointments):
        """Formate les rendez-vous pour l'affichage dans le bloc de jour"""
        if not appointments:
            return ""
        
        # Limiter à 3 rendez-vous maximum pour éviter l'encombrement
        max_appointments = 3
        display_appointments = appointments[:max_appointments]
        
        formatted_text = []
        for appt in display_appointments:
            try:
                start_time = datetime.fromisoformat(appt.get('start_time', ''))
                client_name = appt.get('client_name', 'Client inconnu')
                title = appt.get('title', 'Consultation')
                
                # Format court : "HH:MM - Nom Client"
                time_str = start_time.strftime('%H:%M')
                # Tronquer le nom du client si trop long
                short_name = client_name[:12] + "..." if len(client_name) > 12 else client_name
                short_title = title[:8] + "..." if len(title) > 8 else title
                
                appointment_text = f"{time_str} - {short_name}"
                formatted_text.append(appointment_text)
                
            except (ValueError, TypeError):
                continue
        
        # Ajouter un indicateur s'il y a plus de rendez-vous
        if len(appointments) > max_appointments:
            formatted_text.append(f"... +{len(appointments) - max_appointments} autres")
        
        return "\n".join(formatted_text)
    
    def _set_day_tooltip(self, qdate, tooltip_text):
        """Définit un tooltip pour un jour avec les détails des rendez-vous"""
        # Note: QCalendarWidget ne supporte pas directement les tooltips personnalisés
        # On utilise une approche alternative en stockant les infos
        if not hasattr(self, '_day_tooltips'):
            self._day_tooltips = {}
        
        self._day_tooltips[qdate] = tooltip_text