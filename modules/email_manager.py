# Fichier : modules/email_manager.py

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import logging

class EmailManager:
    def __init__(self, db_manager):
        self.db_manager = db_manager
        self.logger = logging.getLogger(__name__)

    def get_email_config(self):
        """Récupère la configuration email depuis la base de données"""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='email_config'")
            if not cursor.fetchone():
                self.logger.warning("Table email_config n'existe pas")
                return None
            cursor.execute("SELECT * FROM email_config LIMIT 1")
            config = cursor.fetchone()
            return dict(config) if config else None
        except Exception as e:
            self.logger.error(f"Erreur récupération config email: {e}")
            return None

    def save_email_config(self, config):
        """Sauvegarde la configuration email et retourne un message d'erreur en cas d'échec."""
        conn = None # Définir conn ici pour qu'il soit accessible dans le bloc except
        try:
            # Debug : afficher les valeurs reçues
            self.logger.info(f"Configuration reçue: {config}")
            
            # Vérifier que les champs obligatoires sont présents
            if not config.get('email'):
                return False, "L'adresse email est obligatoire"
            if not config.get('smtp_server'):
                return False, "Le serveur SMTP est obligatoire"
            
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM email_config LIMIT 1")
            row = cursor.fetchone()

            if row:
                config_id = row['id']
                cursor.execute("""
                    UPDATE email_config SET
                    email = ?, password = ?, sender_name = ?, cabinet_address = ?,
                    smtp_server = ?, smtp_port = ?, use_tls = ?, auto_send = ?,
                    confirmation_template = ?, updated_at = ?
                    WHERE id = ?
                """, (
                    config['email'], config['password'], config['sender_name'],
                    config['cabinet_address'], config['smtp_server'], config['smtp_port'],
                    config['use_tls'], config['auto_send'], config['confirmation_template'],
                    datetime.now().isoformat(), config_id
                ))
            else:
                cursor.execute("""
                    INSERT INTO email_config
                    (email, password, sender_name, cabinet_address, smtp_server,
                     smtp_port, use_tls, auto_send, confirmation_template, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    config['email'], config['password'], config['sender_name'],
                    config['cabinet_address'], config['smtp_server'], config['smtp_port'],
                    config['use_tls'], config['auto_send'], config['confirmation_template'],
                    datetime.now().isoformat(), datetime.now().isoformat()
                ))
            conn.commit()
            self.logger.info("Configuration email sauvegardée avec succès")
            return True, None  # Succès, pas de message d'erreur
        except Exception as e:
            self.logger.error(f"Erreur sauvegarde config email: {e}")
            if conn:
                conn.rollback()
            return False, str(e)  # Échec, retourne le message d'erreur

    def is_email_configured(self):
        """Vérifie si l'email est configuré"""
        config = self.get_email_config()
        return config is not None and config.get('email') and config.get('smtp_server')

    def get_smtp_config(self):
        """Retourne la configuration SMTP pour diagnostic"""
        config = self.get_email_config()
        if not config:
            return None
        return {
            'server': config.get('smtp_server'),
            'port': config.get('smtp_port'),
            'username': config.get('email'),
            'use_ssl': config.get('use_tls', True),
            'password_configured': bool(config.get('password'))
        }

    def test_connection(self, config):
        """Teste la connexion SMTP"""
        try:
            server = smtplib.SMTP(config['smtp_server'], config['smtp_port'])
            if config.get('use_tls', True):
                server.starttls()
            server.login(config['email'], config['password'])
            server.quit()
            return True, "Connexion SMTP réussie"
        except Exception as e:
            return False, f"Erreur de connexion SMTP: {str(e)}"

    def send_email(self, to_email, subject, body, config=None):
        """Envoie un email"""
        if not config:
            config = self.get_email_config()
        
        if not config:
            return False, "Configuration email non trouvée"
        
        try:
            msg = MIMEMultipart()
            msg['From'] = f"{config['sender_name']} <{config['email']}>"
            msg['To'] = to_email
            msg['Subject'] = subject
            
            msg.attach(MIMEText(body, 'plain', 'utf-8'))
            
            # Configurer un timeout de 5 secondes pour éviter les freezes
            server = smtplib.SMTP(config['smtp_server'], config['smtp_port'], timeout=5)
            if config.get('use_tls', True):
                server.starttls()
            server.login(config['email'], config['password'])
            
            text = msg.as_string()
            server.sendmail(config['email'], to_email, text)
            server.quit()
            
            return True, "Email envoyé avec succès"
        except Exception as e:
            return False, f"Erreur envoi email: {str(e)}"

    def send_email_with_attachment(self, to_email, subject, body, attachment_path, attachment_name=None, config=None):
        """Envoie un email avec pièce jointe"""
        try:
            if config is None:
                config = self.get_email_config()
            
            if not config:
                return False, "Configuration email manquante"
            
            from email.mime.multipart import MIMEMultipart
            from email.mime.text import MIMEText
            from email.mime.base import MIMEBase
            from email import encoders
            import os
            
            # Vérifier que le fichier existe
            if not os.path.exists(attachment_path):
                return False, f"Fichier non trouvé: {attachment_path}"
            
            # Créer le message
            msg = MIMEMultipart()
            msg['From'] = f"{config.get('sender_name', 'Thérapeute')} <{config['email']}>"
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Ajouter le corps du message
            msg.attach(MIMEText(body, 'plain', 'utf-8'))
            
            # Ajouter la pièce jointe
            with open(attachment_path, "rb") as attachment:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(attachment.read())
            
            encoders.encode_base64(part)
            
            # Définir le nom du fichier joint
            filename = attachment_name or os.path.basename(attachment_path)
            part.add_header(
                'Content-Disposition',
                f'attachment; filename= {filename}',
            )
            
            msg.attach(part)
            
            # Envoyer l'email
            server = smtplib.SMTP(config['smtp_server'], config['smtp_port'], timeout=10)
            if config.get('use_tls', True):
                server.starttls()
            server.login(config['email'], config['password'])
            
            text = msg.as_string()
            server.sendmail(config['email'], to_email, text)
            server.quit()
            
            return True, "Email avec pièce jointe envoyé avec succès"
            
        except Exception as e:
            return False, f"Erreur envoi email avec pièce jointe: {str(e)}"

    def send_appointment_confirmation(self, client_email, client_name, appointment_data, cabinet_address, therapist_name, client_civility="Monsieur"):
        """Envoie un email de confirmation de rendez-vous"""
        import logging
        
        logging.info(f"🚀 Début send_appointment_confirmation pour {client_email}")
        
        config = self.get_email_config()
        logging.info(f"📧 Configuration récupérée: {config is not None}")
        
        if not config:
            logging.error("❌ Aucune configuration email trouvée")
            return False, "Configuration email manquante"
            
        if not config.get('auto_send', True):
            logging.warning("⚠️ Envoi automatique désactivé dans la config")
            return False, "Email automatique désactivé dans la configuration"
            
        logging.info(f"✅ Configuration OK - auto_send: {config.get('auto_send', True)}")
        
        # Récupérer le template
        template = config.get('confirmation_template', '')
        if not template:
            template = self.get_default_template()
        
        # Récupérer le message personnalisé
        custom_message = config.get('custom_message', '') or ''
        
        # Remplacer les placeholders
        try:
            start_time = datetime.fromisoformat(appointment_data['start_time'])
            end_time = datetime.fromisoformat(appointment_data['end_time'])
            
            formatted_date = start_time.strftime('%A %d %B %Y')
            formatted_time = start_time.strftime('%H:%M')
            duration = int((end_time - start_time).total_seconds() / 60)
            
            # Remplacer les placeholders dans le template principal
            body = template.format(
                client_civility=client_civility or 'Monsieur',
                client_name=client_name or 'Client',
                appointment_date=formatted_date,
                appointment_time=formatted_time,
                appointment_duration=duration,
                appointment_title=appointment_data.get('title', 'Consultation'),
                cabinet_address=cabinet_address or 'Adresse non renseignée',
                therapist_name=therapist_name or 'Thérapeute'
            )
            
            # Ajouter le message personnalisé s'il existe
            if custom_message and custom_message.strip():
                # Remplacer les placeholders dans le message personnalisé
                custom_formatted = custom_message.format(
                    client_civility=client_civility or 'Monsieur',
                    client_name=client_name or 'Client',
                    appointment_date=formatted_date,
                    appointment_time=formatted_time,
                    appointment_duration=duration,
                    appointment_title=appointment_data.get('title', 'Consultation'),
                    cabinet_address=cabinet_address or 'Adresse non renseignée',
                    therapist_name=therapist_name or 'Thérapeute'
                )
                # Insérer le message personnalisé avant la signature
                body = body.replace("Cordialement,", f"{custom_formatted}\n\nCordialement,")
            
            subject = f"Confirmation de rendez-vous - {formatted_date}"
            
            logging.info(f"📩 Prêt à envoyer email:")
            logging.info(f"   • Destinataire: {client_email}")
            logging.info(f"   • Sujet: {subject}")
            logging.info(f"   • Taille body: {len(body)} caractères")
            
            success, message = self.send_email(client_email, subject, body, config)
            
            logging.info(f"📊 Résultat envoi email: {success} - {message}")
            
            if success:
                self.log_appointment_email(client_email, appointment_data['id'], 'sent')
            return success, message
            
        except Exception as e:
            return False, f"Erreur formatage email: {str(e)}"

    def get_default_template(self):
        """Retourne le template par défaut"""
        return """{client_civility},

Je vous confirme notre rendez-vous du {appointment_date} à {appointment_time}.

Détails du rendez-vous :
- Date : {appointment_date}
- Heure : {appointment_time}
- Durée : {appointment_duration} minutes
- Type : {appointment_title}

Adresse du cabinet :
{cabinet_address}

En cas d'empêchement, merci de me contacter au plus tôt.

Cordialement,
{therapist_name}

---
Ce message a été envoyé automatiquement. Merci de ne pas répondre à cette adresse."""

    def log_appointment_email(self, client_email, appointment_id, status):
        """Enregistre l'envoi d'email dans les logs"""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            # La table email_logs a le schéma (id, appointment_id, email, status, error_message, sent_at)
            cursor.execute("""
                INSERT INTO email_logs (appointment_id, email, status, sent_at)
                VALUES (?, ?, ?, ?)
            """, (appointment_id, client_email, status, datetime.now().isoformat()))
            conn.commit()
        except Exception as e:
            self.logger.error(f"Erreur log email: {e}")

    def get_email_logs(self, limit=50):
        """Récupère les logs d'emails"""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM email_logs 
                ORDER BY sent_at DESC 
                LIMIT ?
            """, (limit,))
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            self.logger.error(f"Erreur récupération logs: {e}")
            return []
    
    def get_email_status(self):
        """Retourne le statut de la configuration email"""
        config = self.get_email_config()
        if not config:
            return "Non configuré"
        
        if not config.get('email') or not config.get('smtp_server'):
            return "Configuration incomplète"
        
        return "Configuré"