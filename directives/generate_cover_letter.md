# Directive: Generate Cover Letter

## Goal
Generate a tailored cover letter for a specific job using the user's resume.

## Inputs
- **Job Description**: Text or URL of the job posting.
- **Resume Path**: Path to the resume file (default: `Faiz Kerawala - Resume.pdf`).
- **Google Sheet Name**: Name of the sheet to update.
- **Row Index**: Row number of the job in the sheet.

## Tools
- `execution/generate_cover_letter.py` (Uses Google Gemini API)

## Procedure
1.  **Read Data**: The script will read the job description and the resume.
2.  **Generate**: Call the LLM to generate the cover letter.
3.  **Save**: Update the `Cover Letter` column in the Google Sheet for the specified row.
4.  **Review**: (Optional) User can review the generated letter in the Sheet.

## Output
- Populated `Cover Letter` cell in the Google Sheet.
