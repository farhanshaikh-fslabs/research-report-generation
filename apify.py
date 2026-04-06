"""
Apify LinkedIn Data Fetcher & Report Generator
Fetches LinkedIn profile and company data via Apify, then generates reports.

Usage:
    python apify.py --company "https://www.linkedin.com/company/fission-labs/" --profiles "https://www.linkedin.com/in/anjaneyalu-t-83615661/"
    python apify.py --company "https://www.linkedin.com/company/fission-labs/" --profiles "url1" "url2"
    python apify.py --skip-fetch  # Use existing JSON files, skip Apify fetch
"""

from apify_client import ApifyClient
from dotenv import load_dotenv
import json
import os
import sys
import argparse
from pathlib import Path
from datetime import datetime

load_dotenv()


def _get_apify_client() -> ApifyClient:
    """Get an authenticated Apify client."""
    token = os.getenv("APIFY_API_TOKEN")
    if not token:
        print("Error: APIFY_API_TOKEN not set in environment. Check your .env file.")
        sys.exit(1)
    return ApifyClient(token)


def fetch_profiles(profile_urls: list, output_dir: str = "outputs") -> str:
    """
    Fetch LinkedIn profile data from Apify.

    Args:
        profile_urls: List of LinkedIn profile URLs
        output_dir: Base output directory

    Returns:
        Path to saved profiles JSON file, or None on failure
    """
    if not profile_urls:
        return None

    client = _get_apify_client()
    json_dir = Path(output_dir) / "json"
    json_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    print(f"\nFetching {len(profile_urls)} LinkedIn profile(s)...")
    try:
        run = client.actor("dev_fusion/linkedin-profile-scraper").call(
            run_input={"profileUrls": profile_urls}
        )
        data = list(client.dataset(run["defaultDatasetId"]).iterate_items())
        path = str(json_dir / f"linkedin_profiles_{timestamp}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        print(f"  [OK] Saved {len(data)} profile(s) to: {path}")
        return path
    except Exception as e:
        print(f"  [ERROR] Failed to fetch profiles: {e}")
        return None


def fetch_company(company_urls: list, output_dir: str = "outputs") -> str:
    """
    Fetch LinkedIn company data from Apify.

    Args:
        company_urls: List of LinkedIn company URLs
        output_dir: Base output directory

    Returns:
        Path to saved companies JSON file, or None on failure
    """
    if not company_urls:
        return None

    client = _get_apify_client()
    json_dir = Path(output_dir) / "json"
    json_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    print(f"\nFetching {len(company_urls)} LinkedIn company page(s)...")
    try:
        run = client.actor("harvestapi/linkedin-company").call(
            run_input={"companies": company_urls}
        )
        data = list(client.dataset(run["defaultDatasetId"]).iterate_items())
        path = str(json_dir / f"linkedin_companies_{timestamp}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        print(f"  [OK] Saved {len(data)} company page(s) to: {path}")
        return path
    except Exception as e:
        print(f"  [ERROR] Failed to fetch company data: {e}")
        return None


def run_report_generation(profiles_json: str, companies_json: str = None, output_dir: str = "outputs", enable_ai: bool = True):
    """
    Run the report generation pipeline.
    
    Args:
        profiles_json: Path to LinkedIn profiles JSON
        companies_json: Path to LinkedIn companies JSON (optional, for enrichment)
        output_dir: Base output directory
        enable_ai: Whether to enable AI content generation
    """
    from generate_report import ReportGenerator
    from core.data_mapper import LinkedInDataMapper
    
    # If companies JSON provided, copy it to root for enrichment lookup
    if companies_json and Path(companies_json).exists():
        # Monkey-patch the default path used by enrich_company_data
        import core.data_mapper as dm
        original_enrich = dm.LinkedInDataMapper.enrich_company_data
        
        def patched_enrich(company, companies_json_path=companies_json, case_studies_json_path="case_studies.json"):
            return original_enrich(company, companies_json_path, case_studies_json_path)
        
        dm.LinkedInDataMapper.enrich_company_data = staticmethod(patched_enrich)
    
    # Load Bedrock agent
    bedrock_agent = None
    try:
        from core.config import bedrock_agent as cfg_agent
        bedrock_agent = cfg_agent
        print("[OK] Bedrock agent loaded")
    except Exception as e:
        print(f"Note: Bedrock agent not available ({e}). Using template mode.")
    
    generator = ReportGenerator(
        bedrock_agent=bedrock_agent,
        enable_ai=enable_ai
    )
    
    docx_files, json_files = generator.generate_reports_from_file(profiles_json, output_dir=output_dir)
    
    return docx_files, json_files


def main():
    parser = argparse.ArgumentParser(
        description="Fetch LinkedIn data and generate sales reports",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Fetch data and generate report
  python apify.py --company "https://www.linkedin.com/company/fission-labs/" --profiles "https://www.linkedin.com/in/anjaneyalu-t-83615661/"

  # Fetch with multiple profiles
  python apify.py --company "https://www.linkedin.com/company/fission-labs/" --profiles "url1" "url2" "url3"

  # Skip fetching, use existing JSON files
  python apify.py --skip-fetch --profiles-json linkedin_profiles_aj.json --companies-json linkedin_companies.json

  # Only fetch data, don't generate report
  python apify.py --company "https://www.linkedin.com/company/fission-labs/" --profiles "url1" --fetch-only

  # Disable AI generation
  python apify.py --skip-fetch --profiles-json linkedin_profiles_aj.json --no-ai
        """
    )
    
    parser.add_argument("--company", type=str, help="LinkedIn company URL to scrape")
    parser.add_argument("--profiles", nargs="+", help="LinkedIn profile URL(s) to scrape")
    parser.add_argument("--output-dir", type=str, default="outputs", help="Output directory (default: outputs)")
    parser.add_argument("--skip-fetch", action="store_true", help="Skip Apify fetch, use existing JSON files")
    parser.add_argument("--fetch-only", action="store_true", help="Only fetch data, don't generate reports")
    parser.add_argument("--profiles-json", type=str, help="Path to existing profiles JSON (with --skip-fetch)")
    parser.add_argument("--companies-json", type=str, help="Path to existing companies JSON (with --skip-fetch)")
    parser.add_argument("--no-ai", action="store_true", help="Disable AI content generation")
    
    args = parser.parse_args()
    
    profiles_json = None
    companies_json = None
    
    if args.skip_fetch:
        # Use existing files
        profiles_json = args.profiles_json or "linkedin_profiles_aj.json"
        companies_json = args.companies_json or "linkedin_companies.json"
        
        if not Path(profiles_json).exists():
            print(f"Error: Profiles JSON not found: {profiles_json}")
            sys.exit(1)
        
        print(f"Using existing profiles: {profiles_json}")
        if Path(companies_json).exists():
            print(f"Using existing companies: {companies_json}")
        else:
            print(f"Warning: Companies JSON not found: {companies_json}")
            companies_json = None
    else:
        # Validate inputs
        if not args.profiles:
            print("Error: --profiles is required (or use --skip-fetch with --profiles-json)")
            parser.print_help()
            sys.exit(1)
        
        company_urls = [args.company] if args.company else []
        profile_urls = args.profiles
        
        print("=" * 60)
        print("LinkedIn Data Fetch")
        print("=" * 60)
        print(f"Company URLs: {len(company_urls)}")
        print(f"Profile URLs: {len(profile_urls)}")
        
        profiles_json = fetch_profiles(profile_urls, args.output_dir)
        companies_json = fetch_company(company_urls, args.output_dir)
        
        if not profiles_json:
            print("Error: No profile data fetched. Cannot generate report.")
            sys.exit(1)
    
    if args.fetch_only:
        print("\nFetch complete. Skipping report generation (--fetch-only).")
        return
    
    # Generate reports
    print("\n" + "=" * 60)
    print("Report Generation")
    print("=" * 60)
    
    run_report_generation(
        profiles_json=profiles_json,
        companies_json=companies_json,
        output_dir=args.output_dir,
        enable_ai=not args.no_ai
    )


if __name__ == "__main__":
    main()
