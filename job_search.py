import os, re, requests
from urllib.parse import urlencode
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_exponential

load_dotenv()

ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID")
ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY")

RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY")
JSEARCH_HOST = os.getenv("JSEARCH_HOST", "jsearch.p.rapidapi.com")

SERPAPI_KEY = os.getenv("SERPAPI_KEY")  # optional LI boost

COUNTRY_MAP = {
    "remote": "us",
    "us": "us",
    "usa": "us",
    "united states": "us",
    "canada": "ca",
    "ca": "ca",
    "uk": "gb",
    "united kingdom": "gb",
    "great britain": "gb",
    "australia": "au",
    "au": "au",
    "germany": "de",
    "de": "de",
    "france": "fr",
    "fr": "fr",
}


def _country_code(s: str) -> str:
    if not s:
        return "us"
    return COUNTRY_MAP.get(s.strip().lower(), "us")


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip())


def _looks_remote(job) -> bool:
    t = " ".join(
        [job.get("title", ""), job.get("description", ""), job.get("location", "")]
    ).lower()
    return any(k in t for k in ["remote", "work from home", "wfh", "anywhere"])


def _dedupe(jobs):
    seen, out = set(), []
    for j in jobs:
        key = (
            _norm(j.get("title", "")).lower(),
            _norm(j.get("company", "")).lower(),
            j.get("link", ""),
        )
        if key in seen:
            continue
        seen.add(key)
        out.append(j)
    return out


# ---------- Job type filter ----------
_JOBTYPE_KEYWORDS = {
    "full-time": ["full time", "full-time", "permanent", "ft"],
    "part-time": ["part time", "part-time", "pt"],
    "contract": ["contract", "fixed-term", "temporary contract", "freelance"],
    "internship": [
        "intern",
        "internship",
        "co-op",
        "co op",
        "student",
        "new grad",
        "summer intern",
        "winter intern",
        "fall intern",
        "spring intern",
        "placement",
    ],
    "temporary": ["temporary", "seasonal", "seasonal hire"],
}


def _match_job_type(job: dict, desired: str) -> bool:
    if not desired or desired == "any":
        return True
    desired = desired.lower()
    explicit = (job.get("employment_type") or job.get("type") or "").lower()
    if explicit:
        if desired in explicit:
            return True
        if desired == "full-time" and (
            "full time" in explicit or "permanent" in explicit
        ):
            return True
        if desired == "part-time" and "part time" in explicit:
            return True
        if desired == "internship" and (
            "intern" in explicit or "internship" in explicit
        ):
            return True
    hay = (job.get("title", "") + " " + job.get("description", "")).lower()
    return any(kw in hay for kw in _JOBTYPE_KEYWORDS.get(desired, []))


# ---------- Query expansion ----------
def _expand_queries(keyword: str, job_type: str):
    keyword = keyword.strip()
    jt = (job_type or "any").lower()
    if jt == "internship":
        variants = [
            f"{keyword} intern",
            f"{keyword} internship",
            f"{keyword} co-op",
            f"{keyword} student",
            f"{keyword} new grad",
            f"{keyword} summer intern",
            f"{keyword} fall intern",
            f"{keyword} winter intern",
            f"{keyword} spring intern",
        ]
        # also include base keyword in case employer omits the word 'intern'
        return [f"{keyword} internship"] + variants + [keyword]
    elif jt == "part-time":
        return [f"{keyword} part-time", f"{keyword} part time", keyword]
    elif jt == "contract":
        return [f"{keyword} contract", f"{keyword} fixed-term", keyword]
    elif jt == "temporary":
        return [f"{keyword} temporary", f"{keyword} seasonal", keyword]
    elif jt == "full-time":
        return [f"{keyword} full-time", f"{keyword} full time", keyword]
    return [keyword]


# ---------- Adzuna ----------
@retry(stop=stop_after_attempt(3), wait=wait_exponential(1, 1, 6))
def _adzuna_request(country: str, page: int, params: dict):
    if not ADZUNA_APP_ID or not ADZUNA_APP_KEY:
        raise RuntimeError("Missing ADZUNA_APP_ID/KEY in .env")
    base = f"https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"
    q = {
        "app_id": ADZUNA_APP_ID,
        "app_key": ADZUNA_APP_KEY,
        "results_per_page": params.pop("results_per_page", 50),
        "content-type": "application/json",
    }
    q.update(params)
    r = requests.get(f"{base}?{urlencode(q)}", timeout=15)
    r.raise_for_status()
    return r.json()


def _adzuna_find(
    keyword: str,
    city_or_region: str,
    country: str,
    remote_only: bool,
    limit: int,
    date_posted: str,
    pages: int,
):
    results = []
    page = 1
    what = keyword if not remote_only else f"{keyword} remote"
    params = {
        "what": what,
        "where": city_or_region or "",
        "results_per_page": min(max(limit, 1), 50),
        "sort_by": "date",
        "max_days_old": {"day": 1, "week": 7, "month": 31}.get(date_posted, 21),
    }
    while len(results) < limit and page <= pages:
        data = _adzuna_request(country, page, params)
        for item in data.get("results", []):
            employment_type = (
                item.get("contract_time") or item.get("contract_type") or ""
            )
            job = {
                "title": item.get("title") or "Untitled",
                "company": (item.get("company") or {}).get("display_name") or "Unknown",
                "link": item.get("redirect_url") or "",
                "location": (item.get("location") or {}).get("display_name") or "",
                "salary": None,
                "description": item.get("description") or "",
                "source": "adzuna",
                "employment_type": employment_type,
                "publisher": "Adzuna",
            }
            if remote_only and not _looks_remote(job):
                continue
            results.append(job)
            if len(results) >= limit:
                break
        page += 1
    return results[:limit]


# ---------- JSearch ----------
def _jsearch_headers():
    if not RAPIDAPI_KEY:
        raise RuntimeError("Missing RAPIDAPI_KEY in .env for JSearch")
    return {"x-rapidapi-key": RAPIDAPI_KEY, "x-rapidapi-host": JSEARCH_HOST}


@retry(stop=stop_after_attempt(3), wait=wait_exponential(1, 1, 6))
def _jsearch_request(params: dict):
    r = requests.get(
        f"https://{JSEARCH_HOST}/search",
        headers=_jsearch_headers(),
        params=params,
        timeout=20,
    )
    r.raise_for_status()
    return r.json()


def _jsearch_find(
    keywords: list,
    city_or_region: str,
    country: str,
    remote_only: bool,
    radius_km: int,
    limit: int,
    date_posted: str,
    max_pages: int,
    job_source: str,
):
    results = []
    per_page = min(50, max(25, limit))
    for q in keywords:
        for page in range(1, max_pages + 1):
            params = {
                "query": q,
                "page": str(page),
                "num_pages": "1",
                "date_posted": date_posted,
                "country": country,
                "remote_jobs_only": "true" if remote_only else "false",
                "page_size": str(per_page),
            }
            if city_or_region:
                params["city"] = city_or_region
                if radius_km:
                    params["radius"] = str(radius_km)
            data = _jsearch_request(params)
            for item in data.get("data", []):
                publisher = (item.get("job_publisher") or "").strip()
                if job_source == "linkedin-only" and publisher.lower() != "linkedin":
                    continue
                job = {
                    "title": item.get("job_title") or "Untitled",
                    "company": item.get("employer_name") or "Unknown",
                    "link": item.get("job_apply_link") or item.get("job_id") or "",
                    "location": item.get("job_city") or item.get("job_country") or "",
                    "salary": item.get("job_salary_currency")
                    and f"{item.get('job_min_salary','')}–{item.get('job_max_salary','')} {item.get('job_salary_currency')}"
                    or None,
                    "description": item.get("job_description") or "",
                    "source": "jsearch",
                    "employment_type": item.get("job_employment_type", "") or "",
                    "publisher": publisher or "JSearch",
                }
                if remote_only and not _looks_remote(job):
                    continue
                results.append(job)
                if len(results) >= limit:
                    break
            if len(results) >= limit:
                break
        if len(results) >= limit:
            break
    if job_source == "prefer-linkedin":
        results.sort(
            key=lambda j: 0 if (j.get("publisher", "").lower() == "linkedin") else 1
        )
    return results[:limit]


# ---------- SerpAPI LinkedIn (optional) ----------
def _serpapi_linkedin_find(keyword: str, location: str, limit: int):
    if not SERPAPI_KEY:
        return []
    out = []
    start = 0
    while len(out) < limit and start < 100:
        params = {
            "engine": "google_jobs",
            "q": f"site:linkedin.com/jobs {keyword}",
            "location": location or "",
            "api_key": SERPAPI_KEY,
            "start": start,
        }
        r = requests.get("https://serpapi.com/search", params=params, timeout=20)
        if r.status_code != 200:
            break
        data = r.json()
        for item in data.get("jobs_results", []):
            job = {
                "title": item.get("title") or "Untitled",
                "company": item.get("company_name") or "Unknown",
                "link": item.get("apply_link") or item.get("job_id") or "",
                "location": item.get("location") or "",
                "salary": item.get("detected_extensions", {}).get("salary", None),
                "description": item.get("description") or "",
                "source": "serpapi",
                "employment_type": "",
                "publisher": "LinkedIn (SerpAPI)",
            }
            out.append(job)
            if len(out) >= limit:
                break
        if not data.get("jobs_results"):
            break
        start += 10
    return out[:limit]


# ---------- Public API ----------
def find_jobs(
    keyword: str,
    location_city_or_remote: str,
    country_hint: str = "",
    work_mode: str = "any",
    radius_km: int = 25,
    limit: int = 25,
    job_type: str = "any",
    job_source: str = "any",  # 'any' | 'linkedin-only' | 'prefer-linkedin'
    max_pages: int = 5,  # paginate JSearch/Adzuna
    date_posted: str = "month",  # 'day' | 'week' | 'month' | 'all'
):
    # Build expanded queries for recall
    queries = _expand_queries(keyword, job_type)

    remote_only = (
        work_mode.lower() == "remote"
        or location_city_or_remote.strip().lower() == "remote"
    )
    city = "" if remote_only else location_city_or_remote.strip()
    country = _country_code(country_hint)

    results = []

    # 1) JSearch with expanded queries
    try:
        js = _jsearch_find(
            queries,
            city,
            country.upper(),
            remote_only,
            radius_km,
            limit,
            date_posted,
            max_pages,
            job_source,
        )
        results.extend(js)
    except Exception as e:
        print(f"⚠️ JSearch failed: {e}")

    # 2) If still short and not linkedin-only, add Adzuna (also with expanded queries; take the first query only for Adzuna to avoid rate limits)
    if len(results) < limit and job_source != "linkedin-only":
        try:
            remaining = limit - len(results)
            # Use the most specific query if internship; else base keyword
            adz_kw = queries[0] if job_type == "internship" else keyword
            adz = _adzuna_find(
                adz_kw, city, country, remote_only, remaining, date_posted, max_pages
            )
            results.extend(adz)
        except Exception as e:
            print(f"⚠️ Adzuna failed: {e}")

    # 3) Optional SerpAPI LinkedIn if still short
    if (
        len(results) < limit
        and job_source in ("any", "linkedin-only", "prefer-linkedin")
        and SERPAPI_KEY
    ):
        try:
            remaining = limit - len(results)
            serp = _serpapi_linkedin_find(keyword, city or country, remaining)
            results.extend(serp)
        except Exception as e:
            print(f"⚠️ SerpAPI LinkedIn failed: {e}")

    merged = _dedupe(results)

    # Work mode filter
    wm = work_mode.lower()
    if wm == "onsite":
        merged = [j for j in merged if not _looks_remote(j)]
    elif wm == "remote":
        merged = [j for j in merged if _looks_remote(j)]

    # Job type filter
    merged = [j for j in merged if _match_job_type(j, (job_type or "any").lower())]

    # If still very low results and not remote, widen date+radius automatically
    if len(merged) < max(5, limit // 3) and not remote_only:
        try:
            wider_date = "all" if date_posted in ("day", "week") else "all"
            wider_radius = max(50, radius_km * 2)
            js_more = _jsearch_find(
                queries,
                city,
                country.upper(),
                remote_only,
                wider_radius,
                limit,
                wider_date,
                max_pages,
                job_source,
            )
            merged = _dedupe(merged + js_more)
        except Exception:
            pass

    return merged[:limit]
