use rusqlite::{Connection, Result};

const DB_FILE: &str = "theradb.db";

pub fn initialize_database() -> Result<()> {
    let conn = Connection::open(DB_FILE)?;

    let schema = r#"
        -- Table clients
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
        );

        -- Table sessions
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY,
            client_id INTEGER,
            date TEXT NOT NULL,
            note_data TEXT,
            template_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE
        );

        -- Table tests
        CREATE TABLE IF NOT EXISTS tests (
            id INTEGER PRIMARY KEY,
            client_id INTEGER,
            test_name TEXT NOT NULL,
            test_data TEXT,
            date TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE
        );

        -- Table invoices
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
        );

        -- Table objectives
        CREATE TABLE IF NOT EXISTS objectives (
            id INTEGER PRIMARY KEY,
            client_id INTEGER,
            objective_text TEXT NOT NULL,
            is_achieved BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE
        );

        -- Table appointments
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
        );

        -- Table personal_events
        CREATE TABLE IF NOT EXISTS personal_events (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            notes TEXT,
            event_type TEXT,
            color TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        -- Table therapist_info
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
        );

        -- Table services
        CREATE TABLE IF NOT EXISTS services (
            id INTEGER PRIMARY KEY,
            description TEXT NOT NULL,
            default_price REAL NOT NULL,
            duration_minutes INTEGER DEFAULT 60,
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        -- Table note_templates
        CREATE TABLE IF NOT EXISTS note_templates (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            structure TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        -- Table revenue_book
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
        );

        -- Table expenses
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY,
            description TEXT,
            amount REAL,
            date DATE,
            category TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        -- Table expense_templates
        CREATE TABLE IF NOT EXISTS expense_templates (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            amount REAL,
            category TEXT,
            is_recurring BOOLEAN DEFAULT 0,
            frequency TEXT DEFAULT 'monthly',
            is_default BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        -- Table social_contributions
        CREATE TABLE IF NOT EXISTS social_contributions (
            id INTEGER PRIMARY KEY,
            amount REAL,
            period TEXT,
            payment_date DATE,
            calculated_from_invoices BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        -- Table app_settings
        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        -- Table email_config
        CREATE TABLE IF NOT EXISTS email_config (
            id INTEGER PRIMARY KEY,
            email TEXT,
            password TEXT,
            sender_name TEXT,
            smtp_server TEXT,
            smtp_port INTEGER,
            use_tls BOOLEAN,
            confirmation_template TEXT
        );

        -- Table email_logs
        CREATE TABLE IF NOT EXISTS email_logs (
            id INTEGER PRIMARY KEY,
            appointment_id INTEGER,
            email TEXT NOT NULL,
            status TEXT NOT NULL,
            error_message TEXT,
            sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (appointment_id) REFERENCES appointments (id) ON DELETE CASCADE
        );

        -- Table bank_account
        CREATE TABLE IF NOT EXISTS bank_account (
            id INTEGER PRIMARY KEY,
            balance REAL,
            date DATE
        );

        -- Table assets
        CREATE TABLE IF NOT EXISTS assets (
            id INTEGER PRIMARY KEY,
            description TEXT,
            value REAL,
            purchase_date DATE
        );

        -- Table supplier_debts
        CREATE TABLE IF NOT EXISTS supplier_debts (
            id INTEGER PRIMARY KEY,
            supplier_name TEXT,
            amount REAL,
            due_date DATE
        );
    "#;

    conn.execute_batch(schema)?;

    Ok(())
}