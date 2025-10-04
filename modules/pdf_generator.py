# Fichier : modules/pdf_generator.py
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.pagesizes import A4
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def generate_invoice_pdf(file_path, therapist_data, client_data, invoice_details):
    try:
        doc = SimpleDocTemplate(str(file_path), pagesize=A4, topMargin=2*cm, bottomMargin=2*cm, leftMargin=2*cm, rightMargin=2*cm)
        styles = getSampleStyleSheet()
        story = []

        style_h1 = ParagraphStyle(name='h1', parent=styles['Heading1'], fontSize=18, alignment=1, spaceAfter=20)
        style_body = ParagraphStyle(name='body', parent=styles['BodyText'], spaceAfter=6, leading=14)
        style_right = ParagraphStyle(name='right', parent=style_body, alignment=2)
        style_footer = ParagraphStyle(name='footer', parent=styles['Italic'], fontSize=8, alignment=1, leading=12)

        story.append(Paragraph(f"Facture n° {invoice_details['invoice']['invoice_number']}", style_h1))

        therapist_info_text = f"""
            <b>{therapist_data.get('name', '')}</b><br/>
            {therapist_data.get('legal_form', '')}<br/>
            {therapist_data.get('address', '').replace('\\n', '<br/>')}<br/>
            SIRET: {therapist_data.get('siret', '')}<br/>
            N° TVA: {therapist_data.get('vat_number', 'Non applicable')}
        """
        client_info_text = f"""
            <b>Facturé à :</b><br/>
            {client_data.get('name', '')}<br/>
            {client_data.get('address', '').replace('\\n', '<br/>')}<br/>
            Email: {client_data.get('email', '')}
        """
        
        info_table = Table([[Paragraph(therapist_info_text, style_body), Paragraph(client_info_text, style_body)]], colWidths=[doc.width/2.0]*2)
        info_table.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP')]))
        story.append(info_table)
        story.append(Spacer(1, 1*cm))

        issue_date = datetime.fromisoformat(invoice_details['invoice']['issue_date']).strftime('%d/%m/%Y')
        due_date = datetime.fromisoformat(invoice_details['invoice']['due_date']).strftime('%d/%m/%Y')
        story.append(Paragraph(f"Date d'émission : {issue_date}", style_right))
        story.append(Paragraph(f"Date d'échéance : {due_date}", style_right))
        story.append(Spacer(1, 1*cm))

        table_data = [['Description', 'Date Prestation', 'Qté', 'Prix U. HT', 'TVA (%)', 'Total Ligne HT']]
        for item in invoice_details['items']:
            service_date_str = "N/A"
            if service_date_obj := item.get('service_date'):
                try: service_date_str = datetime.fromisoformat(service_date_obj).strftime('%d/%m/%Y')
                except (ValueError, TypeError): service_date_str = "Date invalide"
            
            table_data.append([
                Paragraph(item['description'], style_body), service_date_str, f"{item['quantity']:.2f}",
                f"{item['unit_price']:.2f} €", f"{item['vat_rate']:.2f}%", f"{item['quantity'] * item['unit_price']:.2f} €"
            ])
        
        invoice_table = Table(table_data, colWidths=[doc.width*0.35, doc.width*0.15, doc.width*0.1, doc.width*0.15, doc.width*0.1, doc.width*0.15])
        invoice_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#4a5568")),('TEXTCOLOR',(0,0),(-1,0), colors.whitesmoke),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('ALIGN', (0,1), (0,-1), 'LEFT'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),('BOTTOMPADDING', (0,0), (-1,0), 12), ('GRID', (0,0), (-1,-1), 1, colors.black)
        ]))
        story.append(invoice_table)
        story.append(Spacer(1, 1*cm))

        total_ht = invoice_details['invoice']['total_ht']
        total_ttc = invoice_details['invoice']['total_ttc']
        total_tva = total_ttc - total_ht
        totals_data = [['Total HT', f'{total_ht:.2f} €'], ['Montant TVA', f'{total_tva:.2f} €'], ['<b>Total TTC</b>', f'<b>{total_ttc:.2f} €</b>']]
        
        totals_data_p = [[Paragraph(cell, style_body) for cell in row] for row in totals_data]
        
        totals_table = Table(totals_data_p, colWidths=[3*cm, 3*cm], hAlign='RIGHT')
        totals_table.setStyle(TableStyle([('ALIGN', (0,0), (-1,-1), 'RIGHT'), ('GRID', (0,0), (-1,-1), 1, colors.grey)]))
        story.append(totals_table)
        story.append(Spacer(1, 2*cm))
        
        if not therapist_data.get('tva_applicable', False):
            story.append(Paragraph("TVA non applicable, art. 293 B du CGI.", style_footer))
        
        if late_payment_mention := therapist_data.get('late_payment_mention'):
            story.append(Paragraph(late_payment_mention, style_footer))
        
        if bank_info := therapist_data.get('bank_info'):
            story.append(Spacer(1, 0.5*cm))
            story.append(Paragraph(f"Informations de paiement : {bank_info.replace('\\n', '<br/>')}", style_footer))
        
        doc.build(story)
    except Exception as e:
        logging.error(f"Erreur génération PDF facture: {e}")
        raise