# JobEasy

JobEasy is an automated job application workflow designed to streamline your job search. It helps you find relevant job listings and generates tailored cover letters using AI.

## Features

-   **Job Search**: Finds job listings using the OpenWeb Ninja API (via RapidAPI).
-   **AI Cover Letters**: Generates personalized cover letters using Google's Gemini API based on your resume and the job description.
-   **Google Sheets Integration**: Logs all found jobs and generated cover letters into a Google Sheet for easy tracking.

## Prerequisites

-   Python 3.10+
-   A Google Cloud Project with the Sheets API enabled.
-   A RapidAPI account (subscribed to OpenWeb Ninja Job Search).
-   A Google Gemini API key.

## Installation

1.  Clone the repository:
    ```bash
    git clone https://github.com/FeezRM/JobEasy.git
    cd JobEasy
    ```

2.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

## Configuration

1.  **Environment Variables**:
    Copy `.env.example` to `.env` and fill in your keys:
    ```bash
    cp .env.example .env
    ```
    -   `RAPIDAPI_KEY`: Your OpenWeb Ninja API key.
    -   `GEMINI_API_KEY`: Your Google Gemini API key.
    -   `GOOGLE_CREDENTIALS_PATH`: Path to your Google Service Account JSON key (default: `credentials.json`).

2.  **Google Credentials**:
    Place your `credentials.json` file in the project root.

3.  **Resume**:
    Place your resume PDF in the project root and name it `Faiz Kerawala - Resume.pdf` (or update the default path in the scripts).

## Usage

### 1. Find Jobs
Search for jobs and add them to the Google Sheet:
```bash
python execution/find_jobs.py --query "Software Engineer" --location "Remote"
```
*Use `--print-only` to list jobs in the console without saving.*

### 2. Generate Cover Letters
Generate cover letters for new jobs in the sheet:
```bash
python execution/generate_cover_letter.py
```

## License

[MIT](LICENSE)
