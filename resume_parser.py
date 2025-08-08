import os
import json
from docx import Document
import PyPDF2

def parse_docx(path):
    doc = Document(path)
    return "\n".join([p.text for p in doc.paragraphs])

def parse_pdf(path):
    with open(path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        return "\n".join([page.extract_text() for page in reader.pages])

def parse_resume(file_path):
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".docx":
        text = parse_docx(file_path)
    elif ext == ".pdf":
        text = parse_pdf(file_path)
    else:
        raise ValueError("Unsupported file format. Use DOCX or PDF.")

    profile = {
        "resume_text": text,
        "skills": [],  # AI will extract later
        "experience": [],
        "preferences": {}
    }

    with open("user_profile.json", "w") as f:
        json.dump(profile, f, indent=2)

    return profile