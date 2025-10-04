# Fichier : modules/financial_manager.py
import sqlite3
from datetime import datetime, date
import logging
import os
import csv
from jinja2 import Environment, FileSystemLoader

try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch, cm
    from reportlab.lib import colors
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    logging.warning("ReportLab non disponible. Les exports PDF ne fonctionneront pas.")

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class FinancialManager:
    def __init__(self, db_manager):
        self.db_manager = db_manager
        self.urssaf_rate = 0.246  # 24,6% pour services (2025)
        self.cfp_rate = 0.002  # Contribution Formation Professionnelle (0,2%)
        self.annual_ca_threshold = 77700  # Seuil CA annuel pour services (2025)
        
        # Initialiser Jinja2 pour les templates
        template_dir = os.path.join(os.path.dirname(__file__), '..', 'data', 'templates')
        if os.path.exists(template_dir):
            self.env = Environment(loader=FileSystemLoader(template_dir))
        else:
            self.env = None
            logging.warning("Dossier templates non trouvé. Création des templates HTML impossible.")

    def get_quarter_dates(self, quarter: int, year: int) -> tuple[date, date]:
        """Retourne les dates de début et fin du trimestre."""
        if quarter == 1:
            start_date = date(year, 1, 1)
            end_date = date(year, 3, 31)
        elif quarter == 2:
            start_date = date(year, 4, 1)
            end_date = date(year, 6, 30)
        elif quarter == 3:
            start_date = date(year, 7, 1)
            end_date = date(year, 9, 30)
        elif quarter == 4:
            start_date = date(year, 10, 1)
            end_date = date(year, 12, 31)
        else:
            raise ValueError("Trimestre invalide (1-4 attendu).")
        return start_date, end_date

    def calculate_urssaf(self, quarter: int, year: int) -> dict:
        """Calcule les cotisations URSSAF pour le trimestre donné."""
        try:
            start_date, end_date = self.get_quarter_dates(quarter, year)
            cursor = self.db_manager.conn.cursor()
            
            # Calcul du CA du trimestre (factures payées)
            cursor.execute("""
                SELECT SUM(amount) as total_ca
                FROM invoices
                WHERE date BETWEEN ? AND ? AND status = 'paid'
            """, (start_date.isoformat(), end_date.isoformat()))
            result = cursor.fetchone()
            total_ca = result['total_ca'] or 0.0

            # Calcul cotisations
            urssaf_cotisation = total_ca * self.urssaf_rate
            cfp_cotisation = total_ca * self.cfp_rate
            total_cotisation = urssaf_cotisation + cfp_cotisation

            # Créer automatiquement l'entrée de dépense URSSAF si il y a du CA
            if total_ca > 0:
                self.db_manager.create_urssaf_expense_entry(quarter, year, total_cotisation)

            # Vérification seuil annuel
            cursor.execute("""
                SELECT SUM(amount) as annual_ca
                FROM invoices
                WHERE date LIKE ? AND status = 'paid'
            """, (f"{year}%",))
            annual_ca = cursor.fetchone()['annual_ca'] or 0.0
            threshold_alert = annual_ca > self.annual_ca_threshold

            return {
                "quarter": quarter,
                "year": year,
                "total_ca": total_ca,
                "urssaf_cotisation": urssaf_cotisation,
                "cfp_cotisation": cfp_cotisation,
                "total_cotisation": total_cotisation,
                "threshold_alert": threshold_alert,
                "annual_ca": annual_ca,
                "threshold": self.annual_ca_threshold
            }
        except sqlite3.Error as e:
            logging.error(f"Erreur calcul URSSAF: {e}")
            return {"error": str(e)}

    def generate_urssaf_report(self, file_path: str, urssaf_data: dict, therapist_data: dict) -> bool:
        """Génère un rapport PDF pour les cotisations URSSAF."""
        try:
            doc = SimpleDocTemplate(file_path, pagesize=A4, topMargin=2*cm, bottomMargin=2*cm, leftMargin=2*cm, rightMargin=2*cm)
            styles = getSampleStyleSheet()
            story = []

            style_h1 = ParagraphStyle(name='h1', parent=styles['Heading1'], fontSize=18, alignment=1, spaceAfter=20)
            style_body = ParagraphStyle(name='body', parent=styles['BodyText'], spaceAfter=6, leading=14)
            style_alert = ParagraphStyle(name='alert', parent=styles['BodyText'], textColor=colors.red, spaceBefore=10, spaceAfter=10)

            story.append(Paragraph(f"Rapport URSSAF - Trimestre {urssaf_data['quarter']} {urssaf_data['year']}", style_h1))

            therapist_info_text = f"""
                <b>{therapist_data.get('name', '')}</b><br/>
                {therapist_data.get('legal_form', '')}<br/>
                {therapist_data.get('address', '').replace('\n', '<br/>')}<br/>
                SIRET: {therapist_data.get('siret', '')}
            """
            story.append(Paragraph(therapist_info_text, style_body))
            story.append(Spacer(1, 1*cm))

            table_data = [
                ["Chiffre d'Affaires (TTC)", f"{urssaf_data['total_ca']:.2f} €"],
                ["Cotisations URSSAF (24,6%)", f"{urssaf_data['urssaf_cotisation']:.2f} €"],
                ["Contribution Formation Professionnelle (0,2%)", f"{urssaf_data['cfp_cotisation']:.2f} €"],
                ["Total à déclarer", f"<b>{urssaf_data['total_cotisation']:.2f} €</b>"]
            ]
            table_data_p = [[Paragraph(cell, style_body) for cell in row] for row in table_data]
            table = Table(table_data_p, colWidths=[8*cm, 5*cm])
            table.setStyle(TableStyle([
                ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('GRID', (0,0), (-1,-1), 1, colors.black)
            ]))
            story.append(table)
            story.append(Spacer(1, 1*cm))

            if urssaf_data['threshold_alert']:
                alert_text = f"⚠ Attention : Votre CA annuel ({urssaf_data['annual_ca']:.2f} €) dépasse le seuil de {self.annual_ca_threshold} €. Veuillez vérifier votre statut auto-entrepreneur."
                story.append(Paragraph(alert_text, style_alert))
            elif urssaf_data['total_ca'] == 0:
                story.append(Paragraph("Note : CA nul pour ce trimestre. Déclarez 0 € à l'URSSAF.", style_body))

            story.append(Spacer(1, 1*cm))
            story.append(Paragraph(f"Date limite de déclaration : {self.get_declaration_deadline(urssaf_data['quarter'], urssaf_data['year'])}", style_body))

            doc.build(story)
            return True
        except Exception as e:
            logging.error(f"Erreur génération rapport URSSAF: {e}")
            return False

    def get_declaration_deadline(self, quarter: int, year: int) -> str:
        """Retourne la date limite de déclaration pour le trimestre."""
        deadlines = {
            1: f"31/01/{year}",
            2: f"30/04/{year}",
            3: f"31/07/{year}",
            4: f"31/10/{year}"
        }
        return deadlines.get(quarter, "Date inconnue")

    # Méthodes comptables étendues
    def calculate_annual_revenue(self, year: int) -> float:
        """Calcule le chiffre d'affaires annuel (factures payées)"""
        try:
            invoices = self.db_manager.get_annual_paid_invoices(year)
            return sum(invoice['amount'] for invoice in invoices)
        except Exception as e:
            logging.error(f"Erreur calcul CA annuel: {e}")
            return 0.0

    def estimate_urssaf_contributions(self, year: int) -> float:
        """Estime les cotisations URSSAF pour une année"""
        try:
            revenue = self.calculate_annual_revenue(year)
            rate = self.db_manager.get_urssaf_rate()
            return revenue * rate
        except Exception as e:
            logging.error(f"Erreur estimation cotisations URSSAF: {e}")
            return 0.0

    def generate_income_statement(self, year: int) -> dict:
        """Génère le compte de résultat pour une année"""
        try:
            revenue = self.calculate_annual_revenue(year)
            
            # Cotisations URSSAF payées
            cursor = self.db_manager.conn.cursor()
            cursor.execute("""
                SELECT SUM(amount) as total 
                FROM social_contributions 
                WHERE strftime('%Y', payment_date) = ? AND payment_date IS NOT NULL
            """, (str(year),))
            social_contributions = cursor.fetchone()['total'] or 0.0
            
            # Autres charges
            cursor.execute("""
                SELECT SUM(amount) as total 
                FROM expenses 
                WHERE strftime('%Y', date) = ?
            """, (str(year),))
            expenses = cursor.fetchone()['total'] or 0.0
            
            net_income = revenue - social_contributions - expenses
            
            return {
                'year': year,
                'revenue': revenue,
                'social_contributions': social_contributions,
                'expenses': expenses,
                'net_income': net_income
            }
        except Exception as e:
            logging.error(f"Erreur génération compte de résultat: {e}")
            return {
                'year': year,
                'revenue': 0.0,
                'social_contributions': 0.0,
                'expenses': 0.0,
                'net_income': 0.0
            }

    def generate_balance_sheet(self, year: int) -> dict:
        """Génère le bilan comptable pour une année"""
        try:
            cursor = self.db_manager.conn.cursor()
            
            # Actif
            # Trésorerie (dernier solde de l'année)
            cursor.execute("""
                SELECT balance FROM bank_account 
                WHERE strftime('%Y', date) = ? 
                ORDER BY date DESC LIMIT 1
            """, (str(year),))
            result = cursor.fetchone()
            cash = result['balance'] if result else 0.0
            
            # Créances clients (factures impayées)
            outstanding_invoices = self.db_manager.get_outstanding_invoices(year)
            receivables = sum(invoice['amount'] for invoice in outstanding_invoices)
            
            # Immobilisations (acquisitions jusqu'à la fin de l'année)
            cursor.execute("""
                SELECT SUM(value) as total 
                FROM assets 
                WHERE strftime('%Y', purchase_date) <= ?
            """, (str(year),))
            result = cursor.fetchone()
            fixed_assets = result['total'] or 0.0
            
            # Passif
            # Cotisations URSSAF dues
            unpaid_social = self.db_manager.get_unpaid_social_contributions(year)
            
            # Dettes fournisseurs
            cursor.execute("""
                SELECT SUM(amount) as total 
                FROM supplier_debts 
                WHERE strftime('%Y', due_date) = ?
            """, (str(year),))
            result = cursor.fetchone()
            supplier_debts = result['total'] or 0.0
            
            # Capitaux propres
            total_assets = cash + receivables + fixed_assets
            total_liabilities = unpaid_social + supplier_debts
            equity = total_assets - total_liabilities
            
            return {
                'year': year,
                'assets': {
                    'cash': cash,
                    'receivables': receivables,
                    'fixed_assets': fixed_assets,
                    'total': total_assets
                },
                'liabilities': {
                    'social_contributions': unpaid_social,
                    'supplier_debts': supplier_debts,
                    'total': total_liabilities,
                    'equity': equity
                }
            }
        except Exception as e:
            logging.error(f"Erreur génération bilan: {e}")
            return {
                'year': year,
                'assets': {'cash': 0.0, 'receivables': 0.0, 'fixed_assets': 0.0, 'total': 0.0},
                'liabilities': {'social_contributions': 0.0, 'supplier_debts': 0.0, 'total': 0.0, 'equity': 0.0}
            }

    def export_accounting_records(self, year: int, output_path: str) -> bool:
        """Exporte les écritures comptables en CSV"""
        try:
            # Créer le dossier s'il n'existe pas
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            invoices = self.db_manager.get_annual_paid_invoices(year)
            cursor = self.db_manager.conn.cursor()
            cursor.execute("""
                SELECT * FROM expenses 
                WHERE strftime('%Y', date) = ?
            """, (str(year),))
            expenses = cursor.fetchall()
            
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f, delimiter=';')
                writer.writerow(['Type', 'Date', 'Description', 'Montant'])
                
                # Factures (recettes)
                for inv in invoices:
                    writer.writerow([
                        'Recette',
                        inv['date'],
                        f"Facture {inv['invoice_number']}",
                        inv['amount']
                    ])
                
                # Dépenses
                for exp in expenses:
                    writer.writerow([
                        'Dépense',
                        exp['date'],
                        exp['description'],
                        exp['amount']
                    ])
            
            logging.info(f"Export comptable sauvegardé: {output_path}")
            return True
        except Exception as e:
            logging.error(f"Erreur export comptable: {e}")
            return False

    def export_income_statement(self, year: int, output_path: str) -> bool:
        """Exporte le compte de résultat en PDF"""
        try:
            if not REPORTLAB_AVAILABLE:
                logging.error("ReportLab non disponible pour l'export PDF")
                return False
            
            # Créer le dossier s'il n'existe pas
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Créer le document PDF
            doc = SimpleDocTemplate(output_path, pagesize=A4)
            styles = getSampleStyleSheet()
            story = []
            
            # Titre
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=16,
                spaceAfter=30,
                alignment=1  # Centré
            )
            story.append(Paragraph(f"COMPTE DE RÉSULTAT {year}", title_style))
            story.append(Spacer(1, 20))
            
            # Données du compte de résultat
            data = self.generate_income_statement(year)
            
            # Tableau des données
            table_data = [
                ['Poste', 'Montant (€)'],
                ['Chiffre d\'affaires', f"{data.get('total_revenue', 0):.2f}"],
                ['Total URSSAF', f"{data.get('total_urssaf', 0):.2f}"],
                ['Résultat net', f"{data.get('net_result', 0):.2f}"]
            ]
            
            table = Table(table_data, colWidths=[4*inch, 2*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(table)
            story.append(Spacer(1, 20))
            
            # Construire le PDF
            doc.build(story)
            logging.info(f"Compte de résultat exporté: {output_path}")
            return True
        except Exception as e:
            logging.error(f"Erreur export compte de résultat: {e}")
            return False

    def export_balance_sheet(self, year: int, output_path: str) -> bool:
        """Exporte le bilan comptable en PDF"""
        try:
            if not REPORTLAB_AVAILABLE:
                logging.error("ReportLab non disponible pour l'export PDF")
                return False
            
            # Créer le dossier s'il n'existe pas
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Créer le document PDF
            doc = SimpleDocTemplate(output_path, pagesize=A4)
            styles = getSampleStyleSheet()
            story = []
            
            # Titre
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=16,
                spaceAfter=30,
                alignment=1  # Centré
            )
            story.append(Paragraph(f"BILAN COMPTABLE {year}", title_style))
            story.append(Spacer(1, 20))
            
            # Données du bilan
            data = self.generate_balance_sheet(year)
            
            # Tableau des données
            table_data = [
                ['Poste', 'Montant (€)'],
                ['Actif total', f"{data.get('total_assets', 0):.2f}"],
                ['Passif total', f"{data.get('total_liabilities', 0):.2f}"],
                ['Capitaux propres', f"{data.get('equity', 0):.2f}"]
            ]
            
            table = Table(table_data, colWidths=[4*inch, 2*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(table)
            story.append(Spacer(1, 20))
            
            # Construire le PDF
            doc.build(story)
            logging.info(f"Bilan comptable exporté: {output_path}")
            return True
        except Exception as e:
            logging.error(f"Erreur export bilan: {e}")
            return False

    def get_financial_summary(self, year: int) -> dict:
        """Retourne un résumé financier pour l'affichage"""
        try:
            income_statement = self.generate_income_statement(year)
            balance_sheet = self.generate_balance_sheet(year)
            
            return {
                'year': year,
                'revenue': income_statement['revenue'],
                'net_income': income_statement['net_income'],
                'total_assets': balance_sheet['assets']['total'],
                'equity': balance_sheet['liabilities']['equity']
            }
        except Exception as e:
            logging.error(f"Erreur résumé financier: {e}")
            return {
                'year': year,
                'revenue': 0.0,
                'net_income': 0.0,
                'total_assets': 0.0,
                'equity': 0.0
            }
