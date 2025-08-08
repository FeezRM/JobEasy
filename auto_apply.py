from playwright.sync_api import sync_playwright
import time


def apply_to_job(job, profile):
    print(f"Opening application for: {job['title']} at {job['company']}")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False
        )  # headless=False so you can watch it
        page = browser.new_page()

        page.goto(job["link"])
        time.sleep(3)  # wait for page to load

        # Example: Click apply button if exists
        try:
            page.click("text=Apply Now")
            time.sleep(2)
        except:
            print("Apply button not found.")
            browser.close()
            return False

        # Fill name
        try:
            page.fill('input[name="name"]', "John Doe")  # Replace with profile data
        except:
            pass

        # Fill email
        try:
            page.fill('input[name="email"]', "johndoe@example.com")
        except:
            pass

        # Upload resume
        try:
            page.set_input_files(
                'input[type="file"]', "resume.pdf"
            )  # Replace with actual file path
        except:
            pass

        # Submit if possible
        try:
            page.click('button[type="submit"]')
            print(f"Application submitted for {job['title']}")
        except:
            print("Submit button not found.")

        time.sleep(2)
        browser.close()

    return True
