import sqlite3

class DatabaseManager:
    def __init__(self, db_name='cispjj.db'):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.create_tables()

    def create_tables(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                source TEXT,
                date TEXT
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        ''')
        self.conn.commit()

    def add_document(self, title, content, source, date):
        self.cursor.execute('''
            INSERT INTO documents (title, content, source, date)
            VALUES (?, ?, ?, ?)
        ''', (title, content, source, date))
        self.conn.commit()

    def get_documents(self):
        self.cursor.execute('SELECT id, title FROM documents ORDER BY date DESC')
        return self.cursor.fetchall()

    def get_document_content(self, doc_id):
        self.cursor.execute('SELECT content FROM documents WHERE id = ?', (doc_id,))
        result = self.cursor.fetchone()
        return result[0] if result else ""

    def search_documents(self, query):
        self.cursor.execute('SELECT id, title FROM documents WHERE title LIKE ? OR content LIKE ?', (f'%{query}%', f'%{query}%'))
        return self.cursor.fetchall()

    def get_setting(self, key):
        self.cursor.execute('SELECT value FROM settings WHERE key = ?', (key,))
        result = self.cursor.fetchone()
        return result[0] if result else None

    def set_setting(self, key, value):
        self.cursor.execute('INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)', (key, value))
        self.conn.commit()

    def close(self):
        self.conn.close()