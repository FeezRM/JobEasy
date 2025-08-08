from file_selector import select_resume_file
from resume_parser import parse_resume
from job_search import find_jobs
from cover_letter_gen import create_cover_letter

# from auto_apply import apply_to_job


def _parse_selection(inp: str, max_index: int) -> list[int]:
    if not inp.strip():
        return list(range(1, max_index + 1))
    picks = set()
    for part in inp.split(","):
        p = part.strip()
        if not p:
            continue
        if "-" in p:
            try:
                a_str, b_str = p.split("-", 1)
                a, b = int(a_str), int(b_str)
                if a > b:
                    a, b = b, a
                for x in range(a, b + 1):
                    if 1 <= x <= max_index:
                        picks.add(x)
            except ValueError:
                continue
        else:
            try:
                x = int(p)
                if 1 <= x <= max_index:
                    picks.add(x)
            except ValueError:
                continue
    return sorted(picks)


def main():
    print("=== AI Job Application Agent ===")

    resume_path = select_resume_file()
    if not resume_path:
        print("No file selected. Exiting.")
        return

    profile = parse_resume(resume_path)

    keyword = input("Job keyword (e.g., 'software engineer'): ").strip()

    # Explicit city + country prompts (remote handled via work_mode)
    city = input("City (e.g., 'Toronto') or leave blank if remote: ").strip()
    country_hint = input("Country (e.g., 'Canada', 'US'): ").strip() or "Canada"

    work_mode = (
        input(
            "Work mode? ('remote' | 'hybrid' | 'onsite' | 'any') [default any]: "
        ).strip()
        or "any"
    )
    job_type = (
        input(
            "Job type? ('full-time' | 'part-time' | 'contract' | 'internship' | 'temporary' | 'any') [default any]: "
        ).strip()
        or "any"
    )

    job_source = (
        input(
            "Job source? ('any' | 'linkedin-only' | 'prefer-linkedin') [default any]: "
        ).strip()
        or "any"
    )
    date_posted = (
        input(
            "Date range? ('day' | 'week' | 'month' | 'all') [default month]: "
        ).strip()
        or "month"
    )

    limit_in = input("How many results do you want? [default 25]: ").strip()
    try:
        limit = int(limit_in) if limit_in else 25
    except ValueError:
        limit = 25

    radius_in = input(
        "Radius in km around the city (default 25; ignored if remote): "
    ).strip()
    try:
        radius_km = int(radius_in) if radius_in else 25
    except ValueError:
        radius_km = 25

    # If user picked remote work mode, pass 'remote' as location; else pass the city
    location_arg = "remote" if work_mode.lower() == "remote" else city or ""

    jobs = find_jobs(
        keyword=keyword,
        location_city_or_remote=location_arg,
        country_hint=country_hint,
        work_mode=work_mode,
        radius_km=radius_km,
        limit=limit,
        job_type=job_type,
        job_source=job_source,
        max_pages=5,
        date_posted=date_posted,
    )

    if not jobs:
        print("No jobs found for your filters.")
        return

    print(f"\nJobs found ({len(jobs)}):")
    for idx, j in enumerate(jobs, start=1):
        extra = []
        if j.get("publisher"):
            extra.append(j["publisher"])
        if j.get("employment_type"):
            extra.append(j["employment_type"])
        meta = f" ({', '.join(extra)})" if extra else ""
        print(
            f"{idx}. {j.get('title','Untitled')} — {j.get('company','Unknown')}{meta}"
        )

    sel_raw = input(
        "\nSelect jobs by number (e.g., '1,3,5-7') or press Enter for all: "
    ).strip()
    picks = _parse_selection(sel_raw, len(jobs))
    if not picks:
        print("No valid selections. Exiting.")
        return

    print("\nGenerating cover letters for selected jobs...\n")
    for i in picks:
        job = jobs[i - 1]
        cover_letter = create_cover_letter(job, profile)
        print(
            f"--- [{i}] {job.get('title','Untitled')} at {job.get('company','Unknown')} ---"
        )
        print(f"Link: {job.get('link','')}")
        print("Cover Letter:\n", cover_letter)
        print("-" * 40)

        choice = input("Apply automatically? (y/n): ").strip().lower()
        if choice == "y":
            # apply_to_job(job, profile)
            pass


if __name__ == "__main__":
    main()
