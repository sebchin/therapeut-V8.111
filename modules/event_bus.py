from PyQt5.QtCore import QObject, pyqtSignal


class EventBus(QObject):
    client_selected = pyqtSignal(int)
    invoices_changed = pyqtSignal(int)
    invoice_status_changed = pyqtSignal(int, str)
    appointment_created = pyqtSignal(dict)
    email_sent = pyqtSignal(dict)
    request_refresh_agenda = pyqtSignal()


