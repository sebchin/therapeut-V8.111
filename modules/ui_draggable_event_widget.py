# Fichier : modules/ui_draggable_event_widget.py

from PyQt5.QtWidgets import (QLabel, QMenu, QMessageBox, QApplication, QWidget)
from PyQt5.QtCore import Qt, QMimeData, QPoint, pyqtSignal
from PyQt5.QtGui import QDrag, QCursor
import json
import logging

class DraggableEventWidget(QLabel):
    """Widget d'événement avec support drag & drop et menu contextuel"""
    
    # Signaux
    eventMoved = pyqtSignal(dict, dict)  # (event_data, new_position)
    eventModifyRequested = pyqtSignal(dict)  # (event_data)
    eventDeleteRequested = pyqtSignal(dict)  # (event_data)
    eventSelected = pyqtSignal(dict)  # (event_data)
    
    def __init__(self, event_data, text="", parent=None):
        super().__init__(text, parent)
        self.event_data = event_data
        self.drag_start_position = None
        self.is_selected = False
        
        # Configuration de base
        self.setMouseTracking(True)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setMinimumHeight(25)
        
        # Style de base avec effet hover
        self.apply_base_style()
        
    def apply_base_style(self):
        """Applique le style de base avec effet hover"""
        event_type = self.event_data.get('type', 'appointment')
        
        if event_type == 'therapist_event':
            # Événement thérapeute
            color = self.event_data.get('color', '#9370DB')
            base_style = f"""
                QLabel {{
                    background-color: {color};
                    color: white;
                    border-radius: 6px;
                    padding: 4px;
                    font-size: 9px;
                    font-weight: bold;
                    margin: 1px;
                    border: 2px solid {color};
                }}
                QLabel:hover {{
                    border: 2px solid #ffffff;
                    cursor: move;
                    transform: scale(1.02);
                }}
            """
        else:
            # Rendez-vous client
            from modules.ui_time_grid_agenda import TimeSlotWidget
            temp_slot = TimeSlotWidget(0)
            client_name = self.event_data.get('client_name', 'Client')
            color = temp_slot.get_client_color(client_name)
            
            base_style = f"""
                QLabel {{
                    background-color: {color};
                    color: white;
                    border-radius: 6px;
                    padding: 4px;
                    font-size: 9px;
                    font-weight: bold;
                    margin: 1px;
                    border: 2px solid {color};
                }}
                QLabel:hover {{
                    border: 2px solid #ffffff;
                    cursor: move;
                    transform: scale(1.02);
                }}
            """
        
        self.setStyleSheet(base_style)
    
    def update_selection_style(self):
        """Met à jour le style selon l'état de sélection"""
        current_style = self.styleSheet()
        
        if self.is_selected:
            # Ajouter une bordure de sélection plus visible
            new_style = current_style.replace(
                "border: 2px solid", 
                "border: 3px solid #FFD700; box-shadow: 0 0 10px rgba(255, 215, 0, 0.5); border: 2px solid"
            )
        else:
            # Retirer la bordure de sélection
            new_style = current_style.replace(
                "border: 3px solid #FFD700; box-shadow: 0 0 10px rgba(255, 215, 0, 0.5); border: 2px solid",
                "border: 2px solid"
            )
            
        self.setStyleSheet(new_style)
    
    def mousePressEvent(self, event):
        """Gère les clics de souris"""
        if event.button() == Qt.LeftButton:
            self.drag_start_position = event.pos()
            self.setCursor(Qt.ClosedHandCursor)
            
            # Sélectionner l'événement
            self.is_selected = True
            self.update_selection_style()
            self.eventSelected.emit(self.event_data)
            
        elif event.button() == Qt.RightButton:
            # Menu contextuel
            self.show_context_menu(event.globalPos())
            
        super().mousePressEvent(event)
    
    def mouseMoveEvent(self, event):
        """Gère le déplacement de la souris pour le drag & drop"""
        if not (event.buttons() & Qt.LeftButton):
            return
            
        if not self.drag_start_position:
            return
            
        # Vérifier si on a bougé suffisamment pour commencer le drag
        if ((event.pos() - self.drag_start_position).manhattanLength() < 
            QApplication.startDragDistance()):
            return
            
        self.start_drag()
    
    def mouseReleaseEvent(self, event):
        """Gère le relâchement de la souris"""
        self.setCursor(Qt.ArrowCursor)
        self.drag_start_position = None
        super().mouseReleaseEvent(event)
    
    def start_drag(self):
        """Démarre l'opération de glisser-déposer"""
        drag = QDrag(self)
        mimeData = QMimeData()
        
        # Stocker les données de l'événement
        drag_data = {
            'event_id': self.event_data['id'],
            'type': self.event_data.get('type', 'appointment'),
            'original_start': self.event_data['start_time'],
            'original_end': self.event_data['end_time'],
            'widget_id': id(self)  # Pour identifier le widget source
        }
        
        mimeData.setText(json.dumps(drag_data))
        drag.setMimeData(mimeData)
        
        # Créer une image de l'événement pendant le drag
        pixmap = self.grab()
        drag.setPixmap(pixmap)
        drag.setHotSpot(self.drag_start_position)
        
        # Exécuter le drag
        dropAction = drag.exec_(Qt.MoveAction)
        
        logging.info(f"Drag terminé pour événement {self.event_data['id']}: {dropAction}")
    
    def show_context_menu(self, global_pos):
        """Affiche le menu contextuel"""
        menu = QMenu(self)
        
        # Action Modifier
        modify_action = menu.addAction("✏️ Modifier")
        modify_action.triggered.connect(self.request_modify)
        
        # Action Supprimer
        delete_action = menu.addAction("🗑️ Supprimer")
        delete_action.triggered.connect(self.request_delete)
        
        # Action Copier (future fonctionnalité)
        copy_action = menu.addAction("📋 Copier")
        copy_action.setEnabled(False)  # Désactivé pour l'instant
        
        # Afficher le menu
        menu.exec_(global_pos)
    
    def request_modify(self):
        """Émet le signal de modification"""
        self.eventModifyRequested.emit(self.event_data)
    
    def request_delete(self):
        """Émet le signal de suppression après confirmation"""
        event_title = self.event_data.get('title', 'Événement sans titre')
        client_name = self.event_data.get('client_name', '')
        
        if client_name:
            message = f"Êtes-vous sûr de vouloir supprimer le rendez-vous :\n\n📋 {event_title}\n👤 {client_name}"
        else:
            message = f"Êtes-vous sûr de vouloir supprimer l'événement :\n\n📋 {event_title}"
        
        reply = QMessageBox.question(
            self,
            "Confirmer la suppression",
            message,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.eventDeleteRequested.emit(self.event_data)
    
    def deselect(self):
        """Désélectionne l'événement"""
        self.is_selected = False
        self.update_selection_style()


class DropTargetWidget(QWidget):
    """Widget qui peut recevoir les événements déplacés"""
    
    # Signal émis quand un événement est déposé
    eventDropped = pyqtSignal(dict, dict)  # (event_data, drop_info)
    
    def __init__(self, hour, day_index, parent=None):
        super().__init__(parent)
        self.hour = hour
        self.day_index = day_index
        self.setAcceptDrops(True)
        
        # Style de base
        self.setStyleSheet("""
            QWidget {
                border: 1px solid #ddd;
                min-height: 60px;
                background-color: white;
            }
            QWidget:hover {
                background-color: #f8f9fa;
            }
        """)
    
    def dragEnterEvent(self, event):
        """Vérifie si le drop est accepté"""
        if event.mimeData().hasText():
            try:
                data = json.loads(event.mimeData().text())
                if data.get('type') in ['appointment', 'therapist_event']:
                    event.acceptProposedAction()
                    self.show_drop_indicator(True)
                    return
            except:
                pass
        event.ignore()
    
    def dragMoveEvent(self, event):
        """Mise à jour pendant le déplacement"""
        if event.mimeData().hasText():
            try:
                data = json.loads(event.mimeData().text())
                if data.get('type') in ['appointment', 'therapist_event']:
                    event.acceptProposedAction()
                    return
            except:
                pass
        event.ignore()
    
    def dragLeaveEvent(self, event):
        """Masquer l'indicateur quand on sort de la zone"""
        self.show_drop_indicator(False)
    
    def dropEvent(self, event):
        """Traitement du drop - émettre le signal"""
        try:
            data = json.loads(event.mimeData().text())
            if data.get('type') in ['appointment', 'therapist_event']:
                
                drop_info = {
                    'hour': self.hour,
                    'day_index': self.day_index,
                    'position': event.pos()
                }
                
                self.eventDropped.emit(data, drop_info)
                event.acceptProposedAction()
                self.show_drop_indicator(False)
                return
                
        except Exception as e:
            logging.error(f"Erreur lors du drop: {e}")
        
        event.ignore()
    
    def show_drop_indicator(self, show):
        """Affiche/masque l'indicateur de drop"""
        if show:
            self.setStyleSheet("""
                QWidget {
                    border: 2px dashed #0078d4;
                    min-height: 60px;
                    background-color: rgba(0, 120, 212, 0.1);
                }
            """)
        else:
            self.setStyleSheet("""
                QWidget {
                    border: 1px solid #ddd;
                    min-height: 60px;
                    background-color: white;
                }
                QWidget:hover {
                    background-color: #f8f9fa;
                }
            """)