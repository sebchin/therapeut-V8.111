import os
import logging
from docx import Document
import PyPDF2
import odf.opendocument
import odf.text

logger = logging.getLogger(__name__)

def extract_text_from_docx(path: str) -> str | None:
    try:
        doc = Document(path)
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        return "\n\n".join(paragraphs)
    except Exception as e:
        logger.debug(f"extract_docx failed for {path}: {e}")
        return None

def extract_text_from_pdf(path: str) -> str | None:
    try:
        with open(path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            pages = []
            for p in reader.pages:
                text = p.extract_text() or ''
                if text.strip():
                    pages.append(text.strip())
            return "\n\n".join(pages)
    except Exception as e:
        logger.debug(f"extract_pdf failed for {path}: {e}")
        return None

def extract_text_from_txt(path: str) -> str | None:
    encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
    for enc in encodings:
        try:
            with open(path, 'r', encoding=enc) as f:
                return f.read().strip()
        except UnicodeDecodeError:
            continue
        except Exception as e:
            logger.debug(f"extract_txt error for {path}: {e}")
            return None
    return None

def extract_text_from_odt(path: str) -> str | None:
    try:
        doc = odf.opendocument.load(path)
        paras = []
        for p in doc.getElementsByType(odf.text.P):
            text_parts = []
            for node in p.childNodes:
                if getattr(node, 'data', None):
                    text_parts.append(node.data)
            text = ''.join(text_parts).strip()
            if text:
                paras.append(text)
        return "\n\n".join(paras)
    except Exception as e:
        logger.debug(f"extract_odt failed for {path}: {e}")
        return None

def extract_text(path: str) -> str | None:
    if not os.path.exists(path):
        return None
    ext = os.path.splitext(path)[1].lower()
    if ext == '.docx':
        return extract_text_from_docx(path)
    if ext == '.pdf':
        return extract_text_from_pdf(path)
    if ext == '.txt':
        return extract_text_from_txt(path)
    if ext == '.odt':
        return extract_text_from_odt(path)
    return None
