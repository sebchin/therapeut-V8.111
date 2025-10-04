# Fichier : modules/ui_invoice_editor.py
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QGroupBox, QFormLayout,
                             QLabel, QTableWidget, QPushButton, QComboBox, QDateEdit,
                             QTableWidgetItem, QHeaderView, QAbstractItemView, QMessageBox,
                             QDialogButtonBox)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt, QDate

class InvoiceEditorDialog(QDialog):
    def __init__(self, client_data, therapist_data, all_services, next_invoice_number, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Création d'une Facture")
        self.setMinimumSize(800, 600)
        
        self.current_client_id = client_data['id']
        self.is_tva_applicable = bool(therapist_data.get('tva_applicable', 0))
        self.all_services = all_services

        main_layout = QVBoxLayout(self)
        title = QLabel("Création d'une Facture")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        
        top_layout = QHBoxLayout()
        client_group = QGroupBox("Client")
        client_form = QFormLayout(client_group)
        self.client_name_label = QLabel(client_data['name'])
        self.client_address_label = QLabel(client_data['address'] or 'Non spécifiée')
        client_form.addRow("Client:", self.client_name_label)
        client_form.addRow("Adresse:", self.client_address_label)
        
        invoice_group = QGroupBox("Informations Facture")
        invoice_form = QFormLayout(invoice_group)
        self.invoice_number_label = QLabel(next_invoice_number)
        self.issue_date_edit = QDateEdit(QDate.currentDate())
        self.issue_date_edit.setCalendarPopup(True)
        self.due_date_edit = QDateEdit(QDate.currentDate().addDays(30))
        self.due_date_edit.setCalendarPopup(True)
        invoice_form.addRow("Numéro de Facture:", self.invoice_number_label)
        invoice_form.addRow("Date d'émission:", self.issue_date_edit)
        invoice_form.addRow("Date d'échéance:", self.due_date_edit)
        
        top_layout.addWidget(client_group, 1)
        top_layout.addWidget(invoice_group, 1)
        
        items_group = QGroupBox("Lignes de la facture")
        items_layout = QVBoxLayout(items_group)
        self.items_table = QTableWidget()
        self.items_table.setColumnCount(6)
        self.items_table.setHorizontalHeaderLabels(["Description", "Date Prestation", "Quantité", "Prix U. HT", "TVA (%)", "Total Ligne HT"])
        self.items_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.items_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        
        add_item_layout = QHBoxLayout()
        self.services_combo = QComboBox()
        self.populate_services_combo()
        self.add_item_button = QPushButton("Ajouter la prestation")
        self.remove_item_button = QPushButton("Supprimer la ligne")
        add_item_layout.addWidget(self.services_combo, 1)
        add_item_layout.addWidget(self.add_item_button)
        add_item_layout.addWidget(self.remove_item_button)
        items_layout.addWidget(self.items_table)
        items_layout.addLayout(add_item_layout)

        totals_group = QGroupBox("Totaux")
        totals_layout = QFormLayout(totals_group)
        self.total_ht_label = QLabel("0.00 €")
        self.total_tva_label = QLabel("0.00 €")
        self.total_ttc_label = QLabel("0.00 €")
        totals_layout.addRow("Total Hors Taxes:", self.total_ht_label)
        totals_layout.addRow("Montant TVA:", self.total_tva_label)
        totals_layout.addRow("Total Toutes Taxes Comprises:", self.total_ttc_label)
        
        button_box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        
        main_layout.addWidget(title)
        main_layout.addLayout(top_layout)
        main_layout.addWidget(items_group)
        main_layout.addWidget(totals_group)
        main_layout.addWidget(button_box)
        
        self.add_item_button.clicked.connect(self.add_item_to_table)
        self.remove_item_button.clicked.connect(self.remove_selected_item)
        self.items_table.cellChanged.connect(self.update_totals)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)

    def populate_services_combo(self):
        self.services_combo.clear()
        self.services_combo.addItem("--- Choisissez une prestation ---", userData=None)
        for service in self.all_services:
            self.services_combo.addItem(service['description'], userData=service)

    def add_item_to_table(self):
        service_data = self.services_combo.currentData()
        if not service_data: return
        row_pos = self.items_table.rowCount()
        self.items_table.insertRow(row_pos)
        
        self.items_table.setItem(row_pos, 0, QTableWidgetItem(service_data['description']))
        date_edit = QDateEdit(QDate.currentDate())
        date_edit.setCalendarPopup(True)
        self.items_table.setCellWidget(row_pos, 1, date_edit)
        self.items_table.setItem(row_pos, 2, QTableWidgetItem("1.0"))
        self.items_table.setItem(row_pos, 3, QTableWidgetItem(f"{service_data['default_price']:.2f}"))
        self.items_table.setItem(row_pos, 4, QTableWidgetItem("20.0" if self.is_tva_applicable else "0.0"))
        self.items_table.setItem(row_pos, 5, QTableWidgetItem("0.00"))
        
        self.update_totals()

    def remove_selected_item(self):
        if self.items_table.currentRow() >= 0:
            self.items_table.removeRow(self.items_table.currentRow())
            self.update_totals()

    def update_totals(self, row=0, column=0):
        total_ht, total_tva = 0.0, 0.0
        self.items_table.blockSignals(True)
        for r in range(self.items_table.rowCount()):
            try:
                qty = float(self.items_table.item(r, 2).text().replace(',', '.'))
                price = float(self.items_table.item(r, 3).text().replace(',', '.'))
                vat_rate = float(self.items_table.item(r, 4).text().replace(',', '.'))
                line_total_ht = qty * price
                line_vat = line_total_ht * (vat_rate / 100.0)
                total_ht += line_total_ht
                total_tva += line_vat
                self.items_table.item(r, 5).setText(f"{line_total_ht:.2f}")
            except (ValueError, AttributeError):
                continue
        self.items_table.blockSignals(False)
        
        self.total_ht_label.setText(f"{total_ht:.2f} €")
        self.total_tva_label.setText(f"{total_tva:.2f} €")
        self.total_ttc_label.setText(f"{total_ht + total_tva:.2f} €")

    def get_invoice_data(self):
        if self.items_table.rowCount() == 0:
            QMessageBox.warning(self, "Erreur", "La facture ne peut pas être vide.")
            return None
        
        items = []
        for row in range(self.items_table.rowCount()):
            try:
                item = {
                    "description": self.items_table.item(row, 0).text(),
                    "service_date": self.items_table.cellWidget(row, 1).date().toString("yyyy-MM-dd"),
                    "quantity": float(self.items_table.item(row, 2).text().replace(',', '.')),
                    "unit_price": float(self.items_table.item(row, 3).text().replace(',', '.')),
                    "vat_rate": float(self.items_table.item(row, 4).text().replace(',', '.'))
                }
                items.append(item)
            except (ValueError, AttributeError) as e:
                QMessageBox.warning(self, "Erreur de saisie", f"Données invalides à la ligne {row + 1}.\n{e}")
                return None
        
        return {
            "client_id": self.current_client_id,
            "invoice_number": self.invoice_number_label.text(),
            "issue_date": self.issue_date_edit.date().toString("yyyy-MM-dd"),
            "due_date": self.due_date_edit.date().toString("yyyy-MM-dd"),
            "total_ht": float(self.total_ht_label.text().replace(' €', '')),
            "total_ttc": float(self.total_ttc_label.text().replace(' €', '')),
            "status": "Émise",
            "items": items
        }