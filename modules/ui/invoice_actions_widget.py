from PyQt5.QtWidgets import QWidget, QHBoxLayout, QPushButton, QMessageBox


class InvoiceActionsWidget(QWidget):
    def __init__(self, db_manager, event_bus, invoice_list_widget, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.bus = event_bus
        self.list_widget = invoice_list_widget

        layout = QHBoxLayout(self)
        self.btn_paid = QPushButton("✅ Payé"); self.btn_paid.clicked.connect(lambda: self.apply_status('paid'))
        self.btn_pending = QPushButton("⏳ En attente"); self.btn_pending.clicked.connect(lambda: self.apply_status('pending'))
        self.btn_overdue = QPushButton("⚠️ En retard"); self.btn_overdue.clicked.connect(lambda: self.apply_status('overdue'))
        layout.addWidget(self.btn_paid)
        layout.addWidget(self.btn_pending)
        layout.addWidget(self.btn_overdue)
        layout.addStretch()

    def apply_status(self, new_status: str):
        invoice_id = self.list_widget.current_invoice_id()
        if not invoice_id:
            QMessageBox.warning(self, "Aucune sélection", "Sélectionnez une facture dans la liste.")
            return
        try:
            conn = self.db_manager.get_connection(); cur = conn.cursor()
            cur.execute("UPDATE invoices SET status = ? WHERE id = ?", (new_status, invoice_id))
            conn.commit()
            cur.execute("SELECT client_id FROM invoices WHERE id = ?", (invoice_id,))
            row = cur.fetchone(); client_id = row['client_id'] if row else None
            if client_id:
                self.bus.invoices_changed.emit(client_id)
            self.bus.invoice_status_changed.emit(invoice_id, new_status)
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de changer le statut: {e}")

from PyQt5.QtWidgets import QWidget, QHBoxLayout, QPushButton, QMessageBox


class InvoiceActionsWidget(QWidget):
    def __init__(self, db_manager, event_bus, invoice_list_widget, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.bus = event_bus
        self.list_widget = invoice_list_widget

        layout = QHBoxLayout(self)
        self.btn_paid = QPushButton("✅ Payé"); self.btn_paid.clicked.connect(lambda: self.apply_status('paid'))
        self.btn_pending = QPushButton("⏳ En attente"); self.btn_pending.clicked.connect(lambda: self.apply_status('pending'))
        self.btn_overdue = QPushButton("⚠️ En retard"); self.btn_overdue.clicked.connect(lambda: self.apply_status('overdue'))
        layout.addWidget(self.btn_paid)
        layout.addWidget(self.btn_pending)
        layout.addWidget(self.btn_overdue)
        layout.addStretch()

    def apply_status(self, new_status: str):
        invoice_id = self.list_widget.current_invoice_id()
        if not invoice_id:
            QMessageBox.warning(self, "Aucune sélection", "Sélectionnez une facture dans la liste.")
            return
        try:
            conn = self.db_manager.get_connection(); cur = conn.cursor()
            cur.execute("UPDATE invoices SET status = ? WHERE id = ?", (new_status, invoice_id))
            conn.commit()
            # Récupérer client id pour rafraîchir
            cur.execute("SELECT client_id FROM invoices WHERE id = ?", (invoice_id,))
            row = cur.fetchone(); client_id = row['client_id'] if row else None
            if client_id:
                self.bus.invoices_changed.emit(client_id)
            self.bus.invoice_status_changed.emit(invoice_id, new_status)
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de changer le statut: {e}")
