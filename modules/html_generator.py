# Fichier : modules/html_generator.py
import jinja2
import os
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def generate_html_report(template_path, data):
    try:
        template_loader = jinja2.FileSystemLoader(searchpath=os.path.dirname(template_path))
        template_env = jinja2.Environment(loader=template_loader, autoescape=True)
        
        def nl2br(value):
            return value.replace('\n', '<br>\n')
        template_env.filters['nl2br'] = nl2br
        
        template = template_env.get_template(os.path.basename(template_path))
        return template.render(data)
    except jinja2.TemplateError as e:
        logging.error(f"Erreur génération HTML: {e}")
        raise