import os
import re
from docx import Document
import pdfplumber
from PyPDF2 import PdfReader


def read_file(file_path):
    """Извлекает текст из .txt, .docx или .pdf"""
    ext = os.path.splitext(file_path)[1].lower()
    text = ""
    try:
        if ext == ".txt":
            with open(file_path, "r", encoding="utf-8") as f:
                text = f.read()
        elif ext == ".docx":
            doc = Document(file_path)
            text = "\n".join([para.text for para in doc.paragraphs])
        elif ext == ".pdf":
            # Пробуем pdfplumber (лучше качество)
            try:
                with pdfplumber.open(file_path) as pdf:
                    pages = [page.extract_text() for page in pdf.pages if page.extract_text()]
                    text = "\n".join(pages)
            except:
                # Фолбэк на PyPDF2
                reader = PdfReader(file_path)
                text = "\n".join([page.extract_text() for page in reader.pages])
        else:
            return None, f"Неподдерживаемый формат: {ext}"

        text = re.sub(r'\s+', ' ', text).strip()
        if not text:
            return None, "Файл пуст после очистки."
        if len(text) < 100:
            return None, "Текст слишком короткий для анализа (менее 100 символов)."
        return text, None
    except Exception as e:
        return None, f"Ошибка чтения: {str(e)}"