import os
import textwrap
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
if not API_KEY:
    raise ValueError("❌ Missing GEMINI_API_KEY (or GOOGLE_API_KEY) in .env")

genai.configure(api_key=API_KEY)

# Use a current, reliable model. You can switch to "gemini-1.5-pro" for higher quality.
_MODEL_NAME = "gemini-1.5-flash"


def _cap_words(text: str, max_words: int = 200) -> str:
    words = text.split()
    return text if len(words) <= max_words else " ".join(words[:max_words]) + "…"


def _fallback_letter(job):
    title = job.get("title", "the role")
    company = job.get("company", "your company")
    return _cap_words(
        f"Dear Hiring Manager,\n\n"
        f"I’m excited to apply for the {title} role at {company}. "
        f"My background aligns closely with your needs and I’ve delivered measurable impact in similar domains. "
        f"I’d welcome the chance to discuss how I can contribute to your team.\n\n"
        f"Best regards,\nYour Name",
        200,
    )


def create_cover_letter(job: dict, profile: dict) -> str:
    """Generate a single tailored cover letter for one job."""
    resume_text = (profile or {}).get("resume_text", "")
    title = (job or {}).get("title", "Unknown Role")
    company = (job or {}).get("company", "Unknown Company")
    link = (job or {}).get("link", "")
    description = (job or {}).get("description", "")

    prompt = textwrap.dedent(
        f"""
    You are a professional career assistant. Using the resume and job info below,
    write a short, tailored cover letter (50–200 words), professional but personable.
    Emphasize relevant impact and include a brief call to action.

    === Resume ===
    {resume_text}

    === Job ===
    Title: {title}
    Company: {company}
    Link: {link}
    Description (if any): {description}

    Output: Only the cover letter (no headings, no markdown).
    """
    )

    try:
        model = genai.GenerativeModel(
            _MODEL_NAME,
            generation_config={
                "temperature": 0.4,
                "max_output_tokens": 512,
            },
        )
        resp = model.generate_content(prompt)

        text = getattr(resp, "text", "") or ""
        if not text and getattr(resp, "candidates", None):
            parts = resp.candidates[0].content.parts
            text = "".join(getattr(p, "text", "") for p in parts)

        if not text or len(text.strip()) < 50:
            return _fallback_letter(job)

        return _cap_words(text.strip(), 200)

    except Exception as e:
        print(
            f"⚠️ Gemini generation failed ({type(e).__name__}: {e}). Using fallback template."
        )
        return _fallback_letter(job)
