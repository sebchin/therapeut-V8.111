# Fichier : modules/ui_financial_dashboard.py
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QFormLayout,
                             QPushButton, QLabel, QComboBox, QSpinBox, QDateEdit,
                             QFileDialog, QMessageBox, QTabWidget, QFrame, QSplitter,
                             QTableWidget, QTableWidgetItem, QHeaderView)
from PyQt5.QtCore import Qt, QDate, QTimer
from PyQt5.QtGui import QFont, QColor
import logging
import os
from datetime import datetime

from modules.ui_unified_expense_dialog import UnifiedExpenseDialog
from modules.ui_live_accounting_widget import LiveAccountingWidget
from modules.financial_manager import FinancialManager
from modules.pdf_exporter import PDFExporter

class FinancialDashboard(QWidget):
    """Dashboard dédié aux fonctions financières"""
    
    def __init__(self, db_manager, help_manager=None):
        super().__init__()
        self.db_manager = db_manager
        self.help_manager = help_manager
        self.financial_manager = FinancialManager(db_manager)
        self.pdf_exporter = PDFExporter(db_manager, self)
        
        # Connecter les signaux du PDF exporter
        self.pdf_exporter.export_completed.connect(self.on_export_completed)
        self.pdf_exporter.export_error.connect(self.on_export_error)
        
        self.init_ui()
        self.setup_conditional_tooltips()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        
        # Titre principal
        title_label = QLabel("💰 Gestion Financière")
        title_label.setFont(QFont("Arial", 16, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #2c3e50; padding: 15px; background-color: #ecf0f1; border-radius: 8px; margin-bottom: 10px;")
        main_layout.addWidget(title_label)
        
        # Widget à onglets
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabPosition(QTabWidget.North)
        
        # Onglet 1: Bilan Comptable en Temps Réel
        self.create_accounting_tab()
        
        # Onglet 2: Gestion des Dépenses
        self.create_expenses_tab()
        
        # Onglet 3: Cotisations URSSAF
        self.create_urssaf_tab()
        
        # Onglet 4: Rapports et Exports
        self.create_reports_tab()
        
        main_layout.addWidget(self.tab_widget)
        
        # Bouton d'aide
        help_layout = QHBoxLayout()
        help_layout.addStretch()
        
        help_btn = QPushButton("? Aide Finances")
        help_btn.setToolTip("Afficher l'aide pour la gestion financière")
        help_btn.setAccessibleName("Bouton Aide Finances")
        if self.help_manager:
            help_btn.clicked.connect(lambda: self.help_manager.show_interactive_help("finances", self))
        help_layout.addWidget(help_btn)
        
        main_layout.addLayout(help_layout)

    # NOTE: single refresh_accounting_data implementation lives below near update_expense_summary

    def create_accounting_tab(self):
        """Crée l'onglet du bilan comptable en temps réel"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Bouton d'export PDF
        export_layout = QHBoxLayout()
        export_financial_btn = QPushButton("📄 Exporter Données Financières PDF")
        export_financial_btn.setToolTip("Exporter toutes les données financières en PDF")
        export_financial_btn.setStyleSheet("font-size: 12px; padding: 8px; background-color: #e74c3c; color: white;")
        export_financial_btn.clicked.connect(self.export_financial_data_pdf)
        export_layout.addWidget(export_financial_btn)
        export_layout.addStretch()
        layout.addLayout(export_layout)
        
        # Widget de bilan comptable en temps réel
        self.live_accounting = LiveAccountingWidget(self.db_manager, self)
        self.live_accounting.refresh_requested.connect(self.refresh_accounting_data)
        layout.addWidget(self.live_accounting)
        
        self.tab_widget.addTab(tab, "📊 Bilan Comptable")

    def create_expenses_tab(self):
        """Crée l'onglet de gestion des dépenses"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Boutons d'action rapide
        action_layout = QHBoxLayout()
        
        self.unified_expense_btn = QPushButton("💰 Gestion Unifiée Dépenses/Modèles")
        self.unified_expense_btn.setToolTip("Ouvrir la gestion unifiée des dépenses et modèles")
        self.unified_expense_btn.setStyleSheet("font-size: 14px; padding: 12px; background-color: #3498db; color: white;")
        self.unified_expense_btn.clicked.connect(self.open_unified_expense_dialog)
        action_layout.addWidget(self.unified_expense_btn)
        
        action_layout.addStretch()
        layout.addLayout(action_layout)
        
        # Informations sur les dépenses
        info_group = QGroupBox("📋 Informations sur les Dépenses")
        info_layout = QFormLayout(info_group)
        
        self.expense_summary_label = QLabel("Chargement...")
        self.expense_summary_label.setStyleSheet("color: #7f8c8d; font-style: italic;")
        info_layout.addRow("Résumé:", self.expense_summary_label)
        
        self.last_expense_label = QLabel("Chargement...")
        self.last_expense_label.setStyleSheet("color: #7f8c8d; font-style: italic;")
        info_layout.addRow("Dernière dépense:", self.last_expense_label)
        
        layout.addWidget(info_group)
        
        # Boutons de gestion rapide
        quick_layout = QHBoxLayout()
        
        self.quick_expense_btn = QPushButton("⚡ Dépense Rapide")
        self.quick_expense_btn.setToolTip("Ajouter rapidement une dépense")
        self.quick_expense_btn.setStyleSheet("background-color: #e67e22; color: white; padding: 8px;")
        self.quick_expense_btn.clicked.connect(self.quick_add_expense)
        quick_layout.addWidget(self.quick_expense_btn)
        
        self.templates_btn = QPushButton("📋 Modèles de Charges")
        self.templates_btn.setToolTip("Gérer les modèles de charges")
        self.templates_btn.setStyleSheet("background-color: #9b59b6; color: white; padding: 8px;")
        self.templates_btn.clicked.connect(self.manage_templates)
        quick_layout.addWidget(self.templates_btn)
        
        quick_layout.addStretch()
        layout.addLayout(quick_layout)
        
        layout.addStretch()
        
        self.tab_widget.addTab(tab, "💰 Dépenses")

    def create_urssaf_tab(self):
        """Crée l'onglet de gestion URSSAF avec tableau des 4 trimestres"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # En-tête avec actions
        header_layout = QHBoxLayout()
        
        # Année de référence
        year_layout = QHBoxLayout()
        year_layout.addWidget(QLabel("Année:"))
        self.urssaf_year_spin = QSpinBox()
        self.urssaf_year_spin.setRange(2020, 2030)
        self.urssaf_year_spin.setValue(QDate.currentDate().year())
        self.urssaf_year_spin.valueChanged.connect(self.refresh_urssaf_table)
        year_layout.addWidget(self.urssaf_year_spin)
        header_layout.addLayout(year_layout)
        
        # Bouton de recalcul
        self.recalculate_urssaf_btn = QPushButton("🔄 Recalculer Automatiquement")
        self.recalculate_urssaf_btn.setToolTip("Recalculer toutes les cotisations URSSAF basées sur les factures")
        self.recalculate_urssaf_btn.setStyleSheet("font-size: 12px; padding: 8px; background-color: #3498db; color: white;")
        self.recalculate_urssaf_btn.clicked.connect(self.recalculate_all_urssaf)
        header_layout.addWidget(self.recalculate_urssaf_btn)
        
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        # Tableau URSSAF des 4 trimestres
        from PyQt5.QtWidgets import QTableWidget, QTableWidgetItem, QHeaderView
        self.urssaf_table = QTableWidget()
        self.urssaf_table.setColumnCount(6)
        self.urssaf_table.setHorizontalHeaderLabels([
            "Trimestre", "Période", "CA (€)", "Cotisations URSSAF (€)", "Statut", "Actions"
        ])
        
        # Configuration du tableau
        header = self.urssaf_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # Trimestre
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)  # Période
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)  # CA
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # Cotisations
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)  # Statut
        header.setSectionResizeMode(5, QHeaderView.Stretch)           # Actions
        
        self.urssaf_table.setRowCount(4)  # 4 trimestres
        
        layout.addWidget(self.urssaf_table)
        
        # Résumé annuel
        summary_group = QGroupBox("📊 Résumé Annuel URSSAF")
        summary_layout = QHBoxLayout(summary_group)
        
        self.total_ca_label = QLabel("Total CA: 0.00 €")
        self.total_ca_label.setStyleSheet("color: #27ae60; font-weight: bold; font-size: 14px;")
        
        self.total_urssaf_label = QLabel("Total URSSAF: 0.00 €")
        self.total_urssaf_label.setStyleSheet("color: #e74c3c; font-weight: bold; font-size: 14px;")
        
        self.total_paid_label = QLabel("Total Payé: 0.00 €")
        self.total_paid_label.setStyleSheet("color: #2ecc71; font-weight: bold; font-size: 14px;")
        
        self.total_due_label = QLabel("Total Dû: 0.00 €")
        self.total_due_label.setStyleSheet("color: #f39c12; font-weight: bold; font-size: 14px;")
        
        summary_layout.addWidget(self.total_ca_label)
        summary_layout.addWidget(self.total_urssaf_label)
        summary_layout.addWidget(self.total_paid_label)
        summary_layout.addWidget(self.total_due_label)
        summary_layout.addStretch()
        
        layout.addWidget(summary_group)
        
        # Charger les données initiales
        self.refresh_urssaf_table()
        
        self.tab_widget.addTab(tab, "🏛️ URSSAF")

    def create_reports_tab(self):
        """Crée l'onglet de rapports et exports"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Exports comptables
        export_group = QGroupBox("📤 Exports Comptables")
        export_layout = QVBoxLayout(export_group)
        
        export_actions_layout = QHBoxLayout()
        
        self.export_csv_btn = QPushButton("📊 Export CSV")
        self.export_csv_btn.setToolTip("Exporter les écritures comptables en CSV")
        self.export_csv_btn.setStyleSheet("background-color: #27ae60; color: white; padding: 8px;")
        self.export_csv_btn.clicked.connect(self.export_accounting_csv)
        export_actions_layout.addWidget(self.export_csv_btn)
        
        self.export_balance_btn = QPushButton("📋 Export Bilan PDF")
        self.export_balance_btn.setToolTip("Exporter le bilan comptable en PDF")
        self.export_balance_btn.setStyleSheet("background-color: #3498db; color: white; padding: 8px;")
        self.export_balance_btn.clicked.connect(self.export_balance_pdf)
        export_actions_layout.addWidget(self.export_balance_btn)
        
        self.export_income_btn = QPushButton("📈 Export Compte de Résultat PDF")
        self.export_income_btn.setToolTip("Exporter le compte de résultat en PDF")
        self.export_income_btn.setStyleSheet("background-color: #9b59b6; color: white; padding: 8px;")
        self.export_income_btn.clicked.connect(self.export_income_pdf)
        export_actions_layout.addWidget(self.export_income_btn)
        
        export_actions_layout.addStretch()
        export_layout.addLayout(export_actions_layout)
        
        layout.addWidget(export_group)
        
        # Rapports annuels
        reports_group = QGroupBox("📊 Rapports Annuels")
        reports_layout = QFormLayout(reports_group)
        
        self.report_year_spin = QSpinBox()
        self.report_year_spin.setRange(2020, 2030)
        self.report_year_spin.setValue(QDate.currentDate().year())
        reports_layout.addRow("Année du rapport:", self.report_year_spin)
        
        reports_actions_layout = QHBoxLayout()
        
        self.generate_report_btn = QPushButton("📊 Générer Rapport Complet")
        self.generate_report_btn.setToolTip("Générer un rapport financier complet")
        self.generate_report_btn.setStyleSheet("font-size: 14px; padding: 12px; background-color: #e67e22; color: white;")
        self.generate_report_btn.clicked.connect(self.generate_complete_report)
        reports_actions_layout.addWidget(self.generate_report_btn)
        
        reports_actions_layout.addStretch()
        reports_layout.addRow(reports_actions_layout)
        
        layout.addWidget(reports_group)
        
        # Statut des exports
        status_group = QGroupBox("📋 Statut des Exports")
        status_layout = QFormLayout(status_group)
        
        self.export_status_label = QLabel("✅ Prêt pour les exports")
        self.export_status_label.setStyleSheet("color: #27ae60;")
        status_layout.addRow("Statut:", self.export_status_label)
        
        self.last_export_label = QLabel("Aucun export récent")
        self.last_export_label.setStyleSheet("color: #7f8c8d; font-style: italic;")
        status_layout.addRow("Dernier export:", self.last_export_label)
        
        layout.addWidget(status_group)
        layout.addStretch()
        
        self.tab_widget.addTab(tab, "📊 Rapports")

    def setup_conditional_tooltips(self):
        """Configure les tooltips conditionnels si l'aide est activée"""
        if not self.help_manager:
            return
        
        # Tooltips pour les boutons principaux
        self.help_manager.set_tooltip_if_enabled(
            self.unified_expense_btn,
            "Ouvrir la gestion unifiée des dépenses avec modèles et récurrence"
        )
        self.help_manager.set_tooltip_if_enabled(
            self.quick_expense_btn,
            "Ajouter rapidement une dépense sans passer par le dialogue complet"
        )
        self.help_manager.set_tooltip_if_enabled(
            self.templates_btn,
            "Gérer vos modèles de charges pour faciliter la saisie"
        )
        self.help_manager.set_tooltip_if_enabled(
            self.recalculate_urssaf_btn,
            "Recalculer automatiquement toutes les cotisations URSSAF basées sur les factures"
        )

    def open_unified_expense_dialog(self):
        """Ouvre le dialogue unifié des dépenses"""
        dialog = UnifiedExpenseDialog(self.db_manager, parent=self)
        dialog.expense_saved.connect(self.on_expense_saved)
        dialog.exec_()

    def quick_add_expense(self):
        """Ajoute rapidement une dépense"""
        # Pour l'instant, ouvrir le dialogue unifié
        self.open_unified_expense_dialog()

    def manage_templates(self):
        """Ouvre la gestion des modèles"""
        dialog = UnifiedExpenseDialog(self.db_manager, parent=self)
        dialog.tab_widget.setCurrentIndex(1)  # Onglet gestion des modèles
        dialog.exec_()




    def export_accounting_csv(self):
        """Exporte les écritures comptables en CSV"""
        try:
            year = self.report_year_spin.value()
            
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Exporter les écritures comptables",
                f"ecritures_comptables_{year}.csv",
                "Fichiers CSV (*.csv)"
            )
            
            if file_path:
                success = self.financial_manager.export_accounting_records(year, file_path)
                
                if success:
                    QMessageBox.information(self, "Succès", f"Export CSV sauvegardé:\n{file_path}")
                    self.last_export_label.setText(f"CSV {year} - {datetime.now().strftime('%d/%m/%Y %H:%M')}")
                else:
                    QMessageBox.critical(self, "Erreur", "Échec de l'export CSV.")
                    
        except Exception as e:
            logging.error(f"Erreur export CSV: {e}")
            QMessageBox.critical(self, "Erreur", f"Erreur lors de l'export: {e}")

    def export_balance_pdf(self):
        """Exporte le bilan en PDF"""
        try:
            year = self.report_year_spin.value()
            
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Exporter le bilan comptable",
                f"bilan_comptable_{year}.pdf",
                "Fichiers PDF (*.pdf)"
            )
            
            if file_path:
                success = self.financial_manager.export_balance_sheet(year, file_path)
                
                if success:
                    QMessageBox.information(self, "Succès", f"Bilan PDF sauvegardé:\n{file_path}")
                    self.last_export_label.setText(f"Bilan {year} - {datetime.now().strftime('%d/%m/%Y %H:%M')}")
                else:
                    QMessageBox.critical(self, "Erreur", "Échec de l'export PDF du bilan.")
                    
        except Exception as e:
            logging.error(f"Erreur export bilan: {e}")
            QMessageBox.critical(self, "Erreur", f"Erreur lors de l'export: {e}")

    def export_income_pdf(self):
        """Exporte le compte de résultat en PDF"""
        try:
            year = self.report_year_spin.value()
            
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Exporter le compte de résultat",
                f"compte_resultat_{year}.pdf",
                "Fichiers PDF (*.pdf)"
            )
            
            if file_path:
                success = self.financial_manager.export_income_statement(year, file_path)
                
                if success:
                    QMessageBox.information(self, "Succès", f"Compte de résultat PDF sauvegardé:\n{file_path}")
                    self.last_export_label.setText(f"Compte résultat {year} - {datetime.now().strftime('%d/%m/%Y %H:%M')}")
                else:
                    QMessageBox.critical(self, "Erreur", "Échec de l'export PDF du compte de résultat.")
                    
        except Exception as e:
            logging.error(f"Erreur export compte de résultat: {e}")
            QMessageBox.critical(self, "Erreur", f"Erreur lors de l'export: {e}")

    def generate_complete_report(self):
        """Génère un rapport financier complet"""
        try:
            year = self.report_year_spin.value()
            
            # Demander le dossier de sauvegarde
            folder_path = QFileDialog.getExistingDirectory(
                self, "Choisir le dossier pour sauvegarder les rapports"
            )
            
            if folder_path:
                # Générer tous les rapports
                csv_path = os.path.join(folder_path, f"ecritures_comptables_{year}.csv")
                balance_path = os.path.join(folder_path, f"bilan_comptable_{year}.pdf")
                income_path = os.path.join(folder_path, f"compte_resultat_{year}.pdf")
                
                csv_success = self.financial_manager.export_accounting_records(year, csv_path)
                balance_success = self.financial_manager.export_balance_sheet(year, balance_path)
                income_success = self.financial_manager.export_income_statement(year, income_path)
                
                if csv_success and balance_success and income_success:
                    QMessageBox.information(
                        self, "Succès",
                        f"Rapport financier complet généré pour {year}:\n\n"
                        f"📊 Écritures comptables: {csv_path}\n"
                        f"📋 Bilan comptable: {balance_path}\n"
                        f"📈 Compte de résultat: {income_path}"
                    )
                    self.last_export_label.setText(f"Rapport complet {year} - {datetime.now().strftime('%d/%m/%Y %H:%M')}")
                else:
                    QMessageBox.warning(self, "Attention", "Certains rapports n'ont pas pu être générés.")
                    
        except Exception as e:
            logging.error(f"Erreur génération rapport complet: {e}")
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la génération: {e}")

    def on_expense_saved(self, expense_data):
        """Appelé quand une dépense est sauvegardée"""
        # Rafraîchir les données comptables
        self.refresh_accounting_data()
        
        # Mettre à jour le résumé des dépenses
        self.update_expense_summary()

    def refresh_accounting_data(self):
        """Rafraîchit les données comptables (centralisé)."""
        if hasattr(self, 'live_accounting'):
            # use the LiveAccountingWidget's loader to refresh all accounting views
            try:
                self.live_accounting.load_accounting_data()
            except Exception:
                # Fallback: attempt the more general refresh method if available
                try:
                    self.live_accounting.refresh_data()
                except Exception:
                    pass

    def update_expense_summary(self):
        """Met à jour le résumé des dépenses"""
        try:
            # Calculer les dépenses du mois
            current_date = QDate.currentDate()
            start_date = QDate(current_date.year(), current_date.month(), 1)
            end_date = current_date
            
            expenses_data = self.live_accounting.calculate_expenses(
                start_date.toString("yyyy-MM-dd"),
                end_date.toString("yyyy-MM-dd")
            )
            
            total_expenses = expenses_data['total']
            expense_count = len(expenses_data['by_category'])
            
            self.expense_summary_label.setText(
                f"{total_expenses:.2f} € sur {expense_count} catégories ce mois"
            )
            
            # Dernière dépense
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT description, amount, date FROM expenses
                ORDER BY date DESC LIMIT 1
            """)
            
            result = cursor.fetchone()
            if result:
                self.last_expense_label.setText(
                    f"{result['description']} - {result['amount']:.2f} € ({result['date']})"
                )
            else:
                self.last_expense_label.setText("Aucune dépense enregistrée")
                
        except Exception as e:
            logging.error(f"Erreur mise à jour résumé dépenses: {e}")
            self.expense_summary_label.setText("Erreur de chargement")
            self.last_expense_label.setText("Erreur de chargement")
    
    def export_financial_data_pdf(self):
        """Exporte toutes les données financières en PDF"""
        try:
            # Collecter les données financières
            financial_data = self.collect_financial_data()
            
            # Exporter en PDF
            self.pdf_exporter.export_donnees_financieres(financial_data)
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur d'export", 
                f"Une erreur s'est produite lors de l'export PDF:\n{str(e)}")
    
    def collect_financial_data(self):
        """Collecte toutes les données financières pour l'export"""
        try:
            # Calculer les revenus
            revenue_data = self.live_accounting.calculate_revenue(
                self.live_accounting.start_date_edit.date().toString("yyyy-MM-dd"),
                self.live_accounting.end_date_edit.date().toString("yyyy-MM-dd")
            )
            
            # Calculer les dépenses
            expenses_data = self.live_accounting.calculate_expenses(
                self.live_accounting.start_date_edit.date().toString("yyyy-MM-dd"),
                self.live_accounting.end_date_edit.date().toString("yyyy-MM-dd")
            )
            
            # Calculer la trésorerie
            cash_balance = self.live_accounting.calculate_cash_balance()
            
            # Organiser les données par catégorie
            expenses_by_category = {}
            for expense in expenses_data.get('by_category', []):
                expenses_by_category[expense['category']] = expense['total']
            
            # Ajouter les cotisations URSSAF calculées
            if 'Cotisations URSSAF' in expenses_by_category:
                expenses_by_category['Cotisations URSSAF (estimées)'] = expenses_by_category['Cotisations URSSAF']
            
            return {
                'revenue': revenue_data.get('total', 0),
                'expenses': expenses_data.get('total', 0),
                'profit': revenue_data.get('total', 0) - expenses_data.get('total', 0),
                'cash_balance': cash_balance,
                'expenses_by_category': expenses_by_category
            }
            
        except Exception as e:
            logging.error(f"Erreur collecte données financières: {e}")
            return {
                'revenue': 0,
                'expenses': 0,
                'profit': 0,
                'cash_balance': 0,
                'expenses_by_category': {}
            }
    
    def on_export_completed(self, message):
        """Appelé quand un export PDF est terminé avec succès"""
        QMessageBox.information(self, "Export réussi", message)
    
    def on_export_error(self, error_message):
        """Appelé quand une erreur se produit lors de l'export PDF"""
        QMessageBox.critical(self, "Erreur d'export", error_message)
    
    def refresh_urssaf_table(self):
        """Met à jour le tableau URSSAF avec les données de l'année sélectionnée"""
        try:
            year = self.urssaf_year_spin.value()
            total_ca = 0.0
            total_urssaf = 0.0
            total_paid = 0.0
            total_due = 0.0
            
            for quarter in range(1, 5):
                row = quarter - 1
                
                # Calculer les données du trimestre
                quarter_data = self.financial_manager.calculate_urssaf(quarter, year)
                
                # Récupérer le statut de paiement depuis la base de données
                payment_status = self.get_urssaf_payment_status(quarter, year)
                
                # Remplir le tableau
                self.urssaf_table.setItem(row, 0, QTableWidgetItem(f"T{quarter}"))
                self.urssaf_table.setItem(row, 1, QTableWidgetItem(f"{year}-Q{quarter}"))
                self.urssaf_table.setItem(row, 2, QTableWidgetItem(f"{quarter_data.get('total_ca', 0):.2f}"))
                self.urssaf_table.setItem(row, 3, QTableWidgetItem(f"{quarter_data.get('total_cotisation', 0):.2f}"))
                
                # Statut de paiement
                status_item = QTableWidgetItem("Payé" if payment_status['paid'] else "Dû")
                if payment_status['paid']:
                    status_item.setBackground(QColor(46, 204, 113))  # Vert
                    status_item.setForeground(QColor(255, 255, 255))  # Blanc
                    total_paid += quarter_data.get('total_cotisation', 0)
                else:
                    status_item.setBackground(QColor(231, 76, 60))   # Rouge
                    status_item.setForeground(QColor(255, 255, 255))  # Blanc
                    total_due += quarter_data.get('total_cotisation', 0)
                self.urssaf_table.setItem(row, 4, status_item)
                
                # Bouton d'action
                from PyQt5.QtWidgets import QPushButton
                action_btn = QPushButton("Marquer Payé" if not payment_status['paid'] else "Marquer Non Payé")
                action_btn.clicked.connect(lambda checked, q=quarter, y=year: self.toggle_urssaf_payment(q, y))
                self.urssaf_table.setCellWidget(row, 5, action_btn)
                
                # Calculer les totaux
                total_ca += quarter_data.get('total_ca', 0)
                total_urssaf += quarter_data.get('total_cotisation', 0)
            
            # Mettre à jour le résumé
            self.total_ca_label.setText(f"Total CA: {total_ca:.2f} €")
            self.total_urssaf_label.setText(f"Total URSSAF: {total_urssaf:.2f} €")
            self.total_paid_label.setText(f"Total Payé: {total_paid:.2f} €")
            self.total_due_label.setText(f"Total Dû: {total_due:.2f} €")
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors du chargement du tableau URSSAF: {str(e)}")
    
    def get_urssaf_payment_status(self, quarter, year):
        """Récupère le statut de paiement d'une cotisation URSSAF"""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            period = f"{year}-Q{quarter}"
            
            cursor.execute("""
                SELECT payment_date FROM social_contributions 
                WHERE period = ?
                ORDER BY created_at DESC LIMIT 1
            """, (period,))
            
            result = cursor.fetchone()
            return {
                'paid': result['payment_date'] is not None if result else False,
                'payment_date': result['payment_date'] if result else None
            }
            
        except Exception as e:
            print(f"Erreur récupération statut URSSAF: {e}")
            return {'paid': False, 'payment_date': None}
    
    def toggle_urssaf_payment(self, quarter, year):
        """Bascule le statut de paiement d'une cotisation URSSAF"""
        try:
            period = f"{year}-Q{quarter}"
            current_status = self.get_urssaf_payment_status(quarter, year)
            
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            if current_status['paid']:
                # Marquer comme non payé
                cursor.execute("""
                    UPDATE social_contributions 
                    SET payment_date = NULL 
                    WHERE period = ?
                """, (period,))
                
                # Supprimer l'entrée de dépense si elle existe
                cursor.execute("""
                    DELETE FROM expenses 
                    WHERE description LIKE ? AND category = 'Cotisations URSSAF'
                """, (f"%T{quarter} {year}%",))
                
                QMessageBox.information(self, "Succès", f"Cotisation T{quarter} {year} marquée comme NON PAYÉE")
                
            else:
                # Marquer comme payé
                from datetime import datetime
                payment_date = datetime.now().strftime("%Y-%m-%d")
                
                cursor.execute("""
                    UPDATE social_contributions 
                    SET payment_date = ? 
                    WHERE period = ?
                """, (payment_date, period))
                
                # Créer une entrée de dépense pour la cotisation payée
                quarter_data = self.financial_manager.calculate_urssaf(quarter, year)
                if quarter_data.get('total_cotisation', 0) > 0:
                    self.db_manager.create_urssaf_expense_entry(
                        quarter, year, quarter_data['total_cotisation'], payment_date
                    )
                
                QMessageBox.information(self, "Succès", f"Cotisation T{quarter} {year} marquée comme PAYÉE")
            
            conn.commit()
            self.refresh_urssaf_table()
            
            # Rafraîchir le bilan comptable
            if hasattr(self, 'live_accounting'):
                self.live_accounting.load_accounting_data()
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors du changement de statut: {str(e)}")
    
    def recalculate_all_urssaf(self):
        """Recalcule automatiquement toutes les cotisations URSSAF de l'année"""
        try:
            year = self.urssaf_year_spin.value()
            
            reply = QMessageBox.question(
                self, "Confirmer recalcul",
                f"Recalculer automatiquement toutes les cotisations URSSAF pour {year} ?\n"
                f"Cela mettra à jour les montants basés sur les factures payées.",
                QMessageBox.Yes | QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                for quarter in range(1, 5):
                    # Calculer et sauvegarder les cotisations
                    quarter_data = self.financial_manager.calculate_urssaf(quarter, year)
                    
                    if quarter_data.get('total_cotisation', 0) > 0:
                        # Créer ou mettre à jour l'entrée dans social_contributions
                        period = f"{year}-Q{quarter}"
                        conn = self.db_manager.get_connection()
                        cursor = conn.cursor()
                        
                        # Vérifier si l'entrée existe
                        cursor.execute("SELECT id FROM social_contributions WHERE period = ?", (period,))
                        existing = cursor.fetchone()
                        
                        if existing:
                            # Mettre à jour
                            cursor.execute("""
                                UPDATE social_contributions 
                                SET amount = ?, calculated_from_invoices = 1
                                WHERE period = ?
                            """, (quarter_data['total_cotisation'], period))
                        else:
                            # Créer
                            cursor.execute("""
                                INSERT INTO social_contributions (amount, period, calculated_from_invoices)
                                VALUES (?, ?, 1)
                            """, (quarter_data['total_cotisation'], period))
                        
                        conn.commit()
                
                QMessageBox.information(self, "Succès", 
                    f"Toutes les cotisations URSSAF pour {year} ont été recalculées automatiquement.")
                self.refresh_urssaf_table()
                
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors du recalcul: {str(e)}")
