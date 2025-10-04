from PyQt5.QtWidgets import QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem
from PyQt5.QtCore import Qt


class InvoiceListWidget(QWidget):
    """Liste des factures pour le client sélectionné (via EventBus)."""
    def __init__(self, db_manager, event_bus, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.bus = event_bus

        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Numéro", "Prestation", "Date", "Montant", "Statut"])
        self.table.setAlternatingRowColors(True)

        layout = QVBoxLayout(self)
        layout.addWidget(self.table)

        # Abonnements
        self.bus.client_selected.connect(self.on_client_selected)
        self.bus.invoices_changed.connect(self.on_client_selected)

        self._current_client_id = None

    def on_client_selected(self, client_id: int):
        self._current_client_id = client_id
        try:
            invoices = self.db_manager.get_invoices_for_client(client_id)
            self.load_invoices(invoices)
        except Exception:
            pass

    def load_invoices(self, invoices):
        self.table.setRowCount(0)
        for inv in invoices:
            row = self.table.rowCount()
            self.table.insertRow(row)
            num_item = QTableWidgetItem(inv['invoice_number']); num_item.setData(Qt.UserRole, inv['id'])
            self.table.setItem(row, 0, num_item)
            self.table.setItem(row, 1, QTableWidgetItem(inv.get('notes', '') or ''))
            self.table.setItem(row, 2, QTableWidgetItem(inv.get('date', '')))
            try:
                amount = float(inv['amount'])
                self.table.setItem(row, 3, QTableWidgetItem(f"{amount:.2f} €"))
            except Exception:
                self.table.setItem(row, 3, QTableWidgetItem(str(inv.get('amount', ''))))
            self.table.setItem(row, 4, QTableWidgetItem(inv.get('status', '')))

    def current_invoice_id(self):
        row = self.table.currentRow()
        item = self.table.item(row, 0) if row >= 0 else None
        return item.data(Qt.UserRole) if item else None

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem
from PyQt5.QtCore import Qt


class InvoiceListWidget(QWidget):
    def __init__(self, db_manager, event_bus, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.bus = event_bus

        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Numéro", "Prestation", "Date", "Montant", "Statut"])

        layout = QVBoxLayout(self)
        layout.addWidget(self.table)

        # Subscriptions
        self.bus.client_selected.connect(self.on_client_selected)
        self.bus.invoices_changed.connect(self.on_client_selected)

    def on_client_selected(self, client_id: int):
        try:
            invoices = self.db_manager.get_invoices_for_client(client_id)
            self.load_invoices(invoices)
        except Exception:
            pass

    def load_invoices(self, invoices):
        self.table.setRowCount(0)
        for inv in invoices:
            row = self.table.rowCount()
            self.table.insertRow(row)
            num_item = QTableWidgetItem(inv['invoice_number']); num_item.setData(Qt.UserRole, inv['id'])
            self.table.setItem(row, 0, num_item)
            self.table.setItem(row, 1, QTableWidgetItem(inv.get('notes', '')))
            self.table.setItem(row, 2, QTableWidgetItem(inv.get('date', '')))
            self.table.setItem(row, 3, QTableWidgetItem(f"{float(inv['amount']):.2f} €"))
            self.table.setItem(row, 4, QTableWidgetItem(inv.get('status', '')))

    def current_invoice_id(self):
        row = self.table.currentRow()
        item = self.table.item(row, 0) if row >= 0 else None
        return item.data(Qt.UserRole) if item else None
