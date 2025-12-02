# Directive: Find Jobs

## Goal
Search for jobs/internships based on user criteria and log them to a Google Sheet.

## Inputs
- **Search Query**: e.g., "Software Engineer Intern"
- **Location**: e.g., "San Francisco, CA" or "Remote"
- **Google Sheet Name**: Name of the sheet to update (default: "Job Applications")

## Tools
- `execution/find_jobs.py`

## Procedure
1.  **Check Inputs**: Ensure search query and location are provided.
2.  **Run Script**: Execute `python execution/find_jobs.py --query "<QUERY>" --location "<LOCATION>"`.
3.  **Verify Output**: Check that the Google Sheet has been updated with new job listings.
4.  **Handle Errors**:
    - If the script fails, check network connection and API limits.
    - If Google Sheets API fails, check `credentials.json` and `token.json`.

## Output
- Updated Google Sheet with columns: `Company`, `Role`, `Location`, `Link`, `Status`, `Cover Letter`.
