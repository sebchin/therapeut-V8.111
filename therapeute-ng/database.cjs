const sqlite3 = require('sqlite3').verbose();
const path = require('path');

// Utilise path.join pour créer un chemin absolu vers le fichier de la base de données.
// Cela garantit qu'il est toujours créé dans le même répertoire que ce script.
const DB_FILE = path.join(__dirname, "theradb.db");

/**
 * Ouvre une connexion à la base de données.
 * @returns {sqlite3.Database} L'objet de connexion à la base de données.
 */
function getDbConnection() {
  const db = new sqlite3.Database(DB_FILE, (err) => {
    if (err) {
      console.error("Erreur d'ouverture de la base de données", err.message);
    }
  });
  return db;
}

/**
 * Initialise la base de données en créant les tables si elles n'existent pas.
 */
function initializeDatabase() {
  const db = getDbConnection();
  const schema = `
    CREATE TABLE IF NOT EXISTS clients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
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
    -- ... (les autres tables restent identiques) ...
    CREATE TABLE IF NOT EXISTS sessions (id INTEGER PRIMARY KEY, client_id INTEGER, date TEXT NOT NULL, note_data TEXT, template_id INTEGER, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS tests (id INTEGER PRIMARY KEY, client_id INTEGER, test_name TEXT NOT NULL, test_data TEXT, date TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS invoices (id INTEGER PRIMARY KEY, client_id INTEGER, invoice_number TEXT UNIQUE, amount REAL NOT NULL, date TEXT NOT NULL, status TEXT DEFAULT 'pending', notes TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS objectives (id INTEGER PRIMARY KEY, client_id INTEGER, objective_text TEXT NOT NULL, is_achieved BOOLEAN DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS appointments (id INTEGER PRIMARY KEY, client_id INTEGER, title TEXT NOT NULL, start_time TEXT NOT NULL, end_time TEXT NOT NULL, notes TEXT, reminder_sent BOOLEAN DEFAULT 0, reminder_2_days BOOLEAN DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS personal_events (id INTEGER PRIMARY KEY, name TEXT NOT NULL, start_time TEXT NOT NULL, end_time TEXT NOT NULL, notes TEXT, event_type TEXT, color TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS therapist_info (id INTEGER PRIMARY KEY, name TEXT, address TEXT, phone TEXT, email TEXT, license_number TEXT, siret TEXT, rcp_info TEXT, bank_info TEXT, tva_applicable BOOLEAN DEFAULT 0, legal_form TEXT, vat_number TEXT, late_payment_mention TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS services (id INTEGER PRIMARY KEY, description TEXT NOT NULL, default_price REAL NOT NULL, duration_minutes INTEGER DEFAULT 60, is_active BOOLEAN DEFAULT 1, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS note_templates (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, structure TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS revenue_book (id INTEGER PRIMARY KEY AUTOINCREMENT, client_id INTEGER NOT NULL, invoice_reference TEXT NOT NULL, amount REAL NOT NULL, encash_date TEXT NOT NULL, payment_method TEXT NOT NULL, payment_reference TEXT, service_nature TEXT NOT NULL, notes TEXT, status TEXT DEFAULT 'valid', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, cancelled_at TIMESTAMP, FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS expenses (id INTEGER PRIMARY KEY, description TEXT, amount REAL, date DATE, category TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS expense_templates (id INTEGER PRIMARY KEY, name TEXT NOT NULL, description TEXT, amount REAL, category TEXT, is_recurring BOOLEAN DEFAULT 0, frequency TEXT DEFAULT 'monthly', is_default BOOLEAN DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS social_contributions (id INTEGER PRIMARY KEY, amount REAL, period TEXT, payment_date DATE, calculated_from_invoices BOOLEAN DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS app_settings (key TEXT PRIMARY KEY, value TEXT, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS email_config (id INTEGER PRIMARY KEY, email TEXT, password TEXT, sender_name TEXT, smtp_server TEXT, smtp_port INTEGER, use_tls BOOLEAN, confirmation_template TEXT);
    CREATE TABLE IF NOT EXISTS email_logs (id INTEGER PRIMARY KEY, appointment_id INTEGER, email TEXT NOT NULL, status TEXT NOT NULL, error_message TEXT, sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (appointment_id) REFERENCES appointments (id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS bank_account (id INTEGER PRIMARY KEY, balance REAL, date DATE);
    CREATE TABLE IF NOT EXISTS assets (id INTEGER PRIMARY KEY, description TEXT, value REAL, purchase_date DATE);
    CREATE TABLE IF NOT EXISTS supplier_debts (id INTEGER PRIMARY KEY, supplier_name TEXT, amount REAL, due_date DATE);
  `;
  db.exec(schema, (err) => {
    if (err) {
      console.error("Erreur lors de la création des tables", err.message);
    }
    db.close();
  });
}

/**
 * Récupère tous les clients actifs.
 * @returns {Promise<Array>} Une promesse qui résout avec une liste de clients.
 */
const getClients = () => {
  return new Promise((resolve, reject) => {
    const db = getDbConnection();
    db.all("SELECT * FROM clients WHERE is_archived = 0 ORDER BY name", [], (err, rows) => {
      if (err) reject(err);
      else resolve(rows);
      db.close();
    });
  });
};

/**
 * Ajoute un nouveau client.
 * @param {object} client - Les données du client à ajouter.
 * @returns {Promise<number>} Une promesse qui résout avec l'ID du nouveau client.
 */
const addClient = (client) => {
  return new Promise((resolve, reject) => {
    const { name, civility, address, email, phone, notes } = client;
    const db = getDbConnection();
    const sql = `INSERT INTO clients (name, civility, address, email, phone, notes) VALUES (?, ?, ?, ?, ?, ?)`;
    db.run(sql, [name, civility, address, email, phone, notes], function (err) {
      if (err) reject(err);
      else resolve(this.lastID);
      db.close();
    });
  });
};

/**
 * Met à jour un client existant.
 * @param {number} id - L'ID du client à mettre à jour.
 * @param {object} client - Les nouvelles données du client.
 * @returns {Promise<number>} Une promesse qui résout avec le nombre de lignes modifiées.
 */
const updateClient = (id, client) => {
  return new Promise((resolve, reject) => {
    const { name, civility, address, email, phone, notes } = client;
    const db = getDbConnection();
    const sql = `UPDATE clients SET name = ?, civility = ?, address = ?, email = ?, phone = ?, notes = ? WHERE id = ?`;
    db.run(sql, [name, civility, address, email, phone, notes, id], function (err) {
      if (err) reject(err);
      else resolve(this.changes);
      db.close();
    });
  });
};

/**
 * Supprime un client.
 * @param {number} id - L'ID du client à supprimer.
 * @returns {Promise<number>} Une promesse qui résout avec le nombre de lignes supprimées.
 */
const deleteClient = (id) => {
  return new Promise((resolve, reject) => {
    const db = getDbConnection();
    const sql = `DELETE FROM clients WHERE id = ?`;
    db.run(sql, id, function (err) {
      if (err) reject(err);
      else resolve(this.changes);
      db.close();
    });
  });
};

module.exports = {
  initializeDatabase,
  getClients,
  addClient,
  updateClient,
  deleteClient,
};