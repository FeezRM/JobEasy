import os
import argparse
import gspread
from google.oauth2.service_account import Credentials
import PyPDF2
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

def get_sheets_service():
    creds_file = os.getenv('GOOGLE_CREDENTIALS_PATH', 'credentials.json')
    if not os.path.exists(creds_file):
        raise FileNotFoundError(f"{creds_file} not found.")
    creds = Credentials.from_service_account_file(creds_file, scopes=SCOPES)
    return gspread.authorize(creds)

def read_resume(pdf_path):
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"Resume not found at {pdf_path}")
    
    text = ""
    with open(pdf_path, 'rb') as f:
        reader = PyPDF2.PdfReader(f)
        for page in reader.pages:
            text += page.extract_text()
    return text

def generate_letter_content(resume_text, job_role, company):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in .env")
        
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-1.5-flash')
    
    prompt = f"""
    You are a professional career coach. Write a cover letter for the position of {job_role} at {company}.
    
    Here is the candidate's resume text:
    {resume_text}
    
    Keep it professional, concise (under 300 words), and tailored to the role.
    """
    
    response = model.generate_content(prompt)
    return response.text.strip()

def main():
    parser = argparse.ArgumentParser(description="Generate cover letters.")
    parser.add_argument("--resume", default="Faiz Kerawala - Resume.pdf", help="Path to resume PDF")
    parser.add_argument("--sheet", default="Job Applications", help="Google Sheet name")
    
    args = parser.parse_args()
    
    client = get_sheets_service()
    try:
        sheet = client.open(args.sheet).sheet1
    except gspread.exceptions.SpreadsheetNotFound:
        print(f"Sheet '{args.sheet}' not found.")
        return

    records = sheet.get_all_records()
    resume_text = read_resume(args.resume)
    
    for i, row in enumerate(records):
        # Row index in sheet is i + 2 (header is 1, 0-indexed list)
        row_idx = i + 2
        
        if not row.get("Cover Letter") and row.get("Status") != "Applied":
            print(f"Generating letter for {row['Role']} at {row['Company']}...")
            try:
                letter = generate_letter_content(resume_text, row['Role'], row['Company'])
                # Update cell (Column F is 6)
                sheet.update_cell(row_idx, 6, letter)
                print(f"Updated row {row_idx}.")
            except Exception as e:
                print(f"Failed to generate letter for row {row_idx}: {e}")

if __name__ == "__main__":
    main()
