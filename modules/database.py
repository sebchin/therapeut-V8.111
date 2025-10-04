# Fichier : modules/database.py
import sqlite3
import sys
import json
import os
import logging
import threading
from datetime import datetime, timedelta
from cryptography.fernet import Fernet, InvalidToken

# Import du système de debug
from modules.debug_logger import debug_logger, log_database_operation, log_operation

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

KEY_FILE = "secret.key"

def load_or_generate_key():
    # Prefer environment-provided secret to avoid writing keys to disk in shared repos
    env_key = os.environ.get('APP_SECRET_KEY')
    if env_key:
        return env_key.encode('utf-8')

    if not os.path.exists(KEY_FILE):
        key = Fernet.generate_key()
        try:
            with open(KEY_FILE, "wb") as key_file:
                key_file.write(key)
        except Exception as e:
            logging.warning(f"Impossible d'écrire le fichier de clé {KEY_FILE}: {e}")
    else:
        with open(KEY_FILE, "rb") as key_file:
            key = key_file.read()
    return key

key = load_or_generate_key()
cipher_suite = Fernet(key)

def encrypt_data(data):
    if not data: return None
    return cipher_suite.encrypt(data.encode('utf-8'))

def decrypt_data(encrypted_data):
    if not encrypted_data: return None
    try:
        return cipher_suite.decrypt(encrypted_data).decode('utf-8')
    except InvalidToken:
        logging.error("Erreur: Impossible de déchiffrer les données. Clé invalide ou données corrompues.")
        return None

class DatabaseManager:
    def __init__(self, db_name="theradb.db"):
        self.db_name = db_name
        self.conn = None
        self.logger = debug_logger.get_logger('database')
        self._local = threading.local()  # Thread-local storage pour les connexions
        
        try:
            self.logger.info(f"Initialisation de la base de données: {db_name}")
            self.connect()
            self.conn.execute("PRAGMA foreign_keys = ON;")
            self.create_tables()
            self._migrate_email_tables()
            self.logger.info("Base de données initialisée avec succès")
        except sqlite3.Error as e:
            self.logger.critical(f"Erreur lors de l'initialisation de la base de données: {e}")
            debug_logger.log_error_with_context(e, {'module': 'database', 'function': '__init__', 'db_name': db_name})
            # Ne pas appeler d'UI ni quitter le processus ici ; laisser l'appelant gérer
            raise RuntimeError(f"Impossible d'initialiser la base de données: {e}")

    def connect(self):
        self.conn = sqlite3.connect(self.db_name)
        self.conn.row_factory = sqlite3.Row

    def get_connection(self):
        """
        Retourne une connexion thread-safe à la base de données.
        Chaque thread obtient sa propre connexion.
        """
        thread_id = threading.get_ident()
        
        # Vérifier si ce thread a déjà une connexion
        if not hasattr(self._local, 'connection') or self._local.connection is None:
            try:
                # Créer une nouvelle connexion pour ce thread
                self._local.connection = sqlite3.connect(self.db_name)
                self._local.connection.row_factory = sqlite3.Row
                self._local.connection.execute("PRAGMA foreign_keys = ON;")
                self.logger.debug(f"Nouvelle connexion DB créée pour thread {thread_id}")
            except sqlite3.Error as e:
                self.logger.error(f"Erreur création connexion thread {thread_id}: {e}")
                raise
        
        # Tester la connexion
        try:
            self._local.connection.execute("SELECT 1")
            return self._local.connection
        except (sqlite3.ProgrammingError, sqlite3.OperationalError) as e:
            # Recréer la connexion si elle est fermée
            self.logger.warning(f"Reconnexion nécessaire pour thread {thread_id}: {e}")
            self._local.connection = sqlite3.connect(self.db_name)
            self._local.connection.row_factory = sqlite3.Row
            self._local.connection.execute("PRAGMA foreign_keys = ON;")
            return self._local.connection

    def create_tables(self):
        cursor = self.conn.cursor()
        
        # Table clients
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            civility TEXT DEFAULT 'Monsieur',
            address TEXT,
            email TEXT,
            phone TEXT,
            initial_consultation_date TEXT,
            notes TEXT,
            is_archived BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # Table sessions
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY,
            client_id INTEGER,
            date TEXT NOT NULL,
            note_data TEXT,
            template_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE
        )
        """)
        
        # Table tests
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS tests (
            id INTEGER PRIMARY KEY,
            client_id INTEGER,
            test_name TEXT NOT NULL,
            test_data TEXT,
            date TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE
        )
        """)
        
        # Table invoices
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY,
            client_id INTEGER,
            invoice_number TEXT UNIQUE,
            amount REAL NOT NULL,
            date TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE
        )
        """)
        
        # Table objectives
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS objectives (
            id INTEGER PRIMARY KEY,
            client_id INTEGER,
            objective_text TEXT NOT NULL,
            is_achieved BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE
        )
        """)
        
        # Table appointments
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY,
            client_id INTEGER,
            title TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            notes TEXT,
            reminder_sent BOOLEAN DEFAULT 0,
            reminder_2_days BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE
        )
        """)
        
        # Table de configuration email
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS email_config (
            id INTEGER PRIMARY KEY,
            email TEXT NOT NULL,
            password TEXT NOT NULL,
            sender_name TEXT,
            cabinet_address TEXT,
            smtp_server TEXT NOT NULL,
            smtp_port INTEGER NOT NULL,
            use_tls BOOLEAN DEFAULT 1,
            auto_send BOOLEAN DEFAULT 1,
            confirmation_template TEXT,
            custom_message TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # Table des logs d'emails
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS email_logs (
            id INTEGER PRIMARY KEY,
            appointment_id INTEGER,
            email TEXT NOT NULL,
            status TEXT NOT NULL,
            error_message TEXT,
            sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (appointment_id) REFERENCES appointments (id) ON DELETE CASCADE
        )
        """)
        
        # Tables comptables
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS social_contributions (
            id INTEGER PRIMARY KEY,
            amount REAL,
            period TEXT,
            payment_date DATE,
            calculated_from_invoices BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP
        )
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY,
            description TEXT,
            amount REAL,
            date DATE,
            category TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS expense_templates (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            amount REAL,
            category TEXT,
            is_recurring BOOLEAN DEFAULT 0,
            frequency TEXT DEFAULT 'monthly',
            is_default BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS bank_account (
            id INTEGER PRIMARY KEY,
            balance REAL,
            date DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS assets (
            id INTEGER PRIMARY KEY,
            description TEXT,
            value REAL,
            purchase_date DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS supplier_debts (
            id INTEGER PRIMARY KEY,
            supplier_name TEXT,
            amount REAL,
            due_date DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # Table note_templates
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS note_templates (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            structure TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # Table therapist_info
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS therapist_info (
            id INTEGER PRIMARY KEY,
            name TEXT,
            address TEXT,
            phone TEXT,
            email TEXT,
            license_number TEXT,
            siret TEXT,
            rcp_info TEXT,
            bank_info TEXT,
            tva_applicable BOOLEAN DEFAULT 0,
            legal_form TEXT,
            vat_number TEXT,
            late_payment_mention TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # Table smtp_settings
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS smtp_settings (
            id INTEGER PRIMARY KEY,
            host TEXT,
            port INTEGER,
            username TEXT,
            password TEXT,
            sender_name TEXT,
            sender_email TEXT,
            use_tls BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # Table services
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS services (
            id INTEGER PRIMARY KEY,
            description TEXT NOT NULL,
            default_price REAL NOT NULL,
            duration_minutes INTEGER DEFAULT 60,
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # Table personal_events pour les événements du thérapeute
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS personal_events (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # Table des entrées de revenus (factures payées) - ancienne version
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS revenue_entries (
            id INTEGER PRIMARY KEY,
            date DATE NOT NULL,
            amount REAL NOT NULL,
            client_name TEXT NOT NULL,
            service_description TEXT,
            invoice_number TEXT,
            category TEXT DEFAULT 'Factures payées',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # Table revenue_book (Livre des Recettes officiel - conforme BNC/RGPD)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS revenue_book (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            invoice_reference TEXT NOT NULL,
            amount REAL NOT NULL,
            encash_date TEXT NOT NULL,
            payment_method TEXT NOT NULL,
            payment_reference TEXT,
            service_nature TEXT NOT NULL,
            notes TEXT,
            status TEXT DEFAULT 'valid',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            cancelled_at TIMESTAMP,
            FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE
        )
        """)
        
        self.conn.commit()
        
        # Initialiser les paramètres d'aide par défaut
        self._init_help_settings()
        
        # Initialiser les modèles de charges par défaut
        self.initialize_default_expense_templates()
        
        # Migration pour ajouter les nouveaux champs à therapist_info
        self._migrate_therapist_info_table()
        
        # Migration pour s'assurer que les tables email existent
        self._migrate_email_tables()
        
        # Migration pour s'assurer que les tables comptables existent
        self._migrate_accounting_tables()
        
        # Migration pour ajouter la civilité aux clients
        self._migrate_clients_table()
        self._migrate_appointments_table()
        self._migrate_personal_events_table()

    def _migrate_therapist_info_table(self):
        """Migration pour ajouter les nouveaux champs à therapist_info"""
        try:
            cursor = self.conn.cursor()
            
            # Vérifier si les nouveaux champs existent déjà
            cursor.execute("PRAGMA table_info(therapist_info)")
            columns = [column[1] for column in cursor.fetchall()]
            
            new_columns = [
                ('siret', 'TEXT'),
                ('rcp_info', 'TEXT'),
                ('bank_info', 'TEXT'),
                ('tva_applicable', 'BOOLEAN DEFAULT 0'),
                ('legal_form', 'TEXT'),
                ('vat_number', 'TEXT'),
                ('late_payment_mention', 'TEXT')
            ]
            
            for column_name, column_type in new_columns:
                if column_name not in columns:
                    cursor.execute(f"ALTER TABLE therapist_info ADD COLUMN {column_name} {column_type}")
            
            self.conn.commit()
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la migration therapist_info: {e}")

    def _migrate_email_tables(self):
        """Migration pour s'assurer que les tables email existent"""
        try:
            cursor = self.conn.cursor()
            
            # Vérifier si la table email_config existe
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name='email_config'
            """)
            if not cursor.fetchone():
                logging.info("Création de la table email_config...")
                cursor.execute("""
                CREATE TABLE email_config (
                    id INTEGER PRIMARY KEY,
                    email TEXT NOT NULL,
                    password TEXT NOT NULL,
                    sender_name TEXT,
                    cabinet_address TEXT,
                    smtp_server TEXT NOT NULL,
                    smtp_port INTEGER NOT NULL,
                    use_tls BOOLEAN DEFAULT 1,
                    auto_send BOOLEAN DEFAULT 1,
                    confirmation_template TEXT,
                    custom_message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """)
            
            # Vérifier si la colonne custom_message existe dans email_config
            cursor.execute("PRAGMA table_info(email_config)")
            columns = [column[1] for column in cursor.fetchall()]
            if 'custom_message' not in columns:
                logging.info("Ajout de la colonne custom_message à email_config...")
                cursor.execute("ALTER TABLE email_config ADD COLUMN custom_message TEXT")
            
            # Vérifier si la table email_logs existe
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name='email_logs'
            """)
            if not cursor.fetchone():
                logging.info("Création de la table email_logs...")
                cursor.execute("""
                CREATE TABLE email_logs (
                    id INTEGER PRIMARY KEY,
                    appointment_id INTEGER,
                    email TEXT NOT NULL,
                    status TEXT NOT NULL,
                    error_message TEXT,
                    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (appointment_id) REFERENCES appointments (id) ON DELETE CASCADE
                )
                """)
            
            self.conn.commit()
            logging.info("Migration des tables email terminée.")
            
        except sqlite3.Error as e:
            logging.error(f"Erreur migration tables email: {e}")

    def _migrate_accounting_tables(self):
        """Migration pour s'assurer que les tables comptables existent"""
        try:
            cursor = self.conn.cursor()
            
            # Liste des tables comptables à vérifier
            accounting_tables = [
                ('social_contributions', """
                CREATE TABLE social_contributions (
                    id INTEGER PRIMARY KEY,
                    amount REAL,
                    period TEXT,
                    payment_date DATE,
                    calculated_from_invoices BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP
                )
                """),
                ('expenses', """
                CREATE TABLE expenses (
                    id INTEGER PRIMARY KEY,
                    description TEXT,
                    amount REAL,
                    date DATE,
                    category TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """),
                ('bank_account', """
                CREATE TABLE bank_account (
                    id INTEGER PRIMARY KEY,
                    balance REAL,
                    date DATE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """),
                ('assets', """
                CREATE TABLE assets (
                    id INTEGER PRIMARY KEY,
                    description TEXT,
                    value REAL,
                    purchase_date DATE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """),
                ('supplier_debts', """
                CREATE TABLE supplier_debts (
                    id INTEGER PRIMARY KEY,
                    supplier_name TEXT,
                    amount REAL,
                    due_date DATE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """),
                ('app_settings', """
                CREATE TABLE app_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """)
            ]
            
            for table_name, create_sql in accounting_tables:
                cursor.execute("""
                    SELECT name FROM sqlite_master 
                    WHERE type='table' AND name=?
                """, (table_name,))
                if not cursor.fetchone():
                    logging.info(f"Création de la table {table_name}...")
                    cursor.execute(create_sql)
                else:
                    # Vérifier si les colonnes manquantes existent pour social_contributions
                    if table_name == 'social_contributions':
                        cursor.execute("PRAGMA table_info(social_contributions)")
                        columns = [column[1] for column in cursor.fetchall()]
                        if 'calculated_from_invoices' not in columns:
                            logging.info("Ajout de la colonne calculated_from_invoices...")
                            cursor.execute("""
                                ALTER TABLE social_contributions 
                                ADD COLUMN calculated_from_invoices BOOLEAN DEFAULT 0
                            """)
                        if 'updated_at' not in columns:
                            logging.info("Ajout de la colonne updated_at...")
                            cursor.execute("""
                                ALTER TABLE social_contributions 
                                ADD COLUMN updated_at TIMESTAMP
                            """)
            
            self.conn.commit()
            logging.info("Migration des tables comptables terminée.")
            
        except sqlite3.Error as e:
            logging.error(f"Erreur migration tables comptables: {e}")

    def _migrate_clients_table(self):
        """Migration pour ajouter la civilité aux clients"""
        try:
            cursor = self.conn.cursor()
            
            # Vérifier si la colonne civility existe
            cursor.execute("PRAGMA table_info(clients)")
            columns = [column[1] for column in cursor.fetchall()]
            if 'civility' not in columns:
                logging.info("Ajout de la colonne civility à la table clients...")
                cursor.execute("ALTER TABLE clients ADD COLUMN civility TEXT DEFAULT 'Monsieur'")
                self.conn.commit()
                logging.info("Colonne civility ajoutée avec succès")
            
        except sqlite3.Error as e:
            logging.error(f"Erreur migration table clients: {e}")

    def _migrate_appointments_table(self):
        """Migration pour ajouter la colonne reminder_2_days aux rendez-vous"""
        try:
            cursor = self.conn.cursor()
            
            # Vérifier si la colonne reminder_2_days existe
            cursor.execute("PRAGMA table_info(appointments)")
            columns = [column[1] for column in cursor.fetchall()]
            if 'reminder_2_days' not in columns:
                logging.info("Ajout de la colonne reminder_2_days à la table appointments...")
                cursor.execute("ALTER TABLE appointments ADD COLUMN reminder_2_days BOOLEAN DEFAULT 0")
                self.conn.commit()
                logging.info("Colonne reminder_2_days ajoutée avec succès")
            
        except sqlite3.Error as e:
            logging.error(f"Erreur migration table appointments: {e}")
            
    def _migrate_personal_events_table(self):
        """Migration pour ajouter les champs event_type et color à personal_events"""
        try:
            cursor = self.conn.cursor()
            
            # Vérifier si les champs existent déjà
            cursor.execute("PRAGMA table_info(personal_events)")
            columns = [column[1] for column in cursor.fetchall()]
            
            if 'event_type' not in columns:
                cursor.execute("ALTER TABLE personal_events ADD COLUMN event_type TEXT DEFAULT 'autre'")
                logging.info("Colonne event_type ajoutée à personal_events")
                
            if 'color' not in columns:
                cursor.execute("ALTER TABLE personal_events ADD COLUMN color TEXT DEFAULT '#95a5a6'")
                logging.info("Colonne color ajoutée à personal_events")
                
            # Renommer 'name' en 'title' si nécessaire pour la cohérence
            if 'name' in columns and 'title' not in columns:
                cursor.execute("ALTER TABLE personal_events ADD COLUMN title TEXT")
                cursor.execute("UPDATE personal_events SET title = name WHERE title IS NULL")
                logging.info("Colonne title ajoutée à personal_events")
                
            self.conn.commit()
            
        except sqlite3.Error as e:
            logging.error(f"Erreur migration table personal_events: {e}")

    def close(self):
        if self.conn:
            self.conn.close()
            self.conn = None  # Réinitialiser la variable de connexion

    # Méthodes pour les clients
    @log_operation("add_client")
    def add_client(self, name, address=None, email=None, phone=None, 
                   initial_consultation_date=None, notes=None):
        try:
            log_database_operation("INSERT", "clients", name=name, email=email)
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT INTO clients (name, address, email, phone, initial_consultation_date, notes)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (name, address, email, phone, initial_consultation_date, notes))
            self.conn.commit()
            client_id = cursor.lastrowid
            self.logger.info(f"Client ajouté avec succès: {name} (ID: {client_id})")
            return client_id
        except sqlite3.IntegrityError as e:
            self.logger.warning(f"Tentative d'ajout d'un client existant: {name}")
            return None
        except sqlite3.Error as e:
            self.logger.error(f"Erreur lors de l'ajout du client {name}: {e}")
            debug_logger.log_error_with_context(e, {'module': 'database', 'function': 'add_client', 'client_name': name})
            return None

    def get_all_clients(self, archived=False):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM clients WHERE is_archived = ? ORDER BY name
            """, (1 if archived else 0,))
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération des clients: {e}")
            return []

    def get_client_by_id(self, client_id):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM clients WHERE id = ?", (client_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération du client: {e}")
            return None

    def update_client(self, client_id, **kwargs):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            set_clauses = []
            values = []
            for key, value in kwargs.items():
                if key != 'id':
                    set_clauses.append(f"{key} = ?")
                    values.append(value)
            values.append(client_id)
            
            query = f"UPDATE clients SET {', '.join(set_clauses)} WHERE id = ?"
            cursor.execute(query, values)
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la mise à jour du client: {e}")
            return False

    @log_operation("delete_client")
    def delete_client(self, client_id):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # D'abord récupérer le nom du client pour supprimer les revenue_entries
            cursor.execute("SELECT name FROM clients WHERE id = ?", (client_id,))
            client_data = cursor.fetchone()
            client_name = client_data['name'] if client_data else None
            
            self.logger.info(f"Début suppression client ID {client_id} ({client_name})")
            log_database_operation("DELETE", "clients", client_id=client_id, client_name=client_name)
            
            # 1. Supprimer toutes les factures du client
            cursor.execute("SELECT COUNT(*) as count FROM invoices WHERE client_id = ?", (client_id,))
            invoice_count = cursor.fetchone()['count']
            self.logger.debug(f"Suppression de {invoice_count} factures pour le client {client_name}")
            
            cursor.execute("DELETE FROM invoices WHERE client_id = ?", (client_id,))
            
            # 2. Supprimer toutes les entrées revenue_entries pour ce client
            if client_name:
                cursor.execute("SELECT COUNT(*) as count FROM revenue_entries WHERE client_name = ?", (client_name,))
                revenue_count = cursor.fetchone()['count']
                self.logger.debug(f"Suppression de {revenue_count} entrées revenue pour le client {client_name}")
                
                cursor.execute("DELETE FROM revenue_entries WHERE client_name = ?", (client_name,))
            
            # 3. Supprimer tous les rendez-vous du client
            cursor.execute("SELECT COUNT(*) as count FROM appointments WHERE client_id = ?", (client_id,))
            appointment_count = cursor.fetchone()['count']
            self.logger.debug(f"Suppression de {appointment_count} rendez-vous pour le client {client_name}")
            
            cursor.execute("DELETE FROM appointments WHERE client_id = ?", (client_id,))
            
            # 4. Supprimer toutes les sessions/notes du client
            cursor.execute("SELECT COUNT(*) as count FROM sessions WHERE client_id = ?", (client_id,))
            session_count = cursor.fetchone()['count']
            self.logger.debug(f"Suppression de {session_count} sessions pour le client {client_name}")
            
            cursor.execute("DELETE FROM sessions WHERE client_id = ?", (client_id,))
            
            # 5. Enfin, supprimer le client lui-même
            cursor.execute("DELETE FROM clients WHERE id = ?", (client_id,))
            
            conn.commit()
            self.logger.info(f"Client {client_name} et toutes ses données supprimés avec succès")
            return cursor.rowcount > 0
            
        except sqlite3.Error as e:
            self.logger.error(f"Erreur lors de la suppression du client {client_id}: {e}")
            debug_logger.log_error_with_context(e, {'module': 'database', 'function': 'delete_client', 'client_id': client_id})
            return False

    def set_client_archive_status(self, client_id, is_archived):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE clients SET is_archived = ? WHERE id = ?", 
                         (is_archived, client_id))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la modification du statut archive: {e}")
            return False

    # Méthodes pour les sessions
    def add_session_note(self, client_id, template_id, note_data):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO sessions (client_id, date, note_data, template_id)
                VALUES (?, ?, ?, ?)
            """, (client_id, datetime.now().isoformat(), note_data, template_id))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de l'ajout de la note de séance: {e}")
            return None

    def get_sessions_for_client(self, client_id):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM sessions WHERE client_id = ? ORDER BY date DESC
            """, (client_id,))
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération des sessions: {e}")
            return []

    def get_session_by_id(self, session_id):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération de la session: {e}")
            return None

    def update_session_note(self, session_id, note_data):
        """Met à jour les données d'une note de séance"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE sessions SET note_data = ? WHERE id = ?
            """, (note_data, session_id))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la mise à jour de la note: {e}")
            return False

    def delete_session_note(self, session_id):
        """Supprime une note de séance"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM sessions WHERE id = ?
            """, (session_id,))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la suppression de la note: {e}")
            return False

    # Méthodes pour les tests
    def add_test_result(self, client_id, test_name, test_data):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO tests (client_id, test_name, test_data, date)
                VALUES (?, ?, ?, ?)
            """, (client_id, test_name, test_data, datetime.now().isoformat()))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de l'ajout du test: {e}")
            return None

    def delete_test_result(self, test_id):
        """Supprime un résultat de test"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM tests WHERE id = ?
            """, (test_id,))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la suppression du test: {e}")
            return False

    def get_tests_for_client(self, client_id):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM tests WHERE client_id = ? ORDER BY date DESC
            """, (client_id,))
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération des tests: {e}")
            return []

    def get_test_by_id(self, test_id):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM tests WHERE id = ?", (test_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération du test: {e}")
            return None

    # Méthodes pour les factures
    def add_invoice(self, client_id, invoice_number, amount, date, notes=None, status='pending'):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO invoices (client_id, invoice_number, amount, date, notes, status)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (client_id, invoice_number, amount, date, notes, status))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de l'ajout de la facture: {e}")
            return None

    def get_invoices_for_client(self, client_id):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM invoices WHERE client_id = ? ORDER BY date DESC
            """, (client_id,))
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération des factures: {e}")
            return []

    def get_invoice_by_id(self, invoice_id):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération de la facture: {e}")
            return None

    def update_invoice_status(self, invoice_id, status):
        """Met à jour le statut d'une facture"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE invoices SET status = ? WHERE id = ?
            """, (status, invoice_id))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la mise à jour du statut de la facture: {e}")
            return False

    def delete_invoice(self, invoice_id: int) -> bool:
        """Supprime définitivement une facture par son ID."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM invoices WHERE id = ?", (invoice_id,))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la suppression de la facture: {e}")
            return False

    # Méthodes pour les objectifs
    def add_client_objective(self, client_id, objective_text):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO objectives (client_id, objective_text)
                VALUES (?, ?)
            """, (client_id, objective_text))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de l'ajout de l'objectif: {e}")
            return None

    def get_client_objectives(self, client_id):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM objectives WHERE client_id = ? ORDER BY created_at DESC
            """, (client_id,))
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération des objectifs: {e}")
            return []

    # Méthodes pour les rendez-vous
    def add_appointment(self, client_id, title, start_time, end_time, notes=None, reminder_2_days=False):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO appointments (client_id, title, start_time, end_time, notes, reminder_2_days)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (client_id, title, start_time, end_time, notes, reminder_2_days))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de l'ajout du rendez-vous: {e}")
            return None

    def get_appointments_for_date(self, date):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            date_str = date.isoformat() if hasattr(date, 'isoformat') else str(date)
            cursor.execute("""
                SELECT a.*, c.name as client_name, c.email as client_email
                FROM appointments a
                JOIN clients c ON a.client_id = c.id
                WHERE DATE(a.start_time) = DATE(?)
                ORDER BY a.start_time
            """, (date_str,))
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération des rendez-vous: {e}")
            return []

    def get_appointment_by_id(self, appointment_id):
        """Récupère un rendez-vous par son ID"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT a.*, c.name as client_name, c.email as client_email
                FROM appointments a
                JOIN clients c ON a.client_id = c.id
                WHERE a.id = ?
            """, (appointment_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération du rendez-vous {appointment_id}: {e}")
            return None

    def get_invoice_by_id(self, invoice_id):
        """Récupère une facture par son ID avec les informations du client"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT i.*, c.name as client_name, c.email as client_email, 
                       c.address as client_address, c.phone as client_phone
                FROM invoices i
                JOIN clients c ON i.client_id = c.id
                WHERE i.id = ?
            """, (invoice_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération de la facture {invoice_id}: {e}")
            return None

    def get_appointments_for_reminders(self):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            tomorrow = (datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) + 
                       timedelta(days=1)).isoformat()
            cursor.execute("""
                SELECT a.*, c.name as client_name, c.email as client_email
                FROM appointments a
                JOIN clients c ON a.client_id = c.id
                WHERE DATE(a.start_time) = DATE(?) AND a.reminder_sent = 0
            """, (tomorrow,))
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération des rappels: {e}")
            return []
    
    def get_appointments_for_client(self, client_id, future_only=False):
        """Récupère les rendez-vous d'un client spécifique"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            if future_only:
                # Récupérer seulement les rendez-vous futurs
                now = datetime.now().isoformat()
                cursor.execute("""
                    SELECT a.*, c.name as client_name
                    FROM appointments a
                    LEFT JOIN clients c ON a.client_id = c.id
                    WHERE a.client_id = ? AND a.start_time > ?
                    ORDER BY a.start_time
                """, (client_id, now))
            else:
                # Récupérer tous les rendez-vous
                cursor.execute("""
                    SELECT a.*, c.name as client_name
                    FROM appointments a
                    LEFT JOIN clients c ON a.client_id = c.id
                    WHERE a.client_id = ?
                    ORDER BY a.start_time
                """, (client_id,))
            
            appointments = []
            for row in cursor.fetchall():
                appointment = dict(row)
                if not appointment.get('client_name'):
                    appointment['client_name'] = "Client inconnu"
                appointments.append(appointment)
            
            return appointments
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération des rendez-vous du client: {e}")
            return []
    
    def update_appointment(self, appointment_id, title, start_time, end_time, notes):
        """Met à jour un rendez-vous existant"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE appointments 
                SET title = ?, start_time = ?, end_time = ?, notes = ?
                WHERE id = ?
            """, (title, start_time, end_time, notes, appointment_id))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la mise à jour du rendez-vous: {e}")
            return False
    
    def delete_appointment(self, appointment_id):
        """Supprime un rendez-vous"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM appointments WHERE id = ?", (appointment_id,))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la suppression du rendez-vous: {e}")
            return False

    def get_appointments_for_reminders_2_days(self):
        """Récupère les rendez-vous pour lesquels envoyer un rappel 2 jours avant"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            in_2_days = (datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) + 
                        timedelta(days=2)).isoformat()
            cursor.execute("""
                SELECT a.*, c.name as client_name, c.email as client_email
                FROM appointments a
                JOIN clients c ON a.client_id = c.id
                WHERE DATE(a.start_time) = DATE(?) AND a.reminder_2_days = 1 AND a.reminder_sent = 0
            """, (in_2_days,))
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération des rappels 2 jours: {e}")
            return []

    def mark_reminder_as_sent(self, appointment_id):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE appointments SET reminder_sent = 1 WHERE id = ?
            """, (appointment_id,))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la mise à jour du rappel: {e}")
            return False

    def get_future_appointments_for_client(self, client_id):
        """Récupère les rendez-vous futurs pour un client spécifique"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            cursor.execute("""
                SELECT * FROM appointments 
                WHERE client_id = ? AND start_time > ?
                ORDER BY start_time ASC
            """, (client_id, now))
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération des rendez-vous futurs: {e}")
            return []

    def get_monthly_revenue(self, year=None, month=None):
        """Calcule le chiffre d'affaires du mois (factures payées uniquement)"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            if year is None or month is None:
                now = datetime.now()
                year = now.year
                month = now.month
            
            # Construire la date de début et fin du mois
            start_date = f"{year:04d}-{month:02d}-01"
            if month == 12:
                end_date = f"{year+1:04d}-01-01"
            else:
                end_date = f"{year:04d}-{month+1:02d}-01"
            
            cursor.execute("""
                SELECT SUM(amount) as total_revenue
                FROM invoices
                WHERE date >= ? AND date < ? AND status = 'paid'
            """, (start_date, end_date))
            
            result = cursor.fetchone()
            return result['total_revenue'] or 0.0
            
        except sqlite3.Error as e:
            logging.error(f"Erreur lors du calcul du CA mensuel: {e}")
            return 0.0

    # Méthodes pour les modèles de notes
    def add_note_template(self, name, structure):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO note_templates (name, structure)
                VALUES (?, ?)
            """, (name, structure))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de l'ajout du modèle: {e}")
            return None

    def get_note_templates(self):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM note_templates ORDER BY name")
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération des modèles: {e}")
            return []

    def get_note_template_by_id(self, template_id):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM note_templates WHERE id = ?", (template_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération du template: {e}")
            return None

    def update_note_template(self, template_id, name, structure):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE note_templates SET name = ?, structure = ? WHERE id = ?
            """, (name, structure, template_id))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la mise à jour du modèle: {e}")
            return False

    def delete_note_template(self, template_id):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM note_templates WHERE id = ?", (template_id,))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la suppression du modèle: {e}")
            return False

    # Méthodes pour les informations du thérapeute
    def save_therapist_info(self, name=None, address=None, phone=None, email=None, license_number=None,
                           siret=None, rcp=None, bank=None, tva_app=None, legal_form=None, 
                           vat_number=None, late_payment_mention=None):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            # Vérifier s'il existe déjà des informations
            cursor.execute("SELECT id FROM therapist_info LIMIT 1")
            existing = cursor.fetchone()
            
            if existing:
                cursor.execute("""
                    UPDATE therapist_info SET name = ?, address = ?, phone = ?, email = ?, 
                    license_number = ?, siret = ?, rcp_info = ?, bank_info = ?, tva_applicable = ?,
                    legal_form = ?, vat_number = ?, late_payment_mention = ?
                    WHERE id = ?
                """, (name, address, phone, email, license_number, siret, rcp, bank, 
                      tva_app, legal_form, vat_number, late_payment_mention, existing['id']))
            else:
                cursor.execute("""
                    INSERT INTO therapist_info (name, address, phone, email, license_number,
                    siret, rcp_info, bank_info, tva_applicable, legal_form, vat_number, late_payment_mention)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (name, address, phone, email, license_number, siret, rcp, bank, 
                      tva_app, legal_form, vat_number, late_payment_mention))
            
            conn.commit()
            return True
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la sauvegarde des informations thérapeute: {e}")
            return False

    def get_therapist_info(self):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM therapist_info LIMIT 1")
            row = cursor.fetchone()
            return dict(row) if row else {}
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération des informations thérapeute: {e}")
            return {}

    # Méthodes pour la configuration SMTP
    def save_smtp_settings(self, settings):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            # Vérifier s'il existe déjà une configuration
            cursor.execute("SELECT id FROM smtp_settings LIMIT 1")
            existing = cursor.fetchone()
            
            if existing:
                cursor.execute("""
                    UPDATE smtp_settings SET host = ?, port = ?, username = ?, password = ?, 
                    sender_name = ?, sender_email = ?, use_tls = ?
                    WHERE id = ?
                """, (settings.get('host'), settings.get('port'), settings.get('username'),
                      settings.get('password'), settings.get('sender_name'), 
                      settings.get('sender_email'), settings.get('use_tls', True), existing['id']))
            else:
                cursor.execute("""
                    INSERT INTO smtp_settings (host, port, username, password, sender_name, sender_email, use_tls)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (settings.get('host'), settings.get('port'), settings.get('username'),
                      settings.get('password'), settings.get('sender_name'), 
                      settings.get('sender_email'), settings.get('use_tls', True)))
            
            conn.commit()
            return True
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la sauvegarde des paramètres SMTP: {e}")
            return False

    def get_smtp_settings(self):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM smtp_settings LIMIT 1")
            row = cursor.fetchone()
            return dict(row) if row else {}
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération des paramètres SMTP: {e}")
            return {}

    # Méthodes pour les prestations
    def add_service(self, description, default_price, duration_minutes=60):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO services (description, default_price, duration_minutes)
                VALUES (?, ?, ?)
            """, (description, default_price, duration_minutes))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de l'ajout de la prestation: {e}")
            return None

    def get_all_services(self):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM services WHERE is_active = 1 ORDER BY description")
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération des prestations: {e}")
            return []

    # --- Événements personnels (thérapeute) ---
    def add_personal_event(self, name: str, start_time: str, end_time: str, notes: str | None = None) -> int | None:
        """Ajoute un événement personnel du thérapeute."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO personal_events (name, start_time, end_time, notes)
                VALUES (?, ?, ?, ?)
                """,
                (name, start_time, end_time, notes),
            )
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            logging.error(f"Erreur ajout événement personnel: {e}")
            return None

    def delete_personal_event(self, event_id: int) -> bool:
        """Supprime un événement personnel par ID."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM personal_events WHERE id = ?", (event_id,))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logging.error(f"Erreur suppression événement personnel: {e}")
            return False

    def get_personal_events_in_range(self, start_date_iso: str, end_date_iso: str) -> list[dict]:
        """Récupère les événements personnels entre deux dates (inclus), par DATE(start_time)."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM personal_events
                WHERE DATE(start_time) >= DATE(?) AND DATE(start_time) <= DATE(?)
                ORDER BY start_time
                """,
                (start_date_iso, end_date_iso),
            )
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logging.error(f"Erreur récupération événements personnels: {e}")
            return []

    def get_personal_events_for_date(self, date_iso: str) -> list[dict]:
        """Récupère les événements personnels d'une date (AAAA-MM-JJ)."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM personal_events
                WHERE DATE(start_time) = DATE(?)
                ORDER BY start_time
                """,
                (date_iso,),
            )
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logging.error(f"Erreur récupération événements personnels jour: {e}")
            return []
            
    def add_therapist_event(self, event_type: str, title: str, start_time: str, end_time: str, notes: str = None, color: str = "#3498db") -> int | None:
        """Ajoute un événement thérapeute avec type et couleur"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Inclure le champ name obligatoire (utiliser title comme name pour compatibilité)
            cursor.execute("""
                INSERT INTO personal_events (name, title, start_time, end_time, notes, event_type, color)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (title, title, start_time, end_time, notes, event_type, color))
            
            conn.commit()
            return cursor.lastrowid
            
        except sqlite3.Error as e:
            logging.error(f"Erreur ajout événement thérapeute: {e}")
            return None
            
    def get_therapist_events_for_calendar(self, start_date: str = None, end_date: str = None) -> list:
        """Récupère les événements thérapeute pour l'affichage dans l'agenda"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            if start_date and end_date:
                cursor.execute("""
                    SELECT id, title, start_time, end_time, notes, event_type, color
                    FROM personal_events 
                    WHERE start_time >= ? AND start_time <= ?
                    ORDER BY start_time
                """, (start_date, end_date))
            else:
                cursor.execute("""
                    SELECT id, title, start_time, end_time, notes, event_type, color
                    FROM personal_events 
                    ORDER BY start_time
                """)
            
            events = []
            for row in cursor.fetchall():
                event = dict(row)
                # Assurer la compatibilité avec l'affichage agenda
                event['client_name'] = f"[{event.get('event_type', 'Événement').title()}]"
                events.append(event)
                
            return events
            
        except sqlite3.Error as e:
            logging.error(f"Erreur récupération événements thérapeute: {e}")
            return []

    def get_service_by_description(self, description: str):
        """Retourne une prestation active par sa description (insensible à la casse)."""
        try:
            if not description:
                return None
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM services 
                WHERE is_active = 1 AND LOWER(description) = LOWER(?)
                LIMIT 1
                """,
                (description.strip(),),
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        except sqlite3.Error as e:
            logging.error(f"Erreur get_service_by_description: {e}")
            return None

    def update_service(self, service_id, description, default_price, duration_minutes):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE services SET description = ?, default_price = ?, duration_minutes = ?
                WHERE id = ?
            """, (description, default_price, duration_minutes, service_id))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la mise à jour de la prestation: {e}")
            return False

    def delete_service(self, service_id):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE services SET is_active = 0 WHERE id = ?", (service_id,))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la suppression de la prestation: {e}")
            return False

    # Méthodes comptables
    def add_social_contribution(self, amount: float, period: str, payment_date: str = None) -> int | None:
        """Ajoute une cotisation sociale"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO social_contributions (amount, period, payment_date) 
                VALUES (?, ?, ?)
            """, (amount, period, payment_date))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            logging.error(f"Erreur ajout cotisation: {e}")
            return None

    def get_unpaid_social_contributions(self, year: int) -> float:
        """Récupère le total des cotisations impayées pour une année"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT SUM(amount) as total 
                FROM social_contributions 
                WHERE payment_date IS NULL 
                AND strftime('%Y', period) = ?
            """, (str(year),))
            result = cursor.fetchone()
            return result['total'] or 0.0
        except sqlite3.Error as e:
            logging.error(f"Erreur récupération cotisations impayées: {e}")
            return 0.0

    def add_expense(self, description: str, amount: float, date: str, category: str) -> int | None:
        """Ajoute une dépense"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO expenses (description, amount, date, category) 
                VALUES (?, ?, ?, ?)
            """, (description, amount, date, category))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            logging.error(f"Erreur ajout dépense: {e}")
            return None

    # Méthodes pour gérer les modèles de charges
    def add_expense_template(self, name: str, description: str, amount: float, category: str, 
                           is_recurring: bool = False, frequency: str = 'monthly', 
                           is_default: bool = False) -> int | None:
        """Ajoute un modèle de charge"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO expense_templates (name, description, amount, category, is_recurring, frequency, is_default) 
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (name, description, amount, category, is_recurring, frequency, is_default))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            logging.error(f"Erreur ajout modèle de charge: {e}")
            return None

    def get_expense_templates(self, include_defaults: bool = True) -> list:
        """Récupère tous les modèles de charges"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            if include_defaults:
                cursor.execute("SELECT * FROM expense_templates ORDER BY is_default DESC, name")
            else:
                cursor.execute("SELECT * FROM expense_templates WHERE is_default = 0 ORDER BY name")
            return cursor.fetchall()
        except sqlite3.Error as e:
            logging.error(f"Erreur récupération modèles de charges: {e}")
            return []

    def get_expense_template(self, template_id: int) -> dict | None:
        """Récupère un modèle de charge par son ID"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM expense_templates WHERE id = ?", (template_id,))
            result = cursor.fetchone()
            return dict(result) if result else None
        except sqlite3.Error as e:
            logging.error(f"Erreur récupération modèle de charge: {e}")
            return None

    def update_expense_template(self, template_id: int, name: str, description: str, 
                              amount: float, category: str, is_recurring: bool = False, 
                              frequency: str = 'monthly', is_default: bool = False) -> bool:
        """Met à jour un modèle de charge"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE expense_templates 
                SET name = ?, description = ?, amount = ?, category = ?, 
                    is_recurring = ?, frequency = ?, is_default = ?, 
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (name, description, amount, category, is_recurring, frequency, is_default, template_id))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logging.error(f"Erreur mise à jour modèle de charge: {e}")
            return False

    def delete_expense_template(self, template_id: int) -> bool:
        """Supprime un modèle de charge"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM expense_templates WHERE id = ? AND is_default = 0", (template_id,))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logging.error(f"Erreur suppression modèle de charge: {e}")
            return False

    def initialize_default_expense_templates(self):
        """Initialise les modèles de charges par défaut"""
        try:
            # Vérifier s'il y a déjà des modèles par défaut
            templates = self.get_expense_templates()
            if any(template['is_default'] for template in templates):
                return  # Les modèles par défaut existent déjà

            # Modèles de charges courantes pour thérapeutes
            default_templates = [
                ("Loyer cabinet", "Loyer mensuel du cabinet", 800.0, "Loyer", True, "monthly", True),
                ("Électricité", "Facture d'électricité", 150.0, "Énergie", True, "monthly", True),
                ("Assurance professionnelle", "Assurance RC professionnelle", 50.0, "Assurance", True, "monthly", True),
                ("Formation continue", "Formation ou conférence", 200.0, "Formation", False, "yearly", True),
                ("Matériel de bureau", "Fournitures de bureau", 100.0, "Matériel", True, "monthly", True),
                ("Marketing", "Publicité et communication", 150.0, "Marketing", True, "monthly", True),
                ("Comptable", "Honoraires comptable", 150.0, "Prestations", True, "monthly", True),
                ("Déplacements", "Frais de déplacement", 100.0, "Transport", True, "monthly", True),
                ("Téléphone/Internet", "Abonnement téléphone et internet", 80.0, "Communication", True, "monthly", True),
                ("Chauffage", "Facture de chauffage", 120.0, "Énergie", True, "monthly", True),
            ]

            for template_data in default_templates:
                self.add_expense_template(*template_data)

            logging.info("Modèles de charges par défaut initialisés")
        except sqlite3.Error as e:
            logging.error(f"Erreur initialisation modèles par défaut: {e}")

    def add_bank_balance(self, balance: float, date: str) -> int | None:
        """Ajoute un solde bancaire"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO bank_account (balance, date) 
                VALUES (?, ?)
            """, (balance, date))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            logging.error(f"Erreur ajout solde bancaire: {e}")
            return None

    def add_asset(self, description: str, value: float, purchase_date: str) -> int | None:
        """Ajoute une immobilisation"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO assets (description, value, purchase_date) 
                VALUES (?, ?, ?)
            """, (description, value, purchase_date))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            logging.error(f"Erreur ajout immobilisation: {e}")
            return None

    def add_supplier_debt(self, supplier_name: str, amount: float, due_date: str) -> int | None:
        """Ajoute une dette fournisseur"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO supplier_debts (supplier_name, amount, due_date) 
                VALUES (?, ?, ?)
            """, (supplier_name, amount, due_date))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            logging.error(f"Erreur ajout dette fournisseur: {e}")
            return None

    def get_outstanding_invoices(self, year: int) -> list[dict]:
        """Récupère les factures impayées pour une année"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM invoices 
                WHERE status != 'paid' 
                AND strftime('%Y', date) = ?
            """, (str(year),))
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logging.error(f"Erreur récupération factures impayées: {e}")
            return []

    def get_annual_paid_invoices(self, year: int) -> list[dict]:
        """Récupère les factures payées pour une année"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM invoices 
                WHERE status = 'paid' 
                AND strftime('%Y', date) = ?
            """, (str(year),))
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logging.error(f"Erreur récupération factures payées pour {year}: {e}")
            return []

    def set_urssaf_rate(self, rate: float) -> bool:
        """Définit le taux URSSAF"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO app_settings (key, value, updated_at) 
                VALUES (?, ?, ?)
            """, ('urssaf_rate', str(rate), datetime.now().isoformat()))
            conn.commit()
            return True
        except sqlite3.Error as e:
            logging.error(f"Erreur sauvegarde taux URSSAF: {e}")
            return False

    def get_urssaf_rate(self) -> float:
        """Récupère le taux URSSAF"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM app_settings WHERE key = 'urssaf_rate'")
            result = cursor.fetchone()
            return float(result['value']) if result else 0.246  # Taux par défaut 24.6%
        except sqlite3.Error as e:
            logging.error(f"Erreur récupération taux URSSAF: {e}")
            return 0.246

    def _init_help_settings(self):
        """Initialise les paramètres d'aide par défaut"""
        try:
            cursor = self.conn.cursor()
            
            # Paramètres d'aide par défaut
            help_settings = [
                ('help_enabled', 'true'),
                ('help_show_onboarding', 'true'),
                ('help_show_tooltips', 'true'),
                ('help_show_context_help', 'true'),
                ('help_show_faq', 'true'),
                ('first_launch', 'true')
            ]
            
            for key, value in help_settings:
                cursor.execute("""
                    INSERT OR IGNORE INTO app_settings (key, value, updated_at) 
                    VALUES (?, ?, ?)
                """, (key, value, datetime.now().isoformat()))
            
            self.conn.commit()
            logging.info("Paramètres d'aide initialisés")
            
        except sqlite3.Error as e:
            logging.error(f"Erreur initialisation paramètres d'aide: {e}")

    def get_help_setting(self, key: str, default_value: str = 'true') -> str:
        """Récupère un paramètre d'aide"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT value FROM app_settings WHERE key = ?", (key,))
            result = cursor.fetchone()
            return result['value'] if result else default_value
        except sqlite3.Error as e:
            logging.error(f"Erreur récupération paramètre d'aide {key}: {e}")
            return default_value

    def set_help_setting(self, key: str, value: str) -> bool:
        """Définit un paramètre d'aide"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO app_settings (key, value, updated_at) 
                VALUES (?, ?, ?)
            """, (key, value, datetime.now().isoformat()))
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            logging.error(f"Erreur sauvegarde paramètre d'aide {key}: {e}")
            return False

    def get_all_help_settings(self) -> dict:
        """Récupère tous les paramètres d'aide"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT key, value FROM app_settings 
                WHERE key LIKE 'help_%' OR key = 'first_launch'
            """)
            results = cursor.fetchall()
            return {row['key']: row['value'] for row in results}
        except sqlite3.Error as e:
            logging.error(f"Erreur récupération paramètres d'aide: {e}")
            return {}
    
    def get_template_id_by_name(self, template_name):
        """Récupère l'ID d'un template par son nom"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT id FROM note_templates WHERE name = ?", (template_name,))
            result = cursor.fetchone()
            return result['id'] if result else None
        except sqlite3.Error as e:
            logging.error(f"Erreur récupération template par nom: {e}")
            return None
    
    def add_session_note_with_date(self, client_id, template_id, note_data, session_date):
        """Ajoute une note de séance avec une date spécifique"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT INTO sessions (client_id, template_id, note_data, date)
                VALUES (?, ?, ?, ?)
            """, (client_id, template_id, note_data, session_date))
            
            self.conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            logging.error(f"Erreur ajout session avec date: {e}")
            return None
    
    def create_urssaf_expense_entry(self, quarter, year, amount, payment_date=None):
        """Crée automatiquement une entrée de dépense pour les cotisations URSSAF"""
        try:
            conn = self.get_connection()  # Connexion thread-safe
            cursor = conn.cursor()
            
            # Vérifier si une entrée existe déjà pour ce trimestre
            cursor.execute("""
                SELECT id FROM expenses 
                WHERE description LIKE ? AND category = 'Cotisations URSSAF'
            """, (f"%T{quarter} {year}%",))
            
            existing = cursor.fetchone()
            
            if not existing:
                # Créer l'entrée de dépense
                description = f"Cotisations URSSAF T{quarter} {year}"
                expense_date = payment_date if payment_date else f"{year}-{quarter*3:02d}-15"  # Milieu du trimestre
                
                cursor.execute("""
                    INSERT INTO expenses (description, amount, date, category, created_at)
                    VALUES (?, ?, ?, 'Cotisations URSSAF', CURRENT_TIMESTAMP)
                """, (description, amount, expense_date))
                
                conn.commit()
                return cursor.lastrowid
            else:
                # Mettre à jour l'entrée existante si le montant a changé
                cursor.execute("""
                    UPDATE expenses 
                    SET amount = ?, date = COALESCE(?, date)
                    WHERE id = ?
                """, (amount, payment_date, existing['id']))
                
                conn.commit()
                return existing['id']
                
        except sqlite3.Error as e:
            logging.error(f"Erreur création entrée URSSAF: {e}")
            return None

    def delete_urssaf_expense_entry(self, quarter: int, year: int) -> bool:
        """Supprime l'entrée de dépense URSSAF pour un trimestre/année si elle existe."""
        try:
            cursor = self.conn.cursor()
            description = f"%T{quarter} {year}%"
            cursor.execute(
                """
                DELETE FROM expenses
                WHERE description LIKE ? AND category = 'Cotisations URSSAF'
                """,
                (description,)
            )
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            logging.error(f"Erreur suppression entrée URSSAF T{quarter} {year}: {e}")
            return False

    def recalculate_urssaf_for_invoice_date(self, date_str: str) -> None:
        """Recalcule l'entrée URSSAF du trimestre correspondant à la date fournie.

        - Si le CA payé du trimestre est > 0: met à jour/crée l'entrée URSSAF avec le nouveau montant
        - Si le CA payé du trimestre est 0: supprime l'entrée URSSAF correspondante
        """
        try:
            if not date_str:
                return
            # Extraire année et mois
            year = int(date_str[0:4])
            month = int(date_str[5:7])
            quarter = (month - 1) // 3 + 1

            # Calculer la période du trimestre
            # Mois de début = (quarter-1)*3 + 1 ; mois de fin = quarter*3
            start_month = (quarter - 1) * 3 + 1
            end_month = quarter * 3
            start_date = f"{year}-{start_month:02d}-01"
            # Fin de mois approximative: utiliser strftime sur SQLite pour <= fin mois
            # On utilisera BETWEEN sur AAAA-MM-01 et AAAA-MM-31 (suffisant pour nos dates ISO)
            end_date = f"{year}-{end_month:02d}-31"

            cursor = self.conn.cursor()
            # Calculer le CA payé du trimestre
            cursor.execute(
                """
                SELECT COALESCE(SUM(amount), 0) as total_ca
                FROM invoices
                WHERE date BETWEEN ? AND ? AND status = 'paid'
                """,
                (start_date, end_date),
            )
            row = cursor.fetchone()
            total_ca = row[0] if row is not None else 0.0

            # Déterminer le taux (app_setting 'urssaf_rate' si défini, sinon défaut 0.248)
            try:
                rate = self.get_urssaf_rate()
                if rate is None or rate <= 0:
                    rate = 0.248
            except Exception:
                rate = 0.248

            if total_ca > 0:
                amount = float(total_ca) * float(rate)
                self.create_urssaf_expense_entry(quarter, year, amount)
            else:
                # Aucun CA payé → supprimer l'entrée si elle existe
                self.delete_urssaf_expense_entry(quarter, year)
        except Exception as e:
            logging.error(f"Erreur recalcul URSSAF pour date {date_str}: {e}")

    # Méthodes pour la fenêtre de configuration
    def get_all_invoices(self):
        """Récupère toutes les factures"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT i.*, c.name as client_name 
                FROM invoices i 
                LEFT JOIN clients c ON i.client_id = c.id
                ORDER BY i.date DESC
            """)
            return cursor.fetchall()
        except sqlite3.Error as e:
            logging.error(f"Erreur récupération factures: {e}")
            return []

    def get_all_revenue_entries(self):
        """Récupère toutes les entrées de revenus"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM revenue_entries
                ORDER BY date DESC
            """)
            return cursor.fetchall()
        except sqlite3.Error as e:
            logging.error(f"Erreur récupération entrées revenus: {e}")
            return []

    def get_app_settings(self):
        """Récupère tous les paramètres de l'application"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT key, value FROM app_settings")
            rows = cursor.fetchall()
            return {row['key']: row['value'] for row in rows}
        except sqlite3.Error as e:
            logging.error(f"Erreur récupération paramètres app: {e}")
            return {}

    def set_app_setting(self, key, value):
        """Définit un paramètre de l'application"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO app_settings (key, value)
                VALUES (?, ?)
            """, (key, value))
            conn.commit()
            return True
        except sqlite3.Error as e:
            logging.error(f"Erreur sauvegarde paramètre app: {e}")
            return False

    # Méthodes pour le Livre des Recettes (conforme BNC/RGPD)
    def add_revenue_book_entry(self, client_id, invoice_reference, amount, encash_date, 
                              payment_method, payment_reference=None, service_nature="Honoraires de consultation", 
                              notes=None):
        """Ajoute une entrée au livre des recettes officiel"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO revenue_book 
                (client_id, invoice_reference, amount, encash_date, payment_method, 
                 payment_reference, service_nature, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (client_id, invoice_reference, amount, encash_date, payment_method,
                  payment_reference, service_nature, notes))
            conn.commit()
            logging.info(f"Entrée livre des recettes ajoutée: {invoice_reference} - {amount}€")
            return cursor.lastrowid
        except sqlite3.Error as e:
            logging.error(f"Erreur ajout livre des recettes: {e}")
            return None

    def cancel_revenue_book_entry(self, entry_id):
        """Effectue une contre-passation (annulation) d'une entrée du livre des recettes"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Marquer l'entrée comme annulée (inaltérabilité respectée)
            cursor.execute("""
                UPDATE revenue_book 
                SET status = 'cancelled', cancelled_at = CURRENT_TIMESTAMP
                WHERE id = ? AND status = 'valid'
            """, (entry_id,))
            
            if cursor.rowcount > 0:
                conn.commit()
                logging.info(f"Contre-passation effectuée pour l'entrée {entry_id}")
                return True
            else:
                logging.warning(f"Aucune entrée trouvée ou déjà annulée: {entry_id}")
                return False
                
        except sqlite3.Error as e:
            logging.error(f"Erreur contre-passation: {e}")
            return False

    def get_revenue_book_entries(self, start_date=None, end_date=None, payment_method=None):
        """Récupère les entrées du livre des recettes avec filtres optionnels"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            base_query = """
                SELECT rb.*, c.name as client_name
                FROM revenue_book rb
                LEFT JOIN clients c ON rb.client_id = c.id
                WHERE 1=1
            """
            params = []
            
            if start_date:
                base_query += " AND rb.encash_date >= ?"
                params.append(start_date)
            
            if end_date:
                base_query += " AND rb.encash_date <= ?"
                params.append(end_date)
            
            if payment_method and payment_method != "Tous":
                base_query += " AND rb.payment_method = ?"
                params.append(payment_method)
            
            base_query += " ORDER BY rb.encash_date DESC, rb.id DESC"
            
            cursor.execute(base_query, params)
            return cursor.fetchall()
            
        except sqlite3.Error as e:
            logging.error(f"Erreur récupération livre des recettes: {e}")
            return []

    def wipe_all_user_data(self):
        """Supprime toutes les données utilisateurs : clients, factures, rendez-vous, revenus, dépenses, etc.
        Cette opération est destructive et doit être appelée uniquement après confirmation explicite par l'utilisateur.
        Retourne True si l'opération a réussi, False sinon.
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            # Désactiver temporairement les contraintes pour assurer suppression sans erreur
            cursor.execute("PRAGMA foreign_keys = OFF;")

            # Supprimer les tables contenant des données utilisateur
            tables_to_clear = [
                'revenue_entries', 'invoices', 'appointments', 'sessions', 'tests',
                'clients', 'expenses', 'bank_account', 'assets', 'supplier_debts'
            ]

            for tbl in tables_to_clear:
                cursor.execute(f"DELETE FROM {tbl};")
                logging.info(f"Wipe: table {tbl} vidée")

            # Remettre à zéro les séquences/autoincrement (sqlite sequence table)
            cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ({seqs})".format(
                seqs=','.join([f"'{t}'" for t in tables_to_clear])
            ))

            # Ré-activer les clés étrangères
            cursor.execute("PRAGMA foreign_keys = ON;")

            conn.commit()
            logging.info("Wipe all user data: opération terminée avec succès")
            return True
        except sqlite3.Error as e:
            logging.error(f"Erreur lors du wipe des données utilisateur: {e}")
            try:
                conn.rollback()
            except Exception:
                pass
            return False

    def wipe_clients_data(self):
        """Supprime entièrement la base clients et toutes les données liées (factures incluses).
        Opération destructive - efface clients, sessions, tests, rendez-vous, factures, revenue_entries.
        Retourne True si OK, False sinon.
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            cursor.execute("PRAGMA foreign_keys = OFF;")

            # Tables liées aux clients et aux factures
            tables = ['invoices', 'revenue_entries', 'appointments', 'sessions', 'tests', 'clients']
            for t in tables:
                cursor.execute(f"DELETE FROM {t};")
                logging.info(f"wipe_clients_data: table {t} vidée")

            # Remettre à zéro les séquences auto-increment si la table existe
            try:
                cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ({seqs})".format(
                    seqs=','.join([f"'{t}'" for t in tables])
                ))
            except sqlite3.Error:
                # La table sqlite_sequence n'existe pas encore, c'est normal
                pass

            cursor.execute("PRAGMA foreign_keys = ON;")
            conn.commit()
            logging.info("wipe_clients_data: terminé avec succès")
            return True
        except sqlite3.Error as e:
            logging.error(f"Erreur wipe_clients_data: {e}")
            try:
                conn.rollback()
            except Exception:
                pass
            return False

    def wipe_financial_data(self):
        """Supprime les données financières: factures, revenus, dépenses, cotisations, comptes et actifs."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            cursor.execute("PRAGMA foreign_keys = OFF;")

            tables = ['invoices', 'revenue_entries', 'expenses', 'social_contributions', 'bank_account', 'assets', 'supplier_debts']
            for t in tables:
                cursor.execute(f"DELETE FROM {t};")
                logging.info(f"wipe_financial_data: table {t} vidée")

            # Remettre à zéro les séquences auto-increment si la table existe
            try:
                cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ({seqs})".format(
                    seqs=','.join([f"'{t}'" for t in tables])
                ))
            except sqlite3.Error:
                # La table sqlite_sequence n'existe pas encore, c'est normal
                pass

            cursor.execute("PRAGMA foreign_keys = ON;")
            conn.commit()
            logging.info("wipe_financial_data: terminé avec succès")
            return True
        except sqlite3.Error as e:
            logging.error(f"Erreur wipe_financial_data: {e}")
            try:
                conn.rollback()
            except Exception:
                pass
            return False

    def wipe_cabinet_config(self):
        """Efface la configuration du cabinet: therapist_info, smtp_settings, email_config et certains app_settings liés."""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            # On ne désactive pas forcément les foreign keys ici car ce sont des tables indépendantes
            cursor.execute("DELETE FROM therapist_info;")
            cursor.execute("DELETE FROM smtp_settings;")
            cursor.execute("DELETE FROM email_config;")

            # Supprimer des clés d'app_settings liées à la configuration si elles existent
            cursor.execute("DELETE FROM app_settings WHERE key IN ('backup_directory','client_export_directory')")

            conn.commit()
            logging.info("wipe_cabinet_config: configuration du cabinet effacée")
            return True
        except sqlite3.Error as e:
            logging.error(f"Erreur wipe_cabinet_config: {e}")
            try:
                conn.rollback()
            except Exception:
                pass
            return False

    def add_personal_event(self, title, start_time, end_time, description="", event_type="Autre", color="🔵 Bleu (Formation)"):
        """Ajoute un événement personnel (formation, supervision, temps off, etc.)"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO personal_events (name, start_time, end_time, notes)
                VALUES (?, ?, ?, ?)
            """, (title, start_time, end_time, f"{event_type}|{color}|{description}"))
            
            conn.commit()
            logging.info(f"Événement personnel '{title}' ajouté avec succès")
            return True
            
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de l'ajout de l'événement personnel: {e}")
            try:
                conn.rollback()
            except Exception:
                pass
            return False

    def get_personal_events(self, start_date=None, end_date=None):
        """Récupère les événements personnels pour une période donnée"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            query = "SELECT * FROM personal_events WHERE 1=1"
            params = []
            
            if start_date:
                query += " AND start_time >= ?"
                params.append(start_date)
            
            if end_date:
                query += " AND end_time <= ?"
                params.append(end_date)
            
            query += " ORDER BY start_time"
            
            cursor.execute(query, params)
            events = []
            
            for row in cursor.fetchall():
                # Parser les notes pour extraire type, couleur et description
                notes = row['notes'] or ""
                parts = notes.split('|', 2)
                event_type = parts[0] if len(parts) > 0 else "Autre"
                color = parts[1] if len(parts) > 1 else "🔵 Bleu (Formation)"
                description = parts[2] if len(parts) > 2 else ""
                
                event_data = {
                    'id': row['id'],
                    'title': row['name'],
                    'start_time': row['start_time'],
                    'end_time': row['end_time'],
                    'type': event_type,
                    'color': color,
                    'description': description,
                    'is_personal': True,
                    'client_name': 'Événement personnel'
                }
                events.append(event_data)
            
            return events
            
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la récupération des événements personnels: {e}")
            return []

    def delete_personal_event(self, event_id):
        """Supprime un événement personnel"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("DELETE FROM personal_events WHERE id = ?", (event_id,))
            conn.commit()
            
            if cursor.rowcount > 0:
                logging.info(f"Événement personnel {event_id} supprimé avec succès")
                return True
            else:
                logging.warning(f"Aucun événement personnel trouvé avec l'ID {event_id}")
                return False
                
        except sqlite3.Error as e:
            logging.error(f"Erreur lors de la suppression de l'événement personnel: {e}")
            try:
                conn.rollback()
            except Exception:
                pass
            return False
    
    def check_appointment_conflicts(self, start_time, end_time, exclude_id=None):
        """Vérifie s'il y a des conflits horaires avec d'autres rendez-vous"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            query = """
                SELECT id, title, start_time, end_time, client_id
                FROM appointments 
                WHERE (
                    (start_time < ? AND end_time > ?) OR
                    (start_time < ? AND end_time > ?) OR
                    (start_time >= ? AND end_time <= ?)
                )
            """
            params = [end_time, start_time, start_time, start_time, start_time, end_time]
            
            if exclude_id:
                query += " AND id != ?"
                params.append(exclude_id)
            
            cursor.execute(query, params)
            conflicts = [dict(row) for row in cursor.fetchall()]
            
            logging.info(f"Vérification conflits {start_time} - {end_time}: {len(conflicts)} conflit(s)")
            return conflicts
            
        except sqlite3.Error as e:
            logging.error(f"Erreur vérification conflits: {e}")
            return []
    
    def update_appointment_time(self, appointment_id, new_start_time, new_end_time):
        """Met à jour uniquement les heures d'un rendez-vous (pour le drag & drop)"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE appointments 
                SET start_time = ?, end_time = ?
                WHERE id = ?
            """, (new_start_time, new_end_time, appointment_id))
            
            conn.commit()
            
            if cursor.rowcount > 0:
                logging.info(f"Rendez-vous {appointment_id} déplacé vers {new_start_time}")
                return True
            else:
                logging.warning(f"Aucun rendez-vous trouvé avec l'ID {appointment_id}")
                return False
                
        except sqlite3.Error as e:
            logging.error(f"Erreur mise à jour horaire rendez-vous: {e}")
            try:
                conn.rollback()
            except Exception:
                pass
            return False
    
    def get_personal_event_by_id(self, event_id):
        """Récupère un événement personnel par son ID"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM personal_events WHERE id = ?", (event_id,))
            row = cursor.fetchone()
            
            if row:
                # Parser les notes pour extraire type, couleur et description
                notes = row['notes'] or ""
                parts = notes.split('|', 2)
                event_type = parts[0] if len(parts) > 0 else "Autre"
                color = parts[1] if len(parts) > 1 else "🔵 Bleu (Formation)"
                description = parts[2] if len(parts) > 2 else ""
                
                return {
                    'id': row['id'],
                    'title': row['name'],
                    'start_time': row['start_time'],
                    'end_time': row['end_time'],
                    'event_type': event_type,
                    'color': color,
                    'description': description
                }
            
            return None
            
        except sqlite3.Error as e:
            logging.error(f"Erreur récupération événement personnel {event_id}: {e}")
            return None
    
    def update_personal_event(self, event_id, title, start_time, end_time, description="", event_type="Autre", color="🔵 Bleu (Formation)"):
        """Met à jour un événement personnel existant"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Reconstruire les notes avec le format type|color|description
            notes = f"{event_type}|{color}|{description}"
            
            cursor.execute("""
                UPDATE personal_events 
                SET name = ?, start_time = ?, end_time = ?, notes = ?
                WHERE id = ?
            """, (title, start_time, end_time, notes, event_id))
            
            conn.commit()
            
            if cursor.rowcount > 0:
                logging.info(f"Événement personnel {event_id} mis à jour avec succès")
                return True
            else:
                logging.warning(f"Aucun événement personnel trouvé avec l'ID {event_id}")
                return False
                
        except sqlite3.Error as e:
            logging.error(f"Erreur mise à jour événement personnel: {e}")
            try:
                conn.rollback()
            except Exception:
                pass
            return False
    
    def update_personal_event_time(self, event_id, new_start_time, new_end_time):
        """Met à jour uniquement les heures d'un événement personnel (pour le drag & drop)"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Récupérer d'abord les informations actuelles
            cursor.execute("SELECT notes FROM personal_events WHERE id = ?", (event_id,))
            row = cursor.fetchone()
            
            if not row:
                return False
            
            # Mettre à jour seulement les heures
            cursor.execute("""
                UPDATE personal_events 
                SET start_time = ?, end_time = ?
                WHERE id = ?
            """, (new_start_time, new_end_time, event_id))
            
            conn.commit()
            
            if cursor.rowcount > 0:
                logging.info(f"Événement personnel {event_id} déplacé vers {new_start_time}")
                return True
            else:
                return False
                
        except sqlite3.Error as e:
            logging.error(f"Erreur déplacement événement personnel: {e}")
            try:
                conn.rollback()
            except Exception:
                pass
            return False
