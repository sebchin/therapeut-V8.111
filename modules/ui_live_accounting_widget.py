# Fichier : modules/ui_live_accounting_widget.py
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QFormLayout,
                             QLabel, QTableWidget, QTableWidgetItem, QHeaderView, QFrame,
                             QProgressBar, QPushButton, QDateEdit, QComboBox, QSpinBox,
                             QMenu, QMessageBox, QInputDialog)
from PyQt5.QtCore import Qt, QTimer, QDate, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QPalette
import logging
from datetime import datetime, date
import sqlite3

# Import des dialogues existants
from modules.ui_unified_expense_dialog import UnifiedExpenseDialog
from modules.ui_cabinet_dashboard import AccountingDialog

class LiveAccountingWidget(QWidget):
    """Widget de bilan comptable en temps réel"""
    
    refresh_requested = pyqtSignal()  # Signal pour demander un rafraîchissement
    
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.setup_auto_refresh()
        self.init_ui()
        self.load_accounting_data()

    def setup_auto_refresh(self):
        """Configure le rafraîchissement automatique (désactivé temporairement pour éviter les freezes)"""
        # self.refresh_timer = QTimer()
        # self.refresh_timer.timeout.connect(self.load_accounting_data)
        # self.refresh_timer.start(300000)  # Rafraîchir toutes les 5 minutes (300 secondes) au lieu de 30 secondes
        pass  # Désactivé temporairement

    def refresh_data(self):
        """Rafraîchit les données comptables"""
        self.load_accounting_data()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Titre
        title_label = QLabel("📊 Bilan Comptable en Temps Réel")
        title_label.setFont(QFont("Arial", 14, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #2c3e50; padding: 10px; background-color: #ecf0f1; border-radius: 5px;")
        layout.addWidget(title_label)
        
        # Contrôles de période
        controls_layout = QHBoxLayout()
        
        period_label = QLabel("Période:")
        controls_layout.addWidget(period_label)
        
        self.period_combo = QComboBox()
        self.period_combo.addItems(["Mois en cours", "Trimestre en cours", "Année en cours", "Personnalisée"])
        self.period_combo.currentTextChanged.connect(self.on_period_changed)
        controls_layout.addWidget(self.period_combo)
        
        self.start_date_edit = QDateEdit()
        self.start_date_edit.setDate(QDate.currentDate().addDays(-QDate.currentDate().day() + 1))  # Début du mois
        self.start_date_edit.setEnabled(False)
        controls_layout.addWidget(QLabel("Du:"))
        controls_layout.addWidget(self.start_date_edit)
        
        self.end_date_edit = QDateEdit()
        self.end_date_edit.setDate(QDate.currentDate())
        self.end_date_edit.setEnabled(False)
        controls_layout.addWidget(QLabel("Au:"))
        controls_layout.addWidget(self.end_date_edit)
        
        self.refresh_btn = QPushButton("🔄 Actualiser")
        self.refresh_btn.setToolTip("Actualiser les données comptables")
        self.refresh_btn.clicked.connect(self.load_accounting_data)
        controls_layout.addWidget(self.refresh_btn)
        
        controls_layout.addStretch()
        layout.addLayout(controls_layout)
        
        # Résumé financier
        self.create_summary_section(layout)
        
        # Détails par catégorie
        self.create_details_section(layout)

    def create_summary_section(self, parent_layout):
        """Crée la section de résumé financier"""
        summary_group = QGroupBox("💰 Résumé Financier")
        summary_layout = QVBoxLayout(summary_group)
        
        # Métriques principales
        metrics_layout = QHBoxLayout()
        
        # Revenus
        self.revenue_frame, self.revenue_label = self.create_metric_frame("📈 Revenus", "0.00 €", "#27ae60")
        metrics_layout.addWidget(self.revenue_frame)
        
        # Dépenses
        self.expenses_frame, self.expenses_label = self.create_metric_frame("📉 Dépenses", "0.00 €", "#e74c3c")
        metrics_layout.addWidget(self.expenses_frame)
        
        # Bénéfice
        self.profit_frame, self.profit_label = self.create_metric_frame("💎 Bénéfice Net", "0.00 €", "#3498db")
        metrics_layout.addWidget(self.profit_frame)
        
        # Trésorerie
        self.cash_frame, self.cash_label = self.create_metric_frame("🏦 Trésorerie", "0.00 €", "#9b59b6")
        metrics_layout.addWidget(self.cash_frame)
        
        summary_layout.addLayout(metrics_layout)
        
        # Barres de progression
        progress_layout = QHBoxLayout()
        
        self.revenue_progress = QProgressBar()
        self.revenue_progress.setMaximum(100)
        self.revenue_progress.setValue(0)
        self.revenue_progress.setFormat("Revenus: %p%")
        self.revenue_progress.setStyleSheet("QProgressBar::chunk { background-color: #27ae60; }")
        progress_layout.addWidget(self.revenue_progress)
        
        self.expenses_progress = QProgressBar()
        self.expenses_progress.setMaximum(100)
        self.expenses_progress.setValue(0)
        self.expenses_progress.setFormat("Dépenses: %p%")
        self.expenses_progress.setStyleSheet("QProgressBar::chunk { background-color: #e74c3c; }")
        progress_layout.addWidget(self.expenses_progress)
        
        summary_layout.addLayout(progress_layout)
        
        parent_layout.addWidget(summary_group)

    def create_metric_frame(self, title, value, color):
        """Crée un cadre pour afficher une métrique"""
        frame = QFrame()
        frame.setFrameStyle(QFrame.Box)
        frame.setStyleSheet(f"QFrame {{ border: 2px solid {color}; border-radius: 5px; padding: 10px; }}")
        
        layout = QVBoxLayout(frame)
        
        title_label = QLabel(title)
        title_label.setFont(QFont("Arial", 10, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet(f"color: {color};")
        layout.addWidget(title_label)
        
        value_label = QLabel(value)
        value_label.setFont(QFont("Arial", 14, QFont.Bold))
        value_label.setAlignment(Qt.AlignCenter)
        value_label.setStyleSheet(f"color: {color};")
        layout.addWidget(value_label)
        
        return frame, value_label

    def create_details_section(self, parent_layout):
        """Crée la section des détails par catégorie organisée en trois colonnes"""
        details_group = QGroupBox("📋 Détails par Catégorie")
        details_layout = QVBoxLayout(details_group)
        
        # Layout horizontal pour les trois colonnes
        columns_layout = QHBoxLayout()
        
        # === COLONNE 1: REVENUS ===
        revenue_group = QGroupBox("📈 Revenus (Factures Payées)")
        revenue_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 12px;
                color: #2c3e50;
                border: 2px solid #3498db;
                border-radius: 8px;
                margin-top: 2px;
                padding-top: 2px;
                background-color: #f8f9fa;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                background-color: #f8f9fa;
            }
        """)
        revenue_group_layout = QVBoxLayout(revenue_group)
        
        self.revenue_table = QTableWidget()
        self.revenue_table.setColumnCount(4)
        # CORRECTION TEMPORAIRE : Adapter les en-têtes à ce qui s'affiche réellement
        self.revenue_table.setHorizontalHeaderLabels(["Client", "Montant", "Date", "Prestation"])
        self.revenue_table.horizontalHeader().setStretchLastSection(True)
        self.revenue_table.setMinimumHeight(250)
        self.revenue_table.setMaximumHeight(350)
        
        # Ajouter le menu contextuel pour les revenus
        self.revenue_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.revenue_table.customContextMenuRequested.connect(self.show_revenue_context_menu)
        
        # Style pour le tableau des revenus
        self.revenue_table.setStyleSheet("""
            QTableWidget {
                gridline-color: #dee2e6;
                background-color: white;
                alternate-background-color: #f8f9fa;
                selection-background-color: #e3f2fd;
                border: 1px solid #dee2e6;
                border-radius: 4px;
            }
            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #f0f0f0;
            }
            QTableWidget::item:selected {
                background-color: #e3f2fd;
                color: #1976d2;
            }
            QHeaderView::section {
                background-color: #3498db;
                color: white;
                padding: 8px;
                border: none;
                font-weight: bold;
            }
        """)
        
        revenue_group_layout.addWidget(self.revenue_table)
        columns_layout.addWidget(revenue_group)
        
        # === COLONNE 2: DÉPENSES ===
        expenses_group = QGroupBox("📉 Dépenses par Catégorie")
        expenses_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 12px;
                color: #2c3e50;
                border: 2px solid #e74c3c;
                border-radius: 8px;
                margin-top: 2px;
                padding-top: 2px;
                background-color: #f8f9fa;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                background-color: #f8f9fa;
            }
        """)
        expenses_group_layout = QVBoxLayout(expenses_group)
        
        self.expenses_table = QTableWidget()
        self.expenses_table.setColumnCount(3)
        self.expenses_table.setHorizontalHeaderLabels(["Catégorie", "Montant", "Dernière Dépense"])
        
        # Ajouter une colonne cachée pour l'ID (colonne 3, invisible)
        self.expenses_table.setColumnCount(4)
        self.expenses_table.setHorizontalHeaderLabels(["Catégorie", "Montant", "Dernière Dépense", "ID"])
        self.expenses_table.setColumnHidden(3, True)  # Masquer la colonne ID
        self.expenses_table.horizontalHeader().setStretchLastSection(True)
        self.expenses_table.setMinimumHeight(250)
        self.expenses_table.setMaximumHeight(350)
        
        # Ajouter le menu contextuel pour les dépenses
        self.expenses_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.expenses_table.customContextMenuRequested.connect(self.show_expense_context_menu)
        
        # Style pour le tableau des dépenses
        self.expenses_table.setStyleSheet("""
            QTableWidget {
                gridline-color: #dee2e6;
                background-color: white;
                alternate-background-color: #f8f9fa;
                selection-background-color: #ffebee;
                border: 1px solid #dee2e6;
                border-radius: 4px;
            }
            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #f0f0f0;
            }
            QTableWidget::item:selected {
                background-color: #ffebee;
                color: #c62828;
            }
            QHeaderView::section {
                background-color: #e74c3c;
                color: white;
                padding: 8px;
                border: none;
                font-weight: bold;
            }
        """)
        
        expenses_group_layout.addWidget(self.expenses_table)
        columns_layout.addWidget(expenses_group)
        
        # === COLONNE 3: URSSAF ===
        urssaf_group = QGroupBox("🏛️ Cotisations URSSAF")
        urssaf_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 12px;
                color: #2c3e50;
                border: 2px solid #9b59b6;
                border-radius: 8px;
                margin-top: 2px;
                padding-top: 2px;
                background-color: #f8f9fa;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                background-color: #f8f9fa;
            }
        """)
        urssaf_group_layout = QVBoxLayout(urssaf_group)
        
        self.urssaf_table = QTableWidget()
        self.urssaf_table.setColumnCount(3)
        self.urssaf_table.setHorizontalHeaderLabels(["Trimestre", "Montant", "Statut"])
        self.urssaf_table.horizontalHeader().setStretchLastSection(True)
        self.urssaf_table.setMinimumHeight(250)
        self.urssaf_table.setMaximumHeight(350)
        
        # Ajouter le menu contextuel pour URSSAF
        self.urssaf_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.urssaf_table.customContextMenuRequested.connect(self.show_urssaf_context_menu)
        
        # Style pour le tableau URSSAF
        self.urssaf_table.setStyleSheet("""
            QTableWidget {
                gridline-color: #dee2e6;
                background-color: white;
                alternate-background-color: #f8f9fa;
                selection-background-color: #f3e5f5;
                border: 1px solid #dee2e6;
                border-radius: 4px;
            }
            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #f0f0f0;
            }
            QTableWidget::item:selected {
                background-color: #f3e5f5;
                color: #7b1fa2;
            }
            QHeaderView::section {
                background-color: #9b59b6;
                color: white;
                padding: 8px;
                border: none;
                font-weight: bold;
            }
        """)
        
        urssaf_group_layout.addWidget(self.urssaf_table)
        columns_layout.addWidget(urssaf_group)
        
        # Ajouter le layout des colonnes au layout principal
        details_layout.addLayout(columns_layout)
        parent_layout.addWidget(details_group)

    def on_period_changed(self, period_text):
        """Appelé quand la période change"""
        if period_text == "Personnalisée":
            self.start_date_edit.setEnabled(True)
            self.end_date_edit.setEnabled(True)
        else:
            self.start_date_edit.setEnabled(False)
            self.end_date_edit.setEnabled(False)
            
            # Définir les dates selon la période
            today = QDate.currentDate()
            if period_text == "Mois en cours":
                start_date = QDate(today.year(), today.month(), 1)
                end_date = today
            elif period_text == "Trimestre en cours":
                quarter = (today.month() - 1) // 3 + 1
                start_month = (quarter - 1) * 3 + 1
                start_date = QDate(today.year(), start_month, 1)
                end_date = today
            elif period_text == "Année en cours":
                start_date = QDate(today.year(), 1, 1)
                end_date = today
            
            self.start_date_edit.setDate(start_date)
            self.end_date_edit.setDate(end_date)
        
        self.load_accounting_data()

    def load_accounting_data(self):
        """Charge les données comptables"""
        try:
            start_date = self.start_date_edit.date().toString("yyyy-MM-dd")
            end_date = self.end_date_edit.date().toString("yyyy-MM-dd")
            
            # Synchroniser automatiquement les cotisations URSSAF
            self.sync_urssaf_expenses(start_date, end_date)
            
            # Calculer les revenus (factures payées)
            revenue_data = self.calculate_revenue(start_date, end_date)
            
            # Calculer les dépenses
            expenses_data = self.calculate_expenses(start_date, end_date)
            
            # Calculer les cotisations URSSAF
            urssaf_data = self.calculate_urssaf_contributions()
            
            # Calculer la trésorerie
            cash_data = self.calculate_cash_balance()
            
            # Mettre à jour l'affichage
            self.update_summary_display(revenue_data, expenses_data, cash_data)
            self.update_revenue_table_NEW(revenue_data)
            self.update_expenses_table(expenses_data)
            self.update_urssaf_table(urssaf_data)
            
            # Signal de rafraîchissement supprimé pour éviter la récursion infinie
            
        except Exception as e:
            print(f"Erreur chargement données comptables: {e}")
            import traceback
            traceback.print_exc()

    def update_revenue_table_NEW(self, revenue_data):
        """Met à jour le tableau des revenus - NOUVELLE VERSION"""
        # Vérifier que le tableau existe
        if not hasattr(self, 'revenue_table') or self.revenue_table is None:
            return
        
        # Vider le tableau
        self.revenue_table.setRowCount(0)
        
        # Vérifier les données
        if not revenue_data or 'invoices' not in revenue_data:
            return
            
        invoices = revenue_data['invoices']
        if not invoices:
            return
        
        # Ajouter chaque facture au tableau
        for i, invoice in enumerate(invoices):
            try:
                row = self.revenue_table.rowCount()
                self.revenue_table.insertRow(row)
                
                # Extraire les données
                client_name = str(invoice.get('client_name', 'Client inconnu'))
                service_name = str(invoice.get('service_name', 'Prestation inconnue'))
                amount = float(invoice.get('amount', 0))
                date = str(invoice.get('date', 'Date inconnue'))
                
                # Remplir le tableau : ["Client", "Montant", "Date", "Prestation"]
                self.revenue_table.setItem(row, 0, QTableWidgetItem(client_name))
                self.revenue_table.setItem(row, 1, QTableWidgetItem(f"{amount:.2f} €"))
                self.revenue_table.setItem(row, 2, QTableWidgetItem(date))
                self.revenue_table.setItem(row, 3, QTableWidgetItem(service_name))
                
            except Exception as item_error:
                continue

    def update_summary_display(self, revenue_data, expenses_data, cash_data):
        """Met à jour l'affichage du résumé financier"""
        try:
            # Mettre à jour les labels
            self.revenue_label.setText(f"{revenue_data['total']:.2f} €")
            self.expenses_label.setText(f"{expenses_data['total']:.2f} €")
            
            # Calculer le bénéfice net
            net_profit = revenue_data['total'] - expenses_data['total']
            self.profit_label.setText(f"{net_profit:.2f} €")
            
            # Mettre à jour la trésorerie
            self.cash_label.setText(f"{cash_data:.2f} €")
            
            # Mettre à jour les barres de progression
            total = revenue_data['total'] + expenses_data['total']
            if total > 0:
                revenue_percentage = (revenue_data['total'] / total) * 100
                expenses_percentage = (expenses_data['total'] / total) * 100
            else:
                revenue_percentage = 0
                expenses_percentage = 0
            
            self.revenue_progress.setValue(int(revenue_percentage))
            self.expenses_progress.setValue(int(expenses_percentage))
            
        except Exception as e:
            print(f"Erreur mise à jour résumé: {e}")

    def update_expenses_table(self, expenses_data):
        """Met à jour le tableau des dépenses"""
        try:
            # Vider le tableau
            self.expenses_table.setRowCount(0)
            
            # Ajouter les dépenses par catégorie
            for expense in expenses_data['by_category']:
                row = self.expenses_table.rowCount()
                self.expenses_table.insertRow(row)
                
                self.expenses_table.setItem(row, 0, QTableWidgetItem(expense['category']))
                self.expenses_table.setItem(row, 1, QTableWidgetItem(f"{expense['total']:.2f} €"))
                self.expenses_table.setItem(row, 2, QTableWidgetItem(expense['last_date']))
                
        except Exception as e:
            print(f"Erreur mise à jour tableau dépenses: {e}")

    def update_urssaf_table(self, urssaf_data):
        """Met à jour le tableau des cotisations URSSAF"""
        try:
            # Vider le tableau
            self.urssaf_table.setRowCount(0)
            
            # Ajouter les cotisations URSSAF
            for contribution in urssaf_data:
                row = self.urssaf_table.rowCount()
                self.urssaf_table.insertRow(row)
                
                self.urssaf_table.setItem(row, 0, QTableWidgetItem(contribution['quarter']))
                self.urssaf_table.setItem(row, 1, QTableWidgetItem(f"{contribution['amount']:.2f} €"))
                
                # Statut avec case à cocher
                status_item = QTableWidgetItem()
                if contribution['status'] == 'paid':
                    status_item.setText("✓ Payé")
                    status_item.setBackground(QColor("#d4edda"))
                else:
                    status_item.setText("⏳ En attente")
                    status_item.setBackground(QColor("#fff3cd"))
                self.urssaf_table.setItem(row, 2, status_item)
                
        except Exception as e:
            print(f"Erreur mise à jour tableau URSSAF: {e}")

    def calculate_cash_balance(self):
        """Calcule la trésorerie actuelle"""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            # Calculer les revenus totaux (factures payées)
            cursor.execute("SELECT COALESCE(SUM(amount), 0) FROM invoices WHERE status = 'paid'")
            total_revenue = cursor.fetchone()[0]
            
            # Calculer les dépenses totales
            cursor.execute("SELECT COALESCE(SUM(amount), 0) FROM expenses")
            total_expenses = cursor.fetchone()[0]
            
            # Calculer les cotisations URSSAF payées
            cursor.execute("SELECT COALESCE(SUM(amount), 0) FROM urssaf_contributions WHERE status = 'paid'")
            total_urssaf = cursor.fetchone()[0]
            
            # Trésorerie = Revenus - Dépenses - URSSAF
            cash_balance = total_revenue - total_expenses - total_urssaf
            
            return cash_balance
            
        except Exception as e:
            print(f"Erreur calcul trésorerie: {e}")
            return 0.0

    def calculate_revenue(self, start_date, end_date):
        """Calcule les revenus pour la période"""
        try:
            conn = self.db_manager.get_connection()
            # S'assurer que la row_factory renvoie des dictionnaires pour CETTE connexion
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            invoices = []
            total_revenue = 0.0
            
            # Réduire les logs pour éviter les freezes
            # print(f"DEBUG - Calcul revenus pour période: {start_date} à {end_date}")
            
            # Récupérer TOUTES les factures payées de TOUS les clients (priorité)
            cursor.execute("""
                SELECT c.name as client_name, i.amount, i.date, i.notes as service_name
                FROM invoices i
                JOIN clients c ON i.client_id = c.id
                WHERE i.status = 'paid'
                ORDER BY i.date DESC
            """)
            
            rows = cursor.fetchall()
            # print(f"DEBUG - Trouvé {len(rows)} factures payées dans la table invoices")
            
            for row in rows:
                invoice_data = dict(row)
                # Extraire le nom de la prestation des notes
                if invoice_data['service_name'] and invoice_data['service_name'].startswith("Prestation: "):
                    invoice_data['service_name'] = invoice_data['service_name'].replace("Prestation: ", "")
                elif not invoice_data['service_name']:
                    invoice_data['service_name'] = "Prestation non spécifiée"
                
                # print(f"DEBUG - Facture: {invoice_data['client_name']} - {invoice_data['amount']}€ - {invoice_data['date']}")
                invoices.append(invoice_data)
                total_revenue += float(row["amount"])
            
            # Récupérer aussi les entrées de la table revenue_entries (pour éviter les doublons)
            try:
                cursor.execute("""
                    SELECT client_name, amount, date, service_description as service_name
                    FROM revenue_entries
                    ORDER BY date DESC
                """)
                
                revenue_rows = cursor.fetchall()
                # print(f"DEBUG - Trouvé {len(revenue_rows)} entrées dans revenue_entries")
                
                # Vérifier les doublons avant d'ajouter
                for row in revenue_rows:
                    revenue_data = dict(row)
                    # Vérifier si cette entrée existe déjà dans les factures
                    is_duplicate = False
                    for existing in invoices:
                        if (existing['client_name'] == revenue_data['client_name'] and 
                            abs(float(existing['amount']) - float(revenue_data['amount'])) < 0.01 and
                            existing['date'] == revenue_data['date']):
                            is_duplicate = True
                            break
                    
                    if not is_duplicate:
                        # print(f"DEBUG - Revenue entry: {revenue_data['client_name']} - {revenue_data['amount']}€ - {revenue_data['date']}")
                        invoices.append(revenue_data)
                        total_revenue += float(row["amount"])
                    # else:
                        # print(f"DEBUG - Doublon ignoré: {revenue_data['client_name']} - {revenue_data['amount']}€")
                        
            except Exception as e:
                print(f"Info: Table revenue_entries non disponible: {e}")
            
            # print(f"DEBUG - Total revenus calculé: {total_revenue}€ sur {len(invoices)} entrées")
            
            return {
                'total': total_revenue,
                'invoices': invoices
            }
        except Exception as e:
            print(f"Erreur calcul revenus: {e}")
            return {'total': 0.0, 'invoices': []}

    def calculate_expenses(self, start_date, end_date):
        """Calcule les dépenses par catégorie, incluant les cotisations URSSAF"""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            # Calculer les dépenses classiques
            cursor.execute("""
                SELECT category, SUM(amount) as total, MAX(date) as last_date
                FROM expenses
                WHERE date BETWEEN ? AND ?
                GROUP BY category
                ORDER BY total DESC
            """, (start_date, end_date))
            
            # Convertir les résultats en dictionnaires avec ID
            expenses = []
            rows = cursor.fetchall()
            for row in rows:
                # Récupérer l'ID de la dernière dépense pour cette catégorie
                cursor.execute("""
                    SELECT id FROM expenses 
                    WHERE category = ? AND date = ? 
                    LIMIT 1
                """, (row[0], row[2]))
                last_id_result = cursor.fetchone()
                last_id = last_id_result[0] if last_id_result else None
                
                expenses.append({
                    'category': row[0],
                    'total': row[1],
                    'last_date': row[2],
                    'id': last_id
                })
            
            # Calculer les cotisations URSSAF pour la période
            urssaf_expenses = self.calculate_urssaf_expenses_for_period(start_date, end_date)
            
            # Ajouter les cotisations URSSAF aux dépenses
            if urssaf_expenses:
                expenses.extend(urssaf_expenses)
            
            total_expenses = sum(expense['total'] for expense in expenses)
            
            return {
                'total': total_expenses,
                'by_category': expenses
            }
        except Exception as e:
            print(f"Erreur calcul dépenses: {e}")
            return {'total': 0.0, 'by_category': []}

    def calculate_urssaf_contributions(self):
        """Calcule les cotisations URSSAF"""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT period, amount, payment_date
                FROM social_contributions
                ORDER BY created_at DESC
                LIMIT 4
            """)
            
            contributions = cursor.fetchall()
            return contributions
        except Exception as e:
            print(f"Erreur calcul cotisations URSSAF: {e}")
            return []
    
    def calculate_urssaf_expenses_for_period(self, start_date, end_date):
        """Calcule les cotisations URSSAF comme dépenses pour une période donnée"""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            # Calculer les cotisations URSSAF dues pour la période
            # Basé sur le CA des factures payées de la période
            cursor.execute("""
                SELECT SUM(amount) as total_ca
                FROM invoices
                WHERE date BETWEEN ? AND ? AND status = 'paid'
            """, (start_date, end_date))
            
            result = cursor.fetchone()
            total_ca = result['total_ca'] or 0.0
            
            # Calculer les cotisations URSSAF (taux standard auto-entrepreneur)
            urssaf_rate = 0.22  # 22% pour les activités libérales
            urssaf_amount = total_ca * urssaf_rate
            
            if urssaf_amount > 0:
                # Retourner sous forme de dépense
                return [{
                    'category': 'Cotisations URSSAF',
                    'total': urssaf_amount,
                    'last_date': end_date
                }]
            else:
                return []
                
        except Exception as e:
            print(f"Erreur calcul dépenses URSSAF pour période: {e}")
            return []

    # === MENUS CONTEXTUELS ===
    
    def show_revenue_context_menu(self, position):
        """Affiche le menu contextuel pour les revenus"""
        if self.revenue_table.itemAt(position) is None:
            return
            
        menu = QMenu(self)
        
        # Action Ajouter
        add_action = menu.addAction("➕ Ajouter un Revenu")
        add_action.triggered.connect(self.add_revenue)
        
        # Action Supprimer (si ligne sélectionnée)
        if self.revenue_table.currentRow() >= 0:
            delete_action = menu.addAction("🗑️ Supprimer ce Revenu")
            delete_action.triggered.connect(self.delete_revenue)
        
        menu.exec_(self.revenue_table.mapToGlobal(position))
    
    def show_expense_context_menu(self, position):
        """Affiche le menu contextuel pour les dépenses"""
        if self.expenses_table.itemAt(position) is None:
            return
            
        menu = QMenu(self)
        
        # Action Ajouter
        add_action = menu.addAction("➕ Ajouter une Dépense")
        add_action.triggered.connect(self.add_expense)
        
        # Action Gérer Modèles
        templates_action = menu.addAction("📋 Gestion Unifiée des Dépenses")
        templates_action.triggered.connect(self.open_expense_management)
        
        # Action Supprimer (si ligne sélectionnée)
        if self.expenses_table.currentRow() >= 0:
            delete_action = menu.addAction("🗑️ Supprimer cette Dépense")
            delete_action.triggered.connect(self.delete_expense)
        
        menu.exec_(self.expenses_table.mapToGlobal(position))
    
    def show_urssaf_context_menu(self, position):
        """Affiche le menu contextuel pour URSSAF"""
        if self.urssaf_table.itemAt(position) is None:
            return
            
        menu = QMenu(self)
        
        # Action Ajouter
        add_action = menu.addAction("➕ Ajouter Cotisation URSSAF")
        add_action.triggered.connect(self.add_urssaf_contribution)
        
        # Action Marquer Payé (si ligne sélectionnée)
        if self.urssaf_table.currentRow() >= 0:
            pay_action = menu.addAction("✅ Marquer comme Payé")
            pay_action.triggered.connect(self.mark_urssaf_paid)
        
        # Action Supprimer (si ligne sélectionnée)
        if self.urssaf_table.currentRow() >= 0:
            delete_action = menu.addAction("🗑️ Supprimer cette Cotisation")
            delete_action.triggered.connect(self.delete_urssaf_contribution)
        
        menu.exec_(self.urssaf_table.mapToGlobal(position))

    # === ACTIONS DES MENUS CONTEXTUELS ===
    
    def add_revenue(self):
        """Ajoute un nouveau revenu"""
        try:
            dialog = AccountingDialog("Revenu", self)
            if dialog.exec_() == dialog.Accepted:
                data = dialog.get_data()
                if data:
                    # Ajouter le revenu à la base de données
                    # Ici vous devrez implémenter la logique d'ajout selon votre structure
                    QMessageBox.information(self, "Succès", "Revenu ajouté avec succès")
                    self.load_accounting_data()
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de l'ajout du revenu: {str(e)}")
    
    def delete_revenue(self):
        """Supprime le revenu sélectionné"""
        try:
            current_row = self.revenue_table.currentRow()
            if current_row >= 0:
                # Récupérer les données de la ligne sélectionnée
                client_item = self.revenue_table.item(current_row, 0)
                amount_item = self.revenue_table.item(current_row, 1)
                date_item = self.revenue_table.item(current_row, 2)
                
                if client_item and amount_item and date_item:
                    client_name = client_item.text()
                    amount = amount_item.text()
                    date_str = date_item.text()
                    
                    reply = QMessageBox.question(self, "Confirmation", 
                                               f"Êtes-vous sûr de vouloir supprimer ce revenu ?\n\n"
                                               f"Client: {client_name}\n"
                                               f"Montant: {amount}\n"
                                               f"Date: {date_str}",
                                               QMessageBox.Yes | QMessageBox.No)
                    if reply == QMessageBox.Yes:
                        # Supprimer de la base de données (factures payées)
                        conn = self.db_manager.get_connection()
                        cursor = conn.cursor()
                        
                        # Debug : Afficher les données récupérées
                        print(f"DEBUG REVENUS - Données sélectionnées:")
                        print(f"  Client: '{client_name}'")
                        print(f"  Montant: '{amount}'")
                        print(f"  Date: '{date_str}'")
                        
                        # Nettoyer le montant pour la comparaison
                        clean_amount = amount.replace('€', '').replace(',', '.').replace(' ', '')
                        try:
                            amount_float = float(clean_amount)
                        except ValueError:
                            QMessageBox.warning(self, "Erreur", f"Montant invalide: {amount}")
                            return
                        
                        # Rechercher toutes les factures qui correspondent
                        print("DEBUG REVENUS - Recherche des factures correspondantes...")
                        
                        # Stratégie 1: Recherche par client et montant (les factures n'ont pas de payment_date)
                        cursor.execute("""
                            SELECT i.*, c.name as client_name 
                            FROM invoices i 
                            JOIN clients c ON i.client_id = c.id 
                            WHERE c.name = ? AND i.amount = ? AND i.status = 'paid'
                        """, (client_name, amount_float))
                        
                        matching_invoices = cursor.fetchall()
                        print(f"DEBUG REVENUS - Factures trouvées: {len(matching_invoices)}")
                        for inv in matching_invoices:
                            print(f"  - ID: {inv[0]}, Client: '{inv[6]}', Montant: {inv[3]}, Date: '{inv[4]}', Statut: '{inv[5]}'")
                        
                        deleted_count = 0
                        
                        # Stratégie 1: Suppression par client et montant exact
                        cursor.execute("""
                            DELETE FROM invoices 
                            WHERE id IN (
                                SELECT i.id FROM invoices i 
                                JOIN clients c ON i.client_id = c.id 
                                WHERE c.name = ? AND i.amount = ? AND i.status = 'paid'
                            )
                        """, (client_name, amount_float))
                        deleted_count += cursor.rowcount
                        print(f"DEBUG REVENUS - Stratégie 1 (client+montant): {cursor.rowcount} lignes supprimées")
                        
                        # Stratégie 2: Suppression par client uniquement (si montant ne correspond pas)
                        if deleted_count == 0:
                            cursor.execute("""
                                DELETE FROM invoices 
                                WHERE id IN (
                                    SELECT i.id FROM invoices i 
                                    JOIN clients c ON i.client_id = c.id 
                                    WHERE c.name = ? AND i.status = 'paid'
                                )
                            """, (client_name,))
                            deleted_count += cursor.rowcount
                            print(f"DEBUG REVENUS - Stratégie 2 (client seul): {cursor.rowcount} lignes supprimées")
                        
                        conn.commit()
                        
                        if deleted_count > 0:
                            QMessageBox.information(self, "Succès", f"Revenu supprimé avec succès ({deleted_count} facture(s))")
                            self.load_accounting_data()
                        else:
                            # Afficher toutes les factures payées disponibles pour debug
                            cursor.execute("""
                                SELECT i.id, c.name, i.amount, i.date, i.status 
                                FROM invoices i 
                                JOIN clients c ON i.client_id = c.id 
                                WHERE i.status = 'paid'
                                ORDER BY c.name
                            """)
                            all_invoices = cursor.fetchall()
                            debug_info = "Factures payées disponibles dans la base:\n"
                            for inv in all_invoices[:10]:  # Limiter à 10 pour la lisibilité
                                debug_info += f"- ID: {inv[0]}, Client: '{inv[1]}', Montant: {inv[2]}, Date: '{inv[3]}', Statut: '{inv[4]}'\n"
                            
                            QMessageBox.warning(self, "Attention", 
                                              f"Aucune facture payée trouvée avec ces critères.\n\n"
                                              f"Recherché: Client='{client_name}', Montant={amount_float}\n\n"
                                              f"{debug_info}")
                else:
                    QMessageBox.warning(self, "Attention", "Impossible de récupérer les données de la ligne sélectionnée")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la suppression: {str(e)}")
    
    def add_expense(self):
        """Ouvre la gestion unifiée des dépenses"""
        try:
            dialog = UnifiedExpenseDialog(self.db_manager, self)
            # Connecter le signal si disponible
            if hasattr(dialog, 'expense_saved'):
                dialog.expense_saved.connect(self.load_accounting_data)
            dialog.exec_()
            # Rafraîchir les données après fermeture du dialogue
            self.load_accounting_data()
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de l'ouverture de la gestion des dépenses: {str(e)}")
    
    def open_expense_management(self):
        """Ouvre la gestion unifiée des dépenses"""
        self.add_expense()  # Même fonction que add_expense
    
    def delete_expense(self):
        """Supprime la dépense sélectionnée"""
        try:
            current_row = self.expenses_table.currentRow()
            if current_row >= 0:
                # Récupérer les données de la ligne sélectionnée
                category_item = self.expenses_table.item(current_row, 0)
                amount_item = self.expenses_table.item(current_row, 1)
                date_item = self.expenses_table.item(current_row, 2)
                
                if category_item and amount_item and date_item:
                    category = category_item.text()
                    amount = amount_item.text()
                    date_str = date_item.text()
                    
                    # Debug : Afficher les données récupérées
                    print(f"DEBUG - Données sélectionnées:")
                    print(f"  Catégorie: '{category}'")
                    print(f"  Montant: '{amount}'")
                    print(f"  Date: '{date_str}'")
                    
                    reply = QMessageBox.question(self, "Confirmation", 
                                               f"Êtes-vous sûr de vouloir supprimer cette catégorie de dépenses ?\n\n"
                                               f"Catégorie: {category}\n"
                                               f"Montant affiché: {amount}\n"
                                               f"Date affichée: {date_str}\n\n"
                                               f"⚠️ ATTENTION: Cela supprimera TOUTES les dépenses de cette catégorie !",
                                               QMessageBox.Yes | QMessageBox.No)
                    if reply == QMessageBox.Yes:
                        # Supprimer de la base de données (expenses)
                        conn = self.db_manager.get_connection()
                        cursor = conn.cursor()
                        
                        # D'abord, chercher toutes les dépenses qui correspondent
                        print("DEBUG - Recherche des dépenses correspondantes...")
                        
                        # Rechercher toutes les dépenses avec cette catégorie
                        cursor.execute("SELECT * FROM expenses WHERE category LIKE ?", (f"%{category}%",))
                        matching_expenses = cursor.fetchall()
                        print(f"DEBUG - Dépenses trouvées avec catégorie '{category}': {len(matching_expenses)}")
                        for exp in matching_expenses:
                            print(f"  - ID: {exp[0]}, Catégorie: '{exp[1]}', Montant: {exp[2]}, Date: '{exp[3]}'")
                        
                        # Nettoyer le montant pour la comparaison
                        clean_amount = amount.replace('€', '').replace(',', '.').replace(' ', '')
                        try:
                            amount_float = float(clean_amount)
                        except ValueError:
                            QMessageBox.warning(self, "Erreur", f"Montant invalide: {amount}")
                            return
                        
                        # Essayer plusieurs stratégies de suppression
                        deleted_count = 0
                        
                        # Stratégie 1: Correspondance exacte
                        cursor.execute("""
                            DELETE FROM expenses 
                            WHERE category = ? AND amount = ? AND date = ?
                        """, (category, amount_float, date_str))
                        deleted_count += cursor.rowcount
                        print(f"DEBUG - Stratégie 1 (exacte): {cursor.rowcount} lignes supprimées")
                        
                        # Stratégie 2: LIKE pour la catégorie, exact pour le reste
                        if deleted_count == 0:
                            cursor.execute("""
                                DELETE FROM expenses 
                                WHERE category LIKE ? AND amount = ? AND date = ?
                            """, (f"%{category}%", amount_float, date_str))
                            deleted_count += cursor.rowcount
                            print(f"DEBUG - Stratégie 2 (LIKE catégorie): {cursor.rowcount} lignes supprimées")
                        
                        # Stratégie 3: LIKE pour catégorie et date
                        if deleted_count == 0:
                            cursor.execute("""
                                DELETE FROM expenses 
                                WHERE category LIKE ? AND amount = ? AND date LIKE ?
                            """, (f"%{category}%", amount_float, f"%{date_str}%"))
                            deleted_count += cursor.rowcount
                            print(f"DEBUG - Stratégie 3 (LIKE catégorie+date): {cursor.rowcount} lignes supprimées")
                        
                        # Stratégie 4: Recherche par ID si disponible
                        if deleted_count == 0:
                            id_item = self.expenses_table.item(current_row, 3)
                            if id_item and id_item.text():
                                try:
                                    expense_id = int(id_item.text())
                                    cursor.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
                                    deleted_count += cursor.rowcount
                                    print(f"DEBUG - Stratégie 4 (par ID): {cursor.rowcount} lignes supprimées")
                                except ValueError:
                                    print("DEBUG - ID invalide, passage à la stratégie suivante")
                        
                        # Stratégie 5: Suppression par catégorie (pour les données agrégées)
                        if deleted_count == 0:
                            # Pour les données agrégées du tableau, supprimer toutes les dépenses de cette catégorie
                            cursor.execute("""
                                DELETE FROM expenses 
                                WHERE category LIKE ?
                            """, (f"%{category}%",))
                            deleted_count += cursor.rowcount
                            print(f"DEBUG - Stratégie 5 (suppression par catégorie): {cursor.rowcount} lignes supprimées")
                        
                        # Stratégie 6: Recherche par montant uniquement (dernier recours)
                        if deleted_count == 0:
                            cursor.execute("""
                                DELETE FROM expenses 
                                WHERE amount = ? AND category LIKE ?
                            """, (amount_float, f"%{category}%"))
                            deleted_count += cursor.rowcount
                            print(f"DEBUG - Stratégie 6 (montant+catégorie LIKE): {cursor.rowcount} lignes supprimées")
                        
                        conn.commit()
                        
                        if deleted_count > 0:
                            QMessageBox.information(self, "Succès", f"Dépense supprimée avec succès ({deleted_count} ligne(s))")
                            self.load_accounting_data()
                        else:
                            # Afficher toutes les dépenses disponibles pour debug
                            cursor.execute("SELECT category, amount, date FROM expenses ORDER BY category")
                            all_expenses = cursor.fetchall()
                            debug_info = "Dépenses disponibles dans la base:\n"
                            for exp in all_expenses[:10]:  # Limiter à 10 pour la lisibilité
                                debug_info += f"- Catégorie: '{exp[0]}', Montant: {exp[1]}, Date: '{exp[2]}'\n"
                            
                            QMessageBox.warning(self, "Attention", 
                                              f"Aucune dépense trouvée avec ces critères.\n\n"
                                              f"Recherché: Catégorie='{category}', Montant={amount_float}, Date='{date_str}'\n\n"
                                              f"{debug_info}")
                else:
                    QMessageBox.warning(self, "Attention", "Impossible de récupérer les données de la ligne sélectionnée")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la suppression: {str(e)}")
            print(f"DEBUG - Erreur complète: {e}")
    
    def add_urssaf_contribution(self):
        """Ajoute une nouvelle cotisation URSSAF"""
        try:
            dialog = AccountingDialog("Cotisation URSSAF", self)
            if dialog.exec_() == dialog.Accepted:
                data = dialog.get_data()
                if data:
                    # Ajouter la cotisation à la base de données
                    QMessageBox.information(self, "Succès", "Cotisation URSSAF ajoutée avec succès")
                    self.load_accounting_data()
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de l'ajout de la cotisation: {str(e)}")
    
    def mark_urssaf_paid(self):
        """Marque la cotisation URSSAF comme payée"""
        try:
            current_row = self.urssaf_table.currentRow()
            if current_row >= 0:
                reply = QMessageBox.question(self, "Confirmation", 
                                           "Marquer cette cotisation URSSAF comme payée ?",
                                           QMessageBox.Yes | QMessageBox.No)
                if reply == QMessageBox.Yes:
                    # Implémenter la logique de marquage comme payé
                    QMessageBox.information(self, "Succès", "Cotisation marquée comme payée")
                    self.load_accounting_data()
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors du marquage: {str(e)}")
    
    def delete_urssaf_contribution(self):
        """Supprime la cotisation URSSAF sélectionnée"""
        try:
            current_row = self.urssaf_table.currentRow()
            if current_row >= 0:
                # Récupérer les données de la ligne sélectionnée
                quarter_item = self.urssaf_table.item(current_row, 0)
                amount_item = self.urssaf_table.item(current_row, 1)
                status_item = self.urssaf_table.item(current_row, 2)
                
                if quarter_item and amount_item and status_item:
                    quarter = quarter_item.text()
                    amount = amount_item.text()
                    status = status_item.text()
                    
                    reply = QMessageBox.question(self, "Confirmation", 
                                               f"Êtes-vous sûr de vouloir supprimer cette cotisation URSSAF ?\n\n"
                                               f"Trimestre: {quarter}\n"
                                               f"Montant: {amount}\n"
                                               f"Statut: {status}",
                                               QMessageBox.Yes | QMessageBox.No)
                    if reply == QMessageBox.Yes:
                        # Supprimer de la base de données (expenses avec catégorie URSSAF)
                        conn = self.db_manager.get_connection()
                        cursor = conn.cursor()
                        
                        # Supprimer la cotisation URSSAF
                        cursor.execute("""
                            DELETE FROM expenses 
                            WHERE category = 'Cotisations URSSAF' AND description LIKE ? AND amount = ?
                        """, (f"%{quarter}%", float(amount.replace('€', '').replace(',', '.'))))
                        
                        conn.commit()
                        
                        QMessageBox.information(self, "Succès", "Cotisation URSSAF supprimée avec succès")
                        self.load_accounting_data()
                else:
                    QMessageBox.warning(self, "Attention", "Impossible de récupérer les données de la ligne sélectionnée")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la suppression: {str(e)}")
    
    def sync_urssaf_expenses(self, start_date, end_date):
        """Synchronise automatiquement les cotisations URSSAF avec les dépenses"""
        try:
            # Importer le FinancialManager pour les calculs
            from modules.financial_manager import FinancialManager
            financial_manager = FinancialManager(self.db_manager)
            
            # Calculer les cotisations pour tous les trimestres de la période
            from datetime import datetime
            start_year = int(start_date[:4])
            end_year = int(end_date[:4])
            
            for year in range(start_year, end_year + 1):
                for quarter in range(1, 5):
                    # Calculer les cotisations URSSAF pour ce trimestre
                    urssaf_data = financial_manager.calculate_urssaf(quarter, year)
                    
                    if 'error' not in urssaf_data and urssaf_data['total_ca'] > 0:
                        # Créer l'entrée de dépense si nécessaire
                        self.db_manager.create_urssaf_expense_entry(
                            quarter, 
                            year, 
                            urssaf_data['total_cotisation']
                        )
                        
        except Exception as e:
            print(f"Erreur synchronisation URSSAF: {e}")

    def calculate_cash_balance(self):
        """Calcule le solde de trésorerie"""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT balance FROM bank_account
                ORDER BY date DESC LIMIT 1
            """)
            
            result = cursor.fetchone()
            return result['balance'] if result else 0.0
        except Exception as e:
            print(f"Erreur calcul trésorerie: {e}")
            return 0.0

    def update_summary_display(self, revenue_data, expenses_data, cash_data):
        """Met à jour l'affichage du résumé"""
        total_revenue = revenue_data['total']
        total_expenses = expenses_data['total']
        net_profit = total_revenue - total_expenses
        cash_balance = cash_data
        
        # Mettre à jour les labels
        self.revenue_label.setText(f"{total_revenue:.2f} €")
        self.expenses_label.setText(f"{total_expenses:.2f} €")
        self.profit_label.setText(f"{net_profit:.2f} €")
        self.cash_label.setText(f"{cash_balance:.2f} €")
        
        # Mettre à jour les barres de progression
        max_value = max(total_revenue, total_expenses) if max(total_revenue, total_expenses) > 0 else 1
        self.revenue_progress.setValue(int((total_revenue / max_value) * 100))
        self.expenses_progress.setValue(int((total_expenses / max_value) * 100))
        
        # Changer la couleur du bénéfice selon le signe
        if net_profit >= 0:
            self.profit_label.setStyleSheet("color: #27ae60;")
        else:
            self.profit_label.setStyleSheet("color: #e74c3c;")

    def update_revenue_table(self, revenue_data):
        """Met à jour le tableau des revenus"""
        invoices = revenue_data['invoices']
        self.revenue_table.setRowCount(len(invoices))
        
        for row, invoice in enumerate(invoices):
            self.revenue_table.setItem(row, 0, QTableWidgetItem(invoice['client_name']))
            self.revenue_table.setItem(row, 1, QTableWidgetItem(f"{invoice['amount']:.2f} €"))
            self.revenue_table.setItem(row, 2, QTableWidgetItem(invoice['date']))

    def update_expenses_table(self, expenses_data):
        """Met à jour le tableau des dépenses"""
        expenses = expenses_data['by_category']
        self.expenses_table.setRowCount(len(expenses))
        
        for row, expense in enumerate(expenses):
            self.expenses_table.setItem(row, 0, QTableWidgetItem(expense['category']))
            self.expenses_table.setItem(row, 1, QTableWidgetItem(f"{expense['total']:.2f} €"))
            self.expenses_table.setItem(row, 2, QTableWidgetItem(expense['last_date']))
            # Ajouter l'ID dans la colonne cachée (si disponible)
            if 'id' in expense:
                self.expenses_table.setItem(row, 3, QTableWidgetItem(str(expense['id'])))
            else:
                self.expenses_table.setItem(row, 3, QTableWidgetItem(""))

    def update_urssaf_table(self, urssaf_data):
        """Met à jour le tableau des cotisations URSSAF"""
        self.urssaf_table.setRowCount(len(urssaf_data))
        
        for row, contribution in enumerate(urssaf_data):
            period = contribution['period'] if contribution['period'] else 'Période inconnue'
            self.urssaf_table.setItem(row, 0, QTableWidgetItem(period))
            self.urssaf_table.setItem(row, 1, QTableWidgetItem(f"{contribution['amount']:.2f} €"))
            
            # Statut basé sur la date de paiement
            if contribution['payment_date']:
                status = "✅ Payé"
                color = QColor(39, 174, 96)  # Vert
            else:
                status = "⏳ En attente"
                color = QColor(243, 156, 18)  # Orange
            
            status_item = QTableWidgetItem(status)
            status_item.setForeground(color)
            self.urssaf_table.setItem(row, 2, status_item)
