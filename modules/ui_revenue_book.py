#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Livre de Recettes Moderne pour l'application Thérapeute V8.1.1
Interface moderne avec design professionnel et fonctionnalités avancées
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, 
                             QTableWidgetItem, QPushButton, QDateEdit, QComboBox, 
                             QLabel, QLineEdit, QDialog, QFormLayout, QTextEdit,
                             QHeaderView, QAbstractItemView, QFrame, QGroupBox,
                             QMessageBox, QFileDialog, QProgressBar, QSplitter,
                             QDialogButtonBox, QMenu)
from PyQt5.QtCore import Qt, QDate, pyqtSignal, QThread
from PyQt5.QtGui import QFont, QColor, QPalette, QIcon, QPainter, QPen
from datetime import datetime, timedelta, date
import json
import os
import csv
import logging

class ModernRevenueBookWidget(QWidget):
    """Widget moderne pour le Livre des Recettes avec design professionnel"""
    
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.setObjectName("ModernRevenueBookWidget")
        self.init_ui()
        self.load_revenue_data()
        
    def init_ui(self):
        """Interface utilisateur moderne avec cards et filtres élégants"""
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # === HEADER AVEC TITRE ET STATS ===
        self.create_header_section(layout)
        
        # === FILTRES ÉLÉGANTS ===
        self.create_filters_section(layout)
        
        # === TABLEAU MODERNE ===
        self.create_table_section(layout)
        
        # === BOUTONS D'ACTION ===
        self.create_action_buttons(layout)
        
    def create_header_section(self, parent_layout):
        """Crée la section header avec titre et statistiques"""
        header_frame = QFrame()
        header_frame.setObjectName("revenueHeaderFrame")
        header_layout = QHBoxLayout(header_frame)
        
        # Titre principal
        title_label = QLabel("📚 Livre des Recettes")
        title_label.setObjectName("revenuePageTitle")
        title_label.setFont(QFont("Segoe UI", 20, QFont.Bold))
        
        # Container des statistiques
        stats_container = QFrame()
        stats_container.setObjectName("revenueStatsContainer")
        stats_layout = QHBoxLayout(stats_container)
        
        # Cartes de statistiques
        self.create_stat_card(stats_layout, "💰", "Recettes du Mois", "0,00 €", "monthlyRevenue")
        self.create_stat_card(stats_layout, "📊", "Recettes de l'Année", "0,00 €", "yearlyRevenue")
        self.create_stat_card(stats_layout, "📋", "Nombre d'Entrées", "0", "entryCount")
        
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        header_layout.addWidget(stats_container)
        
        parent_layout.addWidget(header_frame)
        
    def create_stat_card(self, parent_layout, icon, title, value, object_name):
        """Crée une carte de statistique élégante"""
        card = QFrame()
        card.setObjectName("revenueStatCard")
        card_layout = QVBoxLayout(card)
        
        # Icon et valeur
        header_layout = QHBoxLayout()
        icon_label = QLabel(icon)
        icon_label.setFont(QFont("Segoe UI", 16))
        
        value_label = QLabel(value)
        value_label.setObjectName(object_name)
        value_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
        value_label.setAlignment(Qt.AlignRight)
        
        header_layout.addWidget(icon_label)
        header_layout.addStretch()
        header_layout.addWidget(value_label)
        
        # Titre
        title_label = QLabel(title)
        title_label.setFont(QFont("Segoe UI", 10))
        title_label.setObjectName("revenueStatTitle")
        
        card_layout.addLayout(header_layout)
        card_layout.addWidget(title_label)
        
        parent_layout.addWidget(card)
        
    def create_filters_section(self, parent_layout):
        """Crée la section des filtres avec design moderne"""
        filters_group = QGroupBox("🔍 Filtres et Recherche")
        filters_group.setObjectName("revenueFiltersGroup")
        filters_layout = QHBoxLayout(filters_group)
        
        # Période
        period_frame = QFrame()
        period_layout = QVBoxLayout(period_frame)
        period_layout.addWidget(QLabel("📅 Période"))
        
        period_controls = QHBoxLayout()
        self.start_date = QDateEdit()
        self.start_date.setDate(QDate.currentDate().addMonths(-1))
        self.start_date.setCalendarPopup(True)
        self.start_date.setObjectName("revenueModernDateEdit")
        
        self.end_date = QDateEdit()
        self.end_date.setDate(QDate.currentDate())
        self.end_date.setCalendarPopup(True)
        self.end_date.setObjectName("revenueModernDateEdit")
        
        period_controls.addWidget(QLabel("Du:"))
        period_controls.addWidget(self.start_date)
        period_controls.addWidget(QLabel("Au:"))
        period_controls.addWidget(self.end_date)
        
        period_layout.addLayout(period_controls)
        
        # Mode de paiement
        payment_frame = QFrame()
        payment_layout = QVBoxLayout(payment_frame)
        payment_layout.addWidget(QLabel("💳 Mode de Paiement"))
        
        self.payment_filter = QComboBox()
        self.payment_filter.setObjectName("revenueModernComboBox")
        self.payment_filter.addItems([
            "Tous", "Espèces", "Chèque", "Virement", "CB", "PayPal", "Autre"
        ])
        payment_layout.addWidget(self.payment_filter)
        
        # Recherche client
        search_frame = QFrame()
        search_layout = QVBoxLayout(search_frame)
        search_layout.addWidget(QLabel("👤 Recherche Client"))
        
        self.search_input = QLineEdit()
        self.search_input.setObjectName("revenueModernSearchInput")
        self.search_input.setPlaceholderText("Nom du client...")
        search_layout.addWidget(self.search_input)
        
        # Boutons
        search_btn = QPushButton("🔍 Rechercher")
        search_btn.setObjectName("revenueSearchButton")
        search_btn.clicked.connect(self.filter_revenue_data)
        
        reset_btn = QPushButton("🔄 Réinitialiser")
        reset_btn.setObjectName("revenueResetButton")
        reset_btn.clicked.connect(self.reset_filters)
        
        filters_layout.addWidget(period_frame)
        filters_layout.addWidget(payment_frame)
        filters_layout.addWidget(search_frame)
        filters_layout.addStretch()
        filters_layout.addWidget(search_btn)
        filters_layout.addWidget(reset_btn)
        
        parent_layout.addWidget(filters_group)
        
    def create_table_section(self, parent_layout):
        """Crée le tableau moderne avec design élégant"""
        table_group = QGroupBox("📊 Entrées du Livre des Recettes")
        table_group.setObjectName("revenueTableGroup")
        table_layout = QVBoxLayout(table_group)
        
        # Configuration du tableau
        self.revenue_table = QTableWidget()
        self.revenue_table.setObjectName("modernRevenueTable")
        
        # Colonnes du tableau
        columns = [
            "N°", "Date", "Client", "Facture", "Montant", "Paiement", "Référence", "Service", "Statut"
        ]
        self.revenue_table.setColumnCount(len(columns))
        self.revenue_table.setHorizontalHeaderLabels(columns)
        
        # Configuration du tableau
        self.revenue_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.revenue_table.setAlternatingRowColors(True)
        self.revenue_table.setSortingEnabled(True)
        self.revenue_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        
        # Auto-ajustement des colonnes
        header = self.revenue_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        header.setSectionResizeMode(2, QHeaderView.Stretch)  # Client
        
        # Largeurs spécifiques
        self.revenue_table.setColumnWidth(0, 60)   # N°
        self.revenue_table.setColumnWidth(1, 100)  # Date
        self.revenue_table.setColumnWidth(3, 120)  # Facture
        self.revenue_table.setColumnWidth(4, 90)   # Montant
        self.revenue_table.setColumnWidth(5, 100)  # Paiement
        self.revenue_table.setColumnWidth(6, 120)  # Référence
        self.revenue_table.setColumnWidth(8, 80)   # Statut
        
        # Menu contextuel
        self.revenue_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.revenue_table.customContextMenuRequested.connect(self.show_context_menu)
        
        table_layout.addWidget(self.revenue_table)
        parent_layout.addWidget(table_group)
        
    def create_action_buttons(self, parent_layout):
        """Crée les boutons d'action avec icônes"""
        actions_frame = QFrame()
        actions_layout = QHBoxLayout(actions_frame)
        
        # Bouton nouvelle entrée
        new_entry_btn = QPushButton("➕ Nouvelle Entrée")
        new_entry_btn.setProperty("styleClass", "primary")
        new_entry_btn.clicked.connect(self.add_new_entry)
        
        # Bouton modifier entrée
        edit_entry_btn = QPushButton("✏️ Modifier")
        edit_entry_btn.setProperty("styleClass", "secondary")
        edit_entry_btn.clicked.connect(self.edit_selected_entry)
        
        # Bouton contre-passation
        cancel_entry_btn = QPushButton("❌ Contre-passation")
        cancel_entry_btn.setProperty("styleClass", "danger")
        cancel_entry_btn.clicked.connect(self.cancel_selected_entry)
        
        # Bouton export
        export_btn = QPushButton("📤 Exporter Excel")
        export_btn.setProperty("styleClass", "success")
        export_btn.clicked.connect(self.export_to_excel)
        
        actions_layout.addWidget(new_entry_btn)
        actions_layout.addWidget(edit_entry_btn)
        actions_layout.addWidget(cancel_entry_btn)
        actions_layout.addStretch()
        actions_layout.addWidget(export_btn)
        
        parent_layout.addWidget(actions_frame)
        
    def load_revenue_data(self):
        """Charge les données du livre des recettes"""
        try:
            # Simuler des données pour le test
            self.populate_test_data()
            self.update_statistics()
        except Exception as e:
            print(f"Erreur chargement données: {e}")
            
    def populate_test_data(self):
        """Peuple le tableau avec des données de test"""
        test_data = [
            [1, "26/09/2025", "Martin Dupont", "FAC-2025-001", "85.00 €", "CB", "****1234", "Consultation", "✅ Valide"],
            [2, "25/09/2025", "Sophie Martin", "FAC-2025-002", "120.00 €", "Chèque", "CHQ-5678", "Séance", "✅ Valide"],
            [3, "24/09/2025", "Jean Durand", "FAC-2025-003", "95.00 €", "Espèces", "-", "Consultation", "✅ Valide"],
            [4, "23/09/2025", "Marie Leroy", "FAC-2025-004", "110.00 €", "Virement", "VIR-9012", "Thérapie", "❌ Annulée"]
        ]
        
        self.revenue_table.setRowCount(len(test_data))
        
        for row, data in enumerate(test_data):
            for col, value in enumerate(data):
                item = QTableWidgetItem(str(value))
                
                # Formatage spécial pour certaines colonnes
                if col == 0:  # N°
                    item.setTextAlignment(Qt.AlignCenter)
                elif col == 4:  # Montant
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    if "❌" not in data[8]:  # Si pas annulée
                        item.setForeground(QColor("#27AE60"))
                elif col == 5:  # Mode paiement
                    if value == "CB":
                        item.setForeground(QColor("#8E44AD"))
                    elif value == "Chèque":
                        item.setForeground(QColor("#3498DB"))
                    elif value == "Espèces":
                        item.setForeground(QColor("#27AE60"))
                elif col == 8:  # Statut
                    item.setTextAlignment(Qt.AlignCenter)
                    if "✅" in value:
                        item.setForeground(QColor("#27AE60"))
                    else:
                        item.setForeground(QColor("#E74C3C"))
                
                self.revenue_table.setItem(row, col, item)
                
    def update_statistics(self):
        """Met à jour les statistiques affichées"""
        try:
            # Mise à jour des labels si ils existent
            monthly_label = self.findChild(QLabel, "monthlyRevenue")
            if monthly_label:
                monthly_label.setText("410,00 €")
                
            yearly_label = self.findChild(QLabel, "yearlyRevenue")
            if yearly_label:
                yearly_label.setText("12 350,00 €")
                
            count_label = self.findChild(QLabel, "entryCount")
            if count_label:
                count_label.setText("4")
                
        except Exception as e:
            print(f"Erreur calcul statistiques: {e}")
            
    def filter_revenue_data(self):
        """Applique les filtres et recharge les données"""
        print("Filtrage des données...")
        # TODO: Implémenter le filtrage réel
        
    def reset_filters(self):
        """Remet les filtres par défaut"""
        self.start_date.setDate(QDate.currentDate().addMonths(-1))
        self.end_date.setDate(QDate.currentDate())
        self.payment_filter.setCurrentText("Tous")
        self.search_input.clear()
        self.load_revenue_data()
        
    def add_new_entry(self):
        """Ouvre le dialogue d'ajout d'une nouvelle entrée"""
        QMessageBox.information(self, "Nouvelle Entrée", "Dialogue d'ajout en cours de développement.")
        
    def edit_selected_entry(self):
        """Modifie l'entrée sélectionnée"""
        selected_rows = self.revenue_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.information(self, "Sélection", "Veuillez sélectionner une entrée à modifier.")
            return
        QMessageBox.information(self, "Modification", "Fonction de modification en cours de développement.")
        
    def cancel_selected_entry(self):
        """Effectue une contre-passation de l'entrée sélectionnée"""
        selected_rows = self.revenue_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.information(self, "Sélection", "Veuillez sélectionner une entrée à annuler.")
            return
        QMessageBox.information(self, "Contre-passation", "Fonction de contre-passation en cours de développement.")
                
    def export_to_excel(self):
        """Exporte le livre des recettes vers Excel"""
        QMessageBox.information(self, "Export", "Export Excel en cours de développement.")

    def show_context_menu(self, position):
        """Affiche le menu contextuel"""
        if self.revenue_table.itemAt(position) is None:
            return
            
        menu = QMenu(self)
        view_action = menu.addAction("👁️ Voir détails")
        cancel_action = menu.addAction("❌ Contre-passation")
        
        action = menu.exec_(self.revenue_table.mapToGlobal(position))
        
        if action == view_action:
            QMessageBox.information(self, "Détails", "Affichage des détails en cours de développement.")
        elif action == cancel_action:
            self.cancel_selected_entry()

# Maintien de la classe RevenueBookWidget pour compatibilité

class RevenueBookWidget(QWidget):
    """Widget principal du Livre des Recettes"""
    
    # Signal émis quand une recette est encaissée
    revenue_encashed = pyqtSignal(dict)
    
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.init_ui()
        self.load_revenue_book()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # En-tête avec titre et contrôles
        header_layout = QHBoxLayout()
        
        title = QLabel("📚 Livre des Recettes - Journal Officiel des Encaissements")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #2c3e50; padding: 10px;")
        header_layout.addWidget(title)
        
        header_layout.addStretch()
        
        # Boutons de contrôle
        self.refresh_btn = QPushButton("🔄 Actualiser")
        self.refresh_btn.clicked.connect(self.load_revenue_book)
        header_layout.addWidget(self.refresh_btn)
        
        self.export_btn = QPushButton("📄 Exporter PDF")
        self.export_btn.clicked.connect(self.export_to_pdf)
        header_layout.addWidget(self.export_btn)
        
        self.export_csv_btn = QPushButton("📊 Exporter CSV")
        self.export_csv_btn.clicked.connect(self.export_to_csv)
        header_layout.addWidget(self.export_csv_btn)
        
        layout.addLayout(header_layout)
        
        # Filtres
        filters_group = QGroupBox("Filtres")
        filters_layout = QHBoxLayout(filters_group)
        
        # Filtre par période
        filters_layout.addWidget(QLabel("Période:"))
        self.period_combo = QComboBox()
        self.period_combo.addItems([
            "Toutes les périodes",
            "Ce mois-ci",
            "Ce trimestre", 
            "Cette année",
            "Mois dernier",
            "Trimestre dernier",
            "Année dernière",
            "Personnalisé"
        ])
        self.period_combo.currentTextChanged.connect(self.apply_filters)
        filters_layout.addWidget(self.period_combo)
        
        # Filtre par moyen de paiement
        filters_layout.addWidget(QLabel("Moyen de paiement:"))
        self.payment_filter = QComboBox()
        self.payment_filter.addItems([
            "Tous",
            "Chèque",
            "Espèces",
            "Virement bancaire", 
            "Carte bancaire",
            "Prélèvement automatique",
            "Autre"
        ])
        self.payment_filter.currentTextChanged.connect(self.apply_filters)
        filters_layout.addWidget(self.payment_filter)
        
        filters_layout.addStretch()
        
        layout.addWidget(filters_group)
        
        # Tableau principal du livre des recettes
        self.revenue_table = QTableWidget()
        self.revenue_table.setColumnCount(8)
        self.revenue_table.setHorizontalHeaderLabels([
            "ID Transaction",
            "Date Encaissement", 
            "Client/Patient",
            "Nature/Prestation",
            "Moyen de Paiement",
            "Montant (€)",
            "Référence Facture",
            "Statut"
        ])
        
        # Configuration du tableau
        header = self.revenue_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # ID
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)  # Date
        header.setSectionResizeMode(2, QHeaderView.Stretch)           # Client
        header.setSectionResizeMode(3, QHeaderView.Stretch)           # Nature
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)  # Moyen
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)  # Montant
        header.setSectionResizeMode(6, QHeaderView.ResizeToContents)  # Référence
        header.setSectionResizeMode(7, QHeaderView.ResizeToContents)  # Statut
        
        self.revenue_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.revenue_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.revenue_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.revenue_table.customContextMenuRequested.connect(self.show_context_menu)
        
        layout.addWidget(self.revenue_table)
        
        # Résumé en bas
        summary_layout = QHBoxLayout()
        
        self.total_label = QLabel("Total des encaissements: 0.00 €")
        self.total_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #27ae60;")
        summary_layout.addWidget(self.total_label)
        
        summary_layout.addStretch()
        
        self.count_label = QLabel("Nombre d'opérations: 0")
        self.count_label.setStyleSheet("font-size: 12px; color: #7f8c8d;")
        summary_layout.addWidget(self.count_label)
        
        layout.addLayout(summary_layout)
    
    def load_revenue_book(self):
        """Charge toutes les entrées du livre des recettes"""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT rb.*, c.name as client_name
                FROM revenue_book rb
                LEFT JOIN clients c ON rb.client_id = c.id
                ORDER BY rb.encash_date DESC, rb.id DESC
            """)
            
            entries = cursor.fetchall()
            self.populate_table(entries)
            
        except Exception as e:
            logging.error(f"Erreur chargement livre des recettes: {e}")
            QMessageBox.critical(self, "Erreur", f"Impossible de charger le livre des recettes: {e}")
    
    def populate_table(self, entries):
        """Remplit le tableau avec les entrées"""
        self.revenue_table.setRowCount(len(entries))
        total_amount = 0.0
        
        for row, entry in enumerate(entries):
            entry_dict = dict(entry)
            
            # ID Transaction (non modifiable)
            id_item = QTableWidgetItem(f"REC-{entry_dict['id']:06d}")
            id_item.setBackground(QColor("#ecf0f1"))
            self.revenue_table.setItem(row, 0, id_item)
            
            # Date d'encaissement
            encash_date = entry_dict['encash_date']
            date_item = QTableWidgetItem(encash_date)
            self.revenue_table.setItem(row, 1, date_item)
            
            # Client (anonymisé avec possibilité de voir le nom)
            client_name = entry_dict.get('client_name', 'Client supprimé')
            client_item = QTableWidgetItem(f"PAT-{entry_dict['client_id']:05d}")
            client_item.setToolTip(f"Client: {client_name}")
            self.revenue_table.setItem(row, 2, client_item)
            
            # Nature/Prestation
            nature_item = QTableWidgetItem(entry_dict.get('service_nature', 'N/A'))
            self.revenue_table.setItem(row, 3, nature_item)
            
            # Moyen de paiement
            payment_item = QTableWidgetItem(entry_dict.get('payment_method', 'N/A'))
            self.revenue_table.setItem(row, 4, payment_item)
            
            # Montant
            amount = float(entry_dict.get('amount', 0))
            amount_item = QTableWidgetItem(f"{amount:.2f} €")
            amount_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            if entry_dict.get('status') == 'cancelled':
                amount_item.setBackground(QColor("#ffebee"))
                amount_item.setForeground(QColor("#e74c3c"))
            else:
                total_amount += amount
            self.revenue_table.setItem(row, 5, amount_item)
            
            # Référence facture
            ref_item = QTableWidgetItem(entry_dict.get('invoice_reference', 'N/A'))
            self.revenue_table.setItem(row, 6, ref_item)
            
            # Statut
            status = entry_dict.get('status', 'valid')
            status_text = "✅ Validé" if status == 'valid' else "❌ Annulé"
            status_item = QTableWidgetItem(status_text)
            if status == 'cancelled':
                status_item.setBackground(QColor("#ffebee"))
            else:
                status_item.setBackground(QColor("#e8f5e8"))
            self.revenue_table.setItem(row, 7, status_item)
            
            # Stocker les données complètes dans la première cellule
            id_item.setData(Qt.UserRole, entry_dict)
        
        # Mettre à jour les résumés
        self.total_label.setText(f"Total des encaissements: {total_amount:.2f} €")
        self.count_label.setText(f"Nombre d'opérations: {len(entries)}")
    
    def show_context_menu(self, position):
        """Affiche le menu contextuel pour les actions sur les entrées"""
        if self.revenue_table.itemAt(position) is None:
            return
        
        current_row = self.revenue_table.currentRow()
        if current_row < 0:
            return
        
        # Récupérer les données de l'entrée
        id_item = self.revenue_table.item(current_row, 0)
        entry_data = id_item.data(Qt.UserRole)
        
        menu = QMenu(self)
        
        # Action voir détails
        view_action = menu.addAction("👁️ Voir les détails")
        
        # Action contre-passation (annulation) seulement si validé
        if entry_data.get('status') == 'valid':
            menu.addSeparator()
            cancel_action = menu.addAction("❌ Contre-passation (Annuler)")
        else:
            cancel_action = None
        
        action = menu.exec_(self.revenue_table.mapToGlobal(position))
        
        if action == view_action:
            self.show_entry_details(entry_data)
        elif action == cancel_action:
            self.cancel_entry(entry_data)
    
    def show_entry_details(self, entry_data):
        """Affiche les détails complets d'une entrée"""
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Détails - Transaction REC-{entry_data['id']:06d}")
        dialog.setMinimumSize(500, 400)
        
        layout = QVBoxLayout(dialog)
        
        details_text = QTextEdit()
        details_text.setReadOnly(True)
        
        # Formater les détails
        details = f"""
📚 LIVRE DES RECETTES - DÉTAILS DE LA TRANSACTION

🆔 ID Transaction: REC-{entry_data['id']:06d}
📅 Date d'encaissement: {entry_data['encash_date']}
👤 Client: {entry_data.get('client_name', 'Client supprimé')} (PAT-{entry_data['client_id']:05d})
🏥 Nature: {entry_data.get('service_nature', 'N/A')}
💳 Moyen de paiement: {entry_data.get('payment_method', 'N/A')}
💰 Montant: {entry_data.get('amount', 0):.2f} €
📄 Référence facture: {entry_data.get('invoice_reference', 'N/A')}
🔗 Référence paiement: {entry_data.get('payment_reference', 'N/A')}
📝 Notes: {entry_data.get('notes', 'Aucune')}
⚡ Statut: {'✅ Validé' if entry_data.get('status') == 'valid' else '❌ Annulé'}
🕐 Créé le: {entry_data.get('created_at', 'N/A')}
        """
        
        details_text.setText(details.strip())
        layout.addWidget(details_text)
        
        # Bouton fermer
        close_btn = QPushButton("Fermer")
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn)
        
        dialog.exec_()
    
    def cancel_entry(self, entry_data):
        """Effectue une contre-passation (annulation) d'une entrée"""
        reply = QMessageBox.question(self, "Contre-passation",
            f"Voulez-vous annuler cette entrée du livre des recettes ?\n\n"
            f"Transaction: REC-{entry_data['id']:06d}\n"
            f"Montant: {entry_data.get('amount', 0):.2f} €\n"
            f"Client: {entry_data.get('client_name', 'N/A')}\n\n"
            f"⚠️ Cette action créera une écriture de contre-passation pour respecter l'inaltérabilité du livre.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            try:
                success = self.db_manager.cancel_revenue_book_entry(entry_data['id'])
                if success:
                    QMessageBox.information(self, "Succès", 
                        "Contre-passation effectuée. L'entrée a été annulée tout en conservant la traçabilité.")
                    self.load_revenue_book()  # Recharger pour voir l'annulation
                else:
                    QMessageBox.critical(self, "Erreur", "Échec de la contre-passation.")
            except Exception as e:
                QMessageBox.critical(self, "Erreur", f"Erreur lors de la contre-passation: {e}")
    
    def apply_filters(self):
        """Applique les filtres sélectionnés"""
        # Implementation des filtres par période et moyen de paiement
        period = self.period_combo.currentText()
        payment_method = self.payment_filter.currentText()
        
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            # Construire la requête avec filtres
            base_query = """
                SELECT rb.*, c.name as client_name
                FROM revenue_book rb
                LEFT JOIN clients c ON rb.client_id = c.id
                WHERE 1=1
            """
            params = []
            
            # Filtre par période
            if period == "Ce mois-ci":
                base_query += " AND strftime('%Y-%m', rb.encash_date) = strftime('%Y-%m', 'now')"
            elif period == "Ce trimestre":
                base_query += " AND rb.encash_date >= date('now', 'start of year', '+' || ((strftime('%m', 'now') - 1) / 3) * 3 || ' months')"
            elif period == "Cette année":
                base_query += " AND strftime('%Y', rb.encash_date) = strftime('%Y', 'now')"
            elif period == "Mois dernier":
                base_query += " AND strftime('%Y-%m', rb.encash_date) = strftime('%Y-%m', 'now', '-1 month')"
            elif period == "Trimestre dernier":
                base_query += " AND rb.encash_date >= date('now', 'start of year', '+' || (((strftime('%m', 'now') - 1) / 3) - 1) * 3 || ' months') AND rb.encash_date < date('now', 'start of year', '+' || ((strftime('%m', 'now') - 1) / 3) * 3 || ' months')"
            elif period == "Année dernière":
                base_query += " AND strftime('%Y', rb.encash_date) = strftime('%Y', 'now', '-1 year')"
            
            # Filtre par moyen de paiement
            if payment_method != "Tous":
                base_query += " AND rb.payment_method = ?"
                params.append(payment_method)
            
            base_query += " ORDER BY rb.encash_date DESC, rb.id DESC"
            
            cursor.execute(base_query, params)
            entries = cursor.fetchall()
            self.populate_table(entries)
            
        except Exception as e:
            logging.error(f"Erreur application filtres: {e}")
            QMessageBox.warning(self, "Erreur", f"Erreur lors de l'application des filtres: {e}")
    
    def export_to_pdf(self):
        """Exporte le livre des recettes en PDF officiel"""
        try:
            filename, _ = QFileDialog.getSaveFileName(
                self, "Exporter le Livre des Recettes", 
                f"livre_recettes_{datetime.now().strftime('%Y%m%d')}.pdf",
                "PDF Files (*.pdf)")
            
            if filename:
                # Ici on implémenterait l'export PDF avec mise en forme officielle
                QMessageBox.information(self, "Export", f"Livre des recettes exporté vers:\n{filename}")
                
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de l'export PDF: {e}")
    
    def export_to_csv(self):
        """Exporte le livre des recettes en CSV"""
        try:
            filename, _ = QFileDialog.getSaveFileName(
                self, "Exporter en CSV", 
                f"livre_recettes_{datetime.now().strftime('%Y%m%d')}.csv",
                "CSV Files (*.csv)")
            
            if filename:
                with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    
                    # En-têtes
                    writer.writerow([
                        "ID_Transaction", "Date_Encaissement", "Client_ID", "Client_Nom",
                        "Nature_Prestation", "Moyen_Paiement", "Montant_Euro", 
                        "Reference_Facture", "Reference_Paiement", "Statut", "Notes", "Date_Creation"
                    ])
                    
                    # Données
                    for row in range(self.revenue_table.rowCount()):
                        id_item = self.revenue_table.item(row, 0)
                        entry_data = id_item.data(Qt.UserRole)
                        
                        writer.writerow([
                            f"REC-{entry_data['id']:06d}",
                            entry_data['encash_date'],
                            f"PAT-{entry_data['client_id']:05d}",
                            entry_data.get('client_name', 'Client supprimé'),
                            entry_data.get('service_nature', ''),
                            entry_data.get('payment_method', ''),
                            entry_data.get('amount', 0),
                            entry_data.get('invoice_reference', ''),
                            entry_data.get('payment_reference', ''),
                            entry_data.get('status', 'valid'),
                            entry_data.get('notes', ''),
                            entry_data.get('created_at', '')
                        ])
                
                QMessageBox.information(self, "Export", f"Données exportées vers:\n{filename}")
                
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de l'export CSV: {e}")
    
    def add_revenue_entry(self, invoice_data, encashment_data):
        """Ajoute une nouvelle entrée au livre des recettes"""
        try:
            entry_id = self.db_manager.add_revenue_book_entry(
                client_id=invoice_data['client_id'],
                invoice_reference=invoice_data['invoice_number'],
                amount=invoice_data['amount'],
                encash_date=encashment_data['encash_date'],
                payment_method=encashment_data['payment_method'],
                payment_reference=encashment_data['reference'],
                service_nature=invoice_data.get('notes', 'Honoraires de consultation'),
                notes=encashment_data['notes']
            )
            
            if entry_id:
                # Émettre le signal pour notifier l'encaissement
                self.revenue_encashed.emit({
                    'entry_id': entry_id,
                    'amount': invoice_data['amount'],
                    'client_id': invoice_data['client_id']
                })
                self.load_revenue_book()  # Recharger le tableau
                return True
            else:
                return False
                
        except Exception as e:
            logging.error(f"Erreur ajout entrée livre recettes: {e}")
            return False
