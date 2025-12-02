---
description: Run the job application workflow
---

# Job Application Workflow

This workflow automates the process of finding jobs, generating cover letters, and applying.

## Prerequisites
1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```
2.  **Google Credentials**:
    - Place `credentials.json` in the project root.
    - Ensure `token.json` is generated (handled by the script usually, or just use service account).

## Steps

### 1. Find Jobs
Search for jobs and add them to the Google Sheet.
```bash
python execution/find_jobs.py --query "Software Engineer" --location "Remote"
```

### 2. Generate Cover Letters
Generate cover letters for new jobs in the sheet.
```bash
python execution/generate_cover_letter.py
```


