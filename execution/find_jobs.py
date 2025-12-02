import os
import argparse
import gspread
from google.oauth2.service_account import Credentials
import requests
from dotenv import load_dotenv

load_dotenv()

# Scopes for Google Sheets
SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

def get_sheets_service():
    creds_file = os.getenv('GOOGLE_CREDENTIALS_PATH', 'credentials.json')
    if not os.path.exists(creds_file):
        raise FileNotFoundError(f"{creds_file} not found. Please add it to the project root.")
    
    creds = Credentials.from_service_account_file(creds_file, scopes=SCOPES)
    client = gspread.authorize(creds)
    return client

def find_jobs(query, location):
    url = "https://jsearch.p.rapidapi.com/search"
    
    querystring = {"query": f"{query} in {location}", "page": "1", "num_pages": "1"}
    
    headers = {
        "X-RapidAPI-Key": os.getenv("RAPIDAPI_KEY"),
        "X-RapidAPI-Host": "jsearch.p.rapidapi.com"
    }
    
    if not headers["X-RapidAPI-Key"]:
        raise ValueError("RAPIDAPI_KEY not found in .env")

    print(f"Searching for '{query}' in '{location}' via JSearch...")
    response = requests.get(url, headers=headers, params=querystring)
    
    if response.status_code != 200:
        print(f"Error: {response.status_code} - {response.text}")
        return []
        
    data = response.json()
    jobs = []
    
    if "data" in data:
        for item in data["data"]:
            jobs.append({
                "Company": item.get("employer_name", "Unknown"),
                "Role": item.get("job_title", "Unknown"),
                "Location": item.get("job_city", location), # Fallback to search location if city missing
                "Link": item.get("job_apply_link", item.get("job_google_link", "")),
                "Status": "New",
                "Cover Letter": ""
            })
            
    return jobs

def update_sheet(jobs, sheet_name):
    client = get_sheets_service()
    try:
        sheet = client.open(sheet_name).sheet1
    except gspread.exceptions.SpreadsheetNotFound:
        print(f"Sheet '{sheet_name}' not found. Creating it...")
        sheet = client.create(sheet_name).sheet1
        sheet.append_row(["Company", "Role", "Location", "Link", "Status", "Cover Letter"])

    # Check existing links to avoid duplicates
    try:
        existing_links = set(sheet.col_values(4)[1:]) # Assuming Link is column 4
    except:
        existing_links = set()
    
    new_rows = []
    for job in jobs:
        if job["Link"] and job["Link"] not in existing_links:
            new_rows.append([
                job["Company"],
                job["Role"],
                job["Location"],
                job["Link"],
                job["Status"],
                job["Cover Letter"]
            ])
    
    if new_rows:
        sheet.append_rows(new_rows)
        print(f"Added {len(new_rows)} new jobs to '{sheet_name}'.")
    else:
        print("No new jobs found.")

def main():
    parser = argparse.ArgumentParser(description="Find jobs and log to Google Sheets.")
    parser.add_argument("--query", required=True, help="Job search query")
    parser.add_argument("--location", required=True, help="Job location")
    parser.add_argument("--sheet", default="Job Applications", help="Google Sheet name")
    parser.add_argument("--print-only", action="store_true", help="Print jobs to console instead of saving to Sheet")
    
    args = parser.parse_args()
    
    try:
        jobs = find_jobs(args.query, args.location)
        if args.print_only:
            print(f"Found {len(jobs)} jobs:")
            for job in jobs[:10]: # Limit to 10 as requested
                print("-" * 20)
                print(f"Company: {job['Company']}")
                print(f"Role: {job['Role']}")
                print(f"Location: {job['Location']}")
                print(f"Link: {job['Link']}")
            print("-" * 20)
        elif jobs:
            update_sheet(jobs, args.sheet)
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()
