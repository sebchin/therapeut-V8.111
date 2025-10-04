# modules/ui_debug_window.py
"""
Interface de debug pour visualiser les logs et les statistiques en temps réel.
"""

from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, 
                             QTextEdit, QTableWidget, QTableWidgetItem, QPushButton,
                             QLabel, QComboBox, QSpinBox, QCheckBox, QGroupBox,
                             QProgressBar, QSplitter, QTreeWidget, QTreeWidgetItem,
                             QHeaderView, QMessageBox, QFileDialog, QScrollArea, QWidget)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QThread, QMutex, QMutexLocker
from PyQt5.QtGui import QFont, QColor, QTextCharFormat, QSyntaxHighlighter
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any
import os
from pathlib import Path

from modules.debug_logger import debug_logger, get_debug_stats

class LogHighlighter(QSyntaxHighlighter):
    """Coloration syntaxique pour les logs."""
    
    def __init__(self, document):
        super().__init__(document)
        self.highlighting_rules = []
        
        # Format pour les erreurs
        error_format = QTextCharFormat()
        error_format.setForeground(QColor(255, 0, 0))  # Rouge
        error_format.setFontWeight(700)
        self.highlighting_rules.append((r'ERROR|CRITICAL|FATAL', error_format))
        
        # Format pour les warnings
        warning_format = QTextCharFormat()
        warning_format.setForeground(QColor(255, 165, 0))  # Orange
        warning_format.setFontWeight(600)
        self.highlighting_rules.append((r'WARNING|WARN', warning_format))
        
        # Format pour les infos
        info_format = QTextCharFormat()
        info_format.setForeground(QColor(0, 0, 255))  # Bleu
        self.highlighting_rules.append((r'INFO', info_format))
        
        # Format pour les debug
        debug_format = QTextCharFormat()
        debug_format.setForeground(QColor(128, 128, 128))  # Gris
        self.highlighting_rules.append((r'DEBUG', debug_format))
        
        # Format pour les timestamps
        timestamp_format = QTextCharFormat()
        timestamp_format.setForeground(QColor(0, 128, 0))  # Vert
        self.highlighting_rules.append((r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}', timestamp_format))
    
    def highlightBlock(self, text):
        for pattern, format in self.highlighting_rules:
            import re
            for match in re.finditer(pattern, text):
                start, end = match.span()
                self.setFormat(start, end - start, format)

class LogViewer(QTextEdit):
    """Widget pour afficher les logs avec coloration syntaxique."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setFont(QFont("Consolas", 9))
        
        # Configuration de la coloration syntaxique
        self.highlighter = LogHighlighter(self.document())
        
        # Configuration de l'affichage
        self.setLineWrapMode(QTextEdit.NoWrap)
        # Note: setMaximumBlockCount n'existe pas dans QTextEdit, on gère la limite manuellement
        
    def append_log(self, level: str, message: str, timestamp: str = None):
        """Ajoute un log avec coloration."""
        if timestamp is None:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        log_line = f"{timestamp} | {level:8s} | {message}\n"
        self.append(log_line)
        
        # Faire défiler vers le bas
        scrollbar = self.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

class PerformanceMonitorWidget(QWidget):
    """Widget pour afficher les statistiques de performance."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_stats)
        self.timer.start(2000)  # Mise à jour toutes les 2 secondes
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Statistiques générales
        stats_group = QGroupBox("Statistiques Générales")
        stats_layout = QVBoxLayout(stats_group)
        
        self.total_ops_label = QLabel("Opérations totales: 0")
        self.avg_duration_label = QLabel("Durée moyenne: 0.000s")
        self.max_duration_label = QLabel("Durée maximale: 0.000s")
        self.slow_ops_label = QLabel("Opérations lentes: 0")
        
        stats_layout.addWidget(self.total_ops_label)
        stats_layout.addWidget(self.avg_duration_label)
        stats_layout.addWidget(self.max_duration_label)
        stats_layout.addWidget(self.slow_ops_label)
        
        layout.addWidget(stats_group)
        
        # Table des opérations lentes
        slow_ops_group = QGroupBox("Opérations Lentes (>1s)")
        slow_ops_layout = QVBoxLayout(slow_ops_group)
        
        self.slow_ops_table = QTableWidget()
        self.slow_ops_table.setColumnCount(3)
        self.slow_ops_table.setHorizontalHeaderLabels(["Opération", "Durée (s)", "Thread"])
        self.slow_ops_table.horizontalHeader().setStretchLastSection(True)
        
        slow_ops_layout.addWidget(self.slow_ops_table)
        layout.addWidget(slow_ops_group)
        
    def update_stats(self):
        """Met à jour les statistiques de performance."""
        try:
            stats = get_debug_stats()
            perf_stats = stats.get('performance', {})
            slow_ops = stats.get('slow_operations', [])
            
            # Mise à jour des labels
            self.total_ops_label.setText(f"Opérations totales: {perf_stats.get('total_operations', 0)}")
            self.avg_duration_label.setText(f"Durée moyenne: {perf_stats.get('avg_duration', 0):.3f}s")
            self.max_duration_label.setText(f"Durée maximale: {perf_stats.get('max_duration', 0):.3f}s")
            self.slow_ops_label.setText(f"Opérations lentes: {perf_stats.get('slow_operations', 0)}")
            
            # Mise à jour du tableau des opérations lentes
            self.slow_ops_table.setRowCount(len(slow_ops))
            for i, op in enumerate(slow_ops):
                self.slow_ops_table.setItem(i, 0, QTableWidgetItem(op.get('name', '')))
                self.slow_ops_table.setItem(i, 1, QTableWidgetItem(f"{op.get('duration', 0):.3f}"))
                self.slow_ops_table.setItem(i, 2, QTableWidgetItem(str(op.get('thread_id', ''))))
                
        except Exception as e:
            print(f"Erreur mise à jour stats performance: {e}")

class SystemInfoWidget(QWidget):
    """Widget pour afficher les informations système."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_system_info)
        self.timer.start(5000)  # Mise à jour toutes les 5 secondes
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Informations système
        sys_group = QGroupBox("Informations Système")
        sys_layout = QVBoxLayout(sys_group)
        
        self.cpu_label = QLabel("CPU: 0%")
        self.memory_label = QLabel("Mémoire: 0 MB")
        self.threads_label = QLabel("Threads: 0")
        self.uptime_label = QLabel("Temps de fonctionnement: 0s")
        
        sys_layout.addWidget(self.cpu_label)
        sys_layout.addWidget(self.memory_label)
        sys_layout.addWidget(self.threads_label)
        sys_layout.addWidget(self.uptime_label)
        
        layout.addWidget(sys_group)
        
        # Barres de progression
        progress_group = QGroupBox("Utilisation des Ressources")
        progress_layout = QVBoxLayout(progress_group)
        
        self.cpu_progress = QProgressBar()
        self.cpu_progress.setRange(0, 100)
        self.cpu_progress.setFormat("CPU: %p%")
        
        self.memory_progress = QProgressBar()
        self.memory_progress.setRange(0, 100)
        self.memory_progress.setFormat("Mémoire: %p%")
        
        progress_layout.addWidget(self.cpu_progress)
        progress_layout.addWidget(self.memory_progress)
        
        layout.addWidget(progress_group)
        
        # Temps de démarrage
        self.start_time = time.time()
        
    def update_system_info(self):
        """Met à jour les informations système."""
        try:
            import psutil
            process = psutil.Process()
            
            # CPU
            cpu_percent = process.cpu_percent()
            self.cpu_label.setText(f"CPU: {cpu_percent:.1f}%")
            self.cpu_progress.setValue(int(cpu_percent))
            
            # Mémoire
            memory_info = process.memory_info()
            memory_mb = memory_info.rss / 1024 / 1024
            self.memory_label.setText(f"Mémoire: {memory_mb:.1f} MB")
            
            # Pourcentage de mémoire (approximatif)
            total_memory = psutil.virtual_memory().total
            memory_percent = (memory_info.rss / total_memory) * 100
            self.memory_progress.setValue(int(memory_percent))
            
            # Threads
            threads = process.num_threads()
            self.threads_label.setText(f"Threads: {threads}")
            
            # Uptime
            uptime = time.time() - self.start_time
            uptime_str = str(timedelta(seconds=int(uptime)))
            self.uptime_label.setText(f"Temps de fonctionnement: {uptime_str}")
            
        except Exception as e:
            print(f"Erreur mise à jour infos système: {e}")

class DebugWindow(QDialog):
    """Fenêtre principale de debug."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Debug - Gestionnaire Thérapeute")
        self.setGeometry(100, 100, 1200, 800)
        self.setModal(False)
        
        self.init_ui()
        self.setup_timers()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Barre d'outils
        toolbar_layout = QHBoxLayout()
        
        self.start_monitoring_btn = QPushButton("Démarrer Monitoring")
        self.start_monitoring_btn.clicked.connect(self.start_monitoring)
        
        self.stop_monitoring_btn = QPushButton("Arrêter Monitoring")
        self.stop_monitoring_btn.clicked.connect(self.stop_monitoring)
        self.stop_monitoring_btn.setEnabled(False)
        
        self.export_btn = QPushButton("Exporter Debug Info")
        self.export_btn.clicked.connect(self.export_debug_info)
        
        self.clear_logs_btn = QPushButton("Effacer Logs")
        self.clear_logs_btn.clicked.connect(self.clear_logs)
        
        toolbar_layout.addWidget(self.start_monitoring_btn)
        toolbar_layout.addWidget(self.stop_monitoring_btn)
        toolbar_layout.addWidget(self.export_btn)
        toolbar_layout.addWidget(self.clear_logs_btn)
        toolbar_layout.addStretch()
        
        layout.addLayout(toolbar_layout)
        
        # Onglets
        self.tabs = QTabWidget()
        
        # Onglet Logs
        logs_widget = QWidget()
        logs_layout = QVBoxLayout(logs_widget)
        
        # Contrôles pour les logs
        logs_controls = QHBoxLayout()
        
        self.log_level_combo = QComboBox()
        self.log_level_combo.addItems(["Tous", "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
        self.log_level_combo.currentTextChanged.connect(self.filter_logs)
        
        self.auto_scroll_check = QCheckBox("Défilement automatique")
        self.auto_scroll_check.setChecked(True)
        
        logs_controls.addWidget(QLabel("Niveau:"))
        logs_controls.addWidget(self.log_level_combo)
        logs_controls.addWidget(self.auto_scroll_check)
        logs_controls.addStretch()
        
        logs_layout.addLayout(logs_controls)
        
        # Zone de logs
        self.log_viewer = LogViewer()
        logs_layout.addWidget(self.log_viewer)
        
        self.tabs.addTab(logs_widget, "Logs")
        
        # Onglet Performance
        self.performance_widget = PerformanceMonitorWidget()
        self.tabs.addTab(self.performance_widget, "Performance")
        
        # Onglet Système
        self.system_widget = SystemInfoWidget()
        self.tabs.addTab(self.system_widget, "Système")
        
        layout.addWidget(self.tabs)
        
    def setup_timers(self):
        """Configure les timers pour la mise à jour automatique."""
        self.log_timer = QTimer()
        self.log_timer.timeout.connect(self.update_logs)
        self.log_timer.start(1000)  # Mise à jour toutes les secondes
        
    def start_monitoring(self):
        """Démarre le monitoring."""
        debug_logger.start_freeze_monitoring()
        self.start_monitoring_btn.setEnabled(False)
        self.stop_monitoring_btn.setEnabled(True)
        
    def stop_monitoring(self):
        """Arrête le monitoring."""
        debug_logger.stop_freeze_monitoring()
        self.start_monitoring_btn.setEnabled(True)
        self.stop_monitoring_btn.setEnabled(False)
        
    def update_logs(self):
        """Met à jour l'affichage des logs."""
        try:
            # Lecture asynchrone des logs pour éviter les freezes
            if hasattr(self, '_log_update_in_progress') and self._log_update_in_progress:
                return
                
            self._log_update_in_progress = True
            
            # Lire seulement les dernières lignes du fichier de log principal
            log_file = Path("logs/therapeute.log")
            if log_file.exists():
                try:
                    with open(log_file, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                        # Prendre seulement les 50 dernières lignes
                        recent_lines = lines[-50:] if len(lines) > 50 else lines
                        
                        for line in recent_lines:
                            if line.strip():
                                # Parser le log pour extraire le niveau et le message
                                parts = line.split(' | ', 4)
                                if len(parts) >= 4:
                                    timestamp = parts[0]
                                    level = parts[1].strip()
                                    module = parts[2].strip()
                                    message = parts[3].strip()
                                    
                                    self.log_viewer.append_log(level, f"[{module}] {message}", timestamp)
                except Exception as e:
                    self.log_viewer.append_log("ERROR", f"Erreur lecture logs: {e}")
            
            self._log_update_in_progress = False
            
        except Exception as e:
            print(f"Erreur mise à jour logs: {e}")
            self._log_update_in_progress = False
            
    def filter_logs(self, level: str):
        """Filtre les logs par niveau."""
        # Implémentation du filtrage
        pass
        
    def clear_logs(self):
        """Efface les logs affichés."""
        self.log_viewer.clear()
        
    def export_debug_info(self):
        """Exporte les informations de debug."""
        try:
            filepath, _ = QFileDialog.getSaveFileName(
                self, 
                "Exporter les informations de debug",
                f"debug_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                "Fichiers JSON (*.json)"
            )
            
            if filepath:
                exported_path = debug_logger.export_debug_info(filepath)
                QMessageBox.information(self, "Export réussi", 
                                      f"Informations de debug exportées vers:\n{exported_path}")
                
        except Exception as e:
            QMessageBox.critical(self, "Erreur d'export", f"Impossible d'exporter: {e}")

def show_debug_window(parent=None):
    """Affiche la fenêtre de debug."""
    window = DebugWindow(parent)
    window.show()
    return window
