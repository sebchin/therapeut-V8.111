# Fichier : modules/pdf_exporter.py
import os
import logging
from datetime import datetime
from PyQt5.QtWidgets import QFileDialog, QMessageBox, QApplication
from PyQt5.QtCore import QObject, pyqtSignal, QStandardPaths
from PyQt5.QtPrintSupport import QPrinter, QPrintDialog
from PyQt5.QtGui import QTextDocument, QPainter, QFont
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
import json

class PDFExporter(QObject):
    """Gestionnaire d'export PDF pour tous les documents"""
    
    export_completed = pyqtSignal(str)  # Signal émis quand l'export est terminé
    export_error = pyqtSignal(str)  # Signal émis en cas d'erreur
    
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Configure les styles personnalisés pour les exports PDF"""
        # Style pour les titres principaux
        self.title_style = ParagraphStyle(
            'CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=TA_CENTER,
            textColor=colors.darkblue
        )
        
        # Style pour les sous-titres
        self.subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=self.styles['Heading2'],
            fontSize=12,
            spaceAfter=12,
            spaceBefore=12,
            textColor=colors.darkgreen
        )
        
        # Style pour le contenu
        self.content_style = ParagraphStyle(
            'CustomContent',
            parent=self.styles['Normal'],
            fontSize=10,
            spaceAfter=6,
            leftIndent=20
        )
    
    def export_facture(self, facture_data, output_path=None):
        """Exporte une facture en PDF"""
        try:
            if not output_path:
                output_path = self._get_save_path("Facture", "facture.pdf")
                if not output_path:
                    return False
            
            doc = SimpleDocTemplate(output_path, pagesize=A4)
            story = []
            
            # En-tête de la facture
            story.append(Paragraph("FACTURE", self.title_style))
            story.append(Spacer(1, 20))
            
            # Informations de la facture
            facture_info = [
                ["Numéro de facture:", facture_data.get('number', 'N/A')],
                ["Date:", facture_data.get('date', 'N/A')],
                ["Client:", facture_data.get('client_name', 'N/A')],
                ["Montant:", f"{facture_data.get('amount', 0):.2f} €"],
                ["Statut:", facture_data.get('status', 'N/A')]
            ]
            
            facture_table = Table(facture_info, colWidths=[2*inch, 3*inch])
            facture_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ]))
            
            story.append(facture_table)
            story.append(Spacer(1, 20))
            
            # Description des services
            if facture_data.get('description'):
                story.append(Paragraph("Description des services:", self.subtitle_style))
                story.append(Paragraph(facture_data['description'], self.content_style))
                story.append(Spacer(1, 12))
            
            doc.build(story)
            self.export_completed.emit(f"Facture exportée: {output_path}")
            return True
            
        except Exception as e:
            error_msg = f"Erreur export facture: {str(e)}"
            self.export_error.emit(error_msg)
            logging.error(error_msg)
            return False
    
    def export_note_suivi(self, note_data, output_path=None):
        """Exporte une note de suivi en PDF"""
        try:
            if not output_path:
                output_path = self._get_save_path("Note de suivi", "note_suivi.pdf")
                if not output_path:
                    return False
            
            doc = SimpleDocTemplate(output_path, pagesize=A4)
            story = []
            
            # En-tête de la note
            story.append(Paragraph("NOTE DE SUIVI", self.title_style))
            story.append(Spacer(1, 20))
            
            # Informations de la note
            note_info = [
                ["Client:", note_data.get('client_name', 'N/A')],
                ["Date:", note_data.get('date', 'N/A')],
                ["Type de séance:", note_data.get('session_type', 'N/A')],
                ["Durée:", f"{note_data.get('duration', 0)} minutes"]
            ]
            
            note_table = Table(note_info, colWidths=[2*inch, 3*inch])
            note_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ]))
            
            story.append(note_table)
            story.append(Spacer(1, 20))
            
            # Contenu de la note
            story.append(Paragraph("Contenu de la séance:", self.subtitle_style))
            story.append(Paragraph(note_data.get('content', 'Aucun contenu'), self.content_style))
            story.append(Spacer(1, 12))
            
            # Objectifs et observations
            if note_data.get('objectives'):
                story.append(Paragraph("Objectifs:", self.subtitle_style))
                story.append(Paragraph(note_data['objectives'], self.content_style))
                story.append(Spacer(1, 12))
            
            if note_data.get('observations'):
                story.append(Paragraph("Observations:", self.subtitle_style))
                story.append(Paragraph(note_data['observations'], self.content_style))
            
            doc.build(story)
            self.export_completed.emit(f"Note de suivi exportée: {output_path}")
            return True
            
        except Exception as e:
            error_msg = f"Erreur export note de suivi: {str(e)}"
            self.export_error.emit(error_msg)
            logging.error(error_msg)
            return False
    
    def export_test_psychologique(self, test_data, output_path=None):
        """Exporte un test psychologique en PDF"""
        try:
            if not output_path:
                output_path = self._get_save_path("Test psychologique", "test_psychologique.pdf")
                if not output_path:
                    return False
            
            doc = SimpleDocTemplate(output_path, pagesize=A4)
            story = []
            
            # En-tête du test
            story.append(Paragraph("TEST PSYCHOLOGIQUE", self.title_style))
            story.append(Spacer(1, 20))
            
            # Informations du test
            test_info = [
                ["Client:", test_data.get('client_name', 'N/A')],
                ["Date:", test_data.get('date', 'N/A')],
                ["Type de test:", test_data.get('test_type', 'N/A')],
                ["Score:", test_data.get('score', 'N/A')],
                ["Interprétation:", test_data.get('interpretation', 'N/A')]
            ]
            
            test_table = Table(test_info, colWidths=[2*inch, 3*inch])
            test_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ]))
            
            story.append(test_table)
            story.append(Spacer(1, 20))
            
            # Résultats détaillés
            if test_data.get('results'):
                story.append(Paragraph("Résultats détaillés:", self.subtitle_style))
                story.append(Paragraph(test_data['results'], self.content_style))
                story.append(Spacer(1, 12))
            
            # Recommandations
            if test_data.get('recommendations'):
                story.append(Paragraph("Recommandations:", self.subtitle_style))
                story.append(Paragraph(test_data['recommendations'], self.content_style))
            
            doc.build(story)
            self.export_completed.emit(f"Test psychologique exporté: {output_path}")
            return True
            
        except Exception as e:
            error_msg = f"Erreur export test psychologique: {str(e)}"
            self.export_error.emit(error_msg)
            logging.error(error_msg)
            return False
    
    def export_fiche_client(self, client_data, output_path=None):
        """Exporte une fiche client complète en PDF"""
        try:
            if not output_path:
                output_path = self._get_save_path("Fiche client", f"fiche_client_{client_data.get('name', 'client')}.pdf")
                if not output_path:
                    return False
            
            doc = SimpleDocTemplate(output_path, pagesize=A4)
            story = []
            
            # En-tête de la fiche client
            story.append(Paragraph("FICHE CLIENT", self.title_style))
            story.append(Spacer(1, 20))
            
            # Informations personnelles
            story.append(Paragraph("Informations personnelles:", self.subtitle_style))
            personal_info = [
                ["Nom:", client_data.get('name', 'N/A')],
                ["Prénom:", client_data.get('first_name', 'N/A')],
                ["Date de naissance:", client_data.get('birth_date', 'N/A')],
                ["Téléphone:", client_data.get('phone', 'N/A')],
                ["Email:", client_data.get('email', 'N/A')],
                ["Adresse:", client_data.get('address', 'N/A')]
            ]
            
            personal_table = Table(personal_info, colWidths=[2*inch, 3*inch])
            personal_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ]))
            
            story.append(personal_table)
            story.append(Spacer(1, 20))
            
            # Historique médical
            if client_data.get('medical_history'):
                story.append(Paragraph("Historique médical:", self.subtitle_style))
                story.append(Paragraph(client_data['medical_history'], self.content_style))
                story.append(Spacer(1, 12))
            
            # Notes et observations
            if client_data.get('notes'):
                story.append(Paragraph("Notes et observations:", self.subtitle_style))
                story.append(Paragraph(client_data['notes'], self.content_style))
            
            doc.build(story)
            self.export_completed.emit(f"Fiche client exportée: {output_path}")
            return True
            
        except Exception as e:
            error_msg = f"Erreur export fiche client: {str(e)}"
            self.export_error.emit(error_msg)
            logging.error(error_msg)
            return False
    
    def export_donnees_financieres(self, financial_data, output_path=None):
        """Exporte les données financières en PDF"""
        try:
            if not output_path:
                output_path = self._get_save_path("Données financières", "donnees_financieres.pdf")
                if not output_path:
                    return False
            
            doc = SimpleDocTemplate(output_path, pagesize=A4)
            story = []
            
            # En-tête
            story.append(Paragraph("RAPPORT FINANCIER", self.title_style))
            story.append(Spacer(1, 20))
            
            # Résumé financier
            story.append(Paragraph("Résumé financier:", self.subtitle_style))
            summary_data = [
                ["Revenus:", f"{financial_data.get('revenue', 0):.2f} €"],
                ["Dépenses:", f"{financial_data.get('expenses', 0):.2f} €"],
                ["Bénéfice net:", f"{financial_data.get('profit', 0):.2f} €"],
                ["Trésorerie:", f"{financial_data.get('cash_balance', 0):.2f} €"]
            ]
            
            summary_table = Table(summary_data, colWidths=[2*inch, 3*inch])
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ]))
            
            story.append(summary_table)
            story.append(Spacer(1, 20))
            
            # Détails des dépenses par catégorie
            if financial_data.get('expenses_by_category'):
                story.append(Paragraph("Dépenses par catégorie:", self.subtitle_style))
                expenses_data = [["Catégorie", "Montant"]]
                for category, amount in financial_data['expenses_by_category'].items():
                    expenses_data.append([category, f"{amount:.2f} €"])
                
                expenses_table = Table(expenses_data, colWidths=[3*inch, 2*inch])
                expenses_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, -1), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                
                story.append(expenses_table)
                story.append(Spacer(1, 20))
            
            doc.build(story)
            self.export_completed.emit(f"Données financières exportées: {output_path}")
            return True
            
        except Exception as e:
            error_msg = f"Erreur export données financières: {str(e)}"
            self.export_error.emit(error_msg)
            logging.error(error_msg)
            return False
    
    def _get_save_path(self, document_type, default_filename):
        """Obtient le chemin de sauvegarde via un dialogue"""
        try:
            downloads_path = QStandardPaths.writableLocation(QStandardPaths.DownloadLocation)
            default_path = os.path.join(downloads_path, default_filename)
            
            file_path, _ = QFileDialog.getSaveFileName(
                None,
                f"Enregistrer {document_type}",
                default_path,
                "PDF Files (*.pdf)"
            )
            
            return file_path if file_path else None
            
        except Exception as e:
            logging.error(f"Erreur dialogue sauvegarde: {e}")
            return None
