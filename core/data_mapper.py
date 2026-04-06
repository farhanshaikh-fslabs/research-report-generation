"""
Phase 1: Data Mapper
Normalizes Apify JSON structure to report-ready data structure
Maps LinkedIn profile/company data to 22 captured fields
Loads company data from linkedin_companies.json and case studies from case_studies.json to prevent hallucinations
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict, field
from datetime import datetime
import json
from pathlib import Path


@dataclass
class CompanyData:
    """Company-level fields (1-18 from fields_to_capture.md)"""
    # Field 1-2
    name: str = ""
    linkedin_url: str = ""
    
    # Field 3-7
    industry: str = ""
    organization: str = ""
    website: str = ""
    headquarters: str = ""
    company_size: str = ""
    
    # Field 8-12
    revenue: str = ""
    year_founded: str = ""
    global_presence: str = ""
    recent_funding: str = ""
    recent_highlights: str = ""
    
    # Field 13-18
    rankings_recognition: str = ""
    services_platform: str = ""
    technologies_used: str = ""
    ai_services: str = ""
    technical_challenges: str = ""
    flotorch_fit: str = ""  # AI-generated
    company_use_cases: str = ""  # AI-generated: company-level FloTorch use cases
    
    # Additional fields from linkedin_companies.json
    tagline: str = ""
    description: str = ""
    phone: str = ""
    employee_count: str = ""
    follower_count: str = ""
    locations: List[Dict[str, Any]] = field(default_factory=list, repr=False)
    specialities: List[str] = field(default_factory=list, repr=False)
    industries_list: List[str] = field(default_factory=list, repr=False)
    top_skills: List[str] = field(default_factory=list, repr=False)
    top_schools: List[str] = field(default_factory=list, repr=False)
    service_categories: List[str] = field(default_factory=list, repr=False)
    
    # Additional verified data from JSON files (prevents hallucinations)
    verified_company_data: Optional[Dict[str, Any]] = field(default=None, repr=False)
    relevant_case_studies: List[Dict[str, Any]] = field(default_factory=list, repr=False)


@dataclass
class LeaderData:
    """Leader-level fields (19-22 from fields_to_capture.md)"""
    # Field 19 (Personal Details)
    name: str = ""
    role: str = ""
    linkedin_url: str = ""
    about: str = ""
    
    # Field 20 (Experience & Education)
    experiences: List[Dict[str, str]] = None
    education: List[Dict[str, str]] = None
    skills: List[str] = None
    key_achievements: str = ""
    
    # Field 21-22 (Strategic - AI-generated)
    flotorch_use_cases: str = ""
    how_flotorch_helps: str = ""
    leader_challenges: str = ""  # AI-generated: key challenges for the leader
    
    def __post_init__(self):
        if self.experiences is None:
            self.experiences = []
        if self.education is None:
            self.education = []
        if self.skills is None:
            self.skills = []


@dataclass
class ReportData:
    """Complete report structure"""
    company: CompanyData
    leaders: List[LeaderData]
    generated_date: str


class LinkedInDataMapper:
    """Maps Apify LinkedIn JSON to report data structure"""
    
    @staticmethod
    def extract_company_data(profile: Dict[str, Any]) -> CompanyData:
        """Extract company information from LinkedIn profile"""
        company = CompanyData()
        
        # Direct mappings from profile object
        company.name = profile.get("companyName", "")
        company.linkedin_url = profile.get("companyLinkedin", "")
        company.industry = profile.get("companyIndustry", "")
        company.website = profile.get("companyWebsite", "")
        company.company_size = profile.get("companySize", "")
        company.year_founded = str(profile.get("companyFoundedIn", "")) if profile.get("companyFoundedIn") else ""
        company.organization = profile.get("organization", "")  # Org type
        company.headquarters = profile.get("jobLocation", "").split(",")[0] if profile.get("jobLocation") else ""
        
        # Fields that need manual input or AI generation (marked as empty for now)
        company.revenue = ""  # Would need external API
        company.global_presence = ""  # Would need external API
        company.recent_funding = ""  # Would need external API
        company.recent_highlights = ""  # Would need external API
        company.rankings_recognition = ""  # Would need external API
        company.services_platform = ""  # Would need external API
        company.technologies_used = ""  # Would need external API
        company.ai_services = ""  # Would need external API
        company.technical_challenges = ""  # AI-generated
        company.flotorch_fit = ""  # AI-generated
        
        return company
    
    @staticmethod
    def extract_leader_data(profile: Dict[str, Any]) -> LeaderData:
        """Extract leader information from LinkedIn profile"""
        leader = LeaderData()
        
        # Personal details
        leader.name = profile.get("fullName", "")
        leader.role = profile.get("jobTitle", "")
        leader.linkedin_url = profile.get("linkedinUrl", "")
        leader.about = profile.get("about", "")
        
        # Experience
        experiences = profile.get("experiences", [])
        for exp in experiences:
            exp_entry = {
                "role": exp.get("title", ""),
                "company": exp.get("companyName", ""),
                "duration": LinkedInDataMapper._format_duration(
                    exp.get("jobStartedOn", ""),
                    exp.get("jobEndedOn", "")
                ),
                "location": exp.get("jobLocation", ""),
                "highlights": exp.get("jobDescription", "")
            }
            leader.experiences.append(exp_entry)
        
        # Education
        educations = profile.get("educations", [])
        for edu in educations:
            edu_entry = {
                "school": edu.get("title", ""),
                "degree": edu.get("subtitle", ""),
                "field": "",  # Not directly available
                "period": LinkedInDataMapper._format_period(
                    edu.get("period", {})
                )
            }
            leader.education.append(edu_entry)
        
        # Skills
        skills = profile.get("skills", [])
        leader.skills = [skill.get("title", "") for skill in skills]
        
        # Key achievements (extract from about or recommendations)
        recommendations = profile.get("recommendationsReceived", [])
        if recommendations:
            leader.key_achievements = "; ".join([
                r.get("description", "")[:100] for r in recommendations[:2]
            ])
        
        # Fields to be AI-generated
        leader.flotorch_use_cases = ""
        leader.how_flotorch_helps = ""
        
        return leader
    
    @staticmethod
    def _format_duration(start: str, end: str) -> str:
        """Format employment duration"""
        if not start:
            return ""
        months = {"1": "Jan", "2": "Feb", "3": "Mar", "4": "Apr", "5": "May", "6": "Jun",
                  "7": "Jul", "8": "Aug", "9": "Sep", "10": "Oct", "11": "Nov", "12": "Dec"}
        
        # Expected format: "month-year" e.g. "5-2025"
        parts = start.split("-")
        if len(parts) == 2:
            month_num, year = parts
            start_str = f"{months.get(month_num, month_num)} {year}"
        else:
            start_str = start
        
        if end:
            parts = end.split("-")
            if len(parts) == 2:
                month_num, year = parts
                end_str = f"{months.get(month_num, month_num)} {year}"
            else:
                end_str = end
            return f"{start_str} - {end_str}"
        else:
            return f"{start_str} - Present"
    
    @staticmethod
    def _format_period(period: Dict) -> str:
        """Format education period"""
        if not period:
            return ""
        start_year = period.get("startedOn", {}).get("year", "")
        end_year = period.get("endedOn", {}).get("year", "")
        
        if start_year and end_year:
            return f"{start_year} - {end_year}"
        elif start_year:
            return f"{start_year} - Present"
        return ""
    
    @staticmethod
    def group_profiles_by_company(profiles: List[Dict[str, Any]]) -> Dict[str, List[Dict]]:
        """Group multiple profiles by company"""
        grouped = {}
        for profile in profiles:
            company_name = profile.get("companyName", "Unknown")
            if company_name not in grouped:
                grouped[company_name] = []
            grouped[company_name].append(profile)
        return grouped
    
    @staticmethod
    def create_report_data(company_profile: Dict[str, Any], 
                          leader_profiles: List[Dict[str, Any]]) -> ReportData:
        """Create complete report data from Apify JSON"""
        company = LinkedInDataMapper.extract_company_data(company_profile)
        leaders = [LinkedInDataMapper.extract_leader_data(profile) for profile in leader_profiles]
        
        # Enrich company data with verified information from JSON files
        LinkedInDataMapper.enrich_company_data(company)
        
        report = ReportData(
            company=company,
            leaders=leaders,
            generated_date=datetime.now().strftime("%B %d, %Y")
        )
        return report
    
    @staticmethod
    def load_companies_json(filepath: str = "linkedin_companies.json") -> List[Dict[str, Any]]:
        """Load company data from linkedin_companies.json"""
        try:
            path = Path(filepath)
            if not path.exists():
                # Try in parent directory
                path = Path(__file__).parent.parent / filepath
            
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            print(f"Warning: Could not load companies JSON: {e}")
            return []
    
    @staticmethod
    def load_case_studies_json(filepath: str = "case_studies.json") -> List[Dict[str, Any]]:
        """Load case studies from case_studies.json"""
        try:
            path = Path(filepath)
            if not path.exists():
                # Try in parent directory
                path = Path(__file__).parent.parent / filepath
            
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            print(f"Warning: Could not load case studies JSON: {e}")
            return []
    
    @staticmethod
    def match_company(company_name: str, companies_data: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Find matching company in companies JSON by name (case-insensitive)"""
        company_name_lower = company_name.lower().strip()
        
        for company in companies_data:
            company_title = company.get("name", "").lower().strip()
            if company_title == company_name_lower:
                return company
        
        # If exact match not found, try partial matching
        for company in companies_data:
            company_title = company.get("name", "").lower()
            if company_name_lower in company_title or company_title in company_name_lower:
                return company
        
        return None
    
    @staticmethod
    def find_relevant_case_studies(company_data: CompanyData, 
                                   case_studies: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Find case studies relevant to this company based on industry/services"""
        relevant = []
        
        company_name_lower = company_data.name.lower()
        industry_lower = company_data.industry.lower()
        services_lower = company_data.services_platform.lower()
        
        for case_study in case_studies:
            case_name = case_study.get("Case Study Name", "").lower()
            problem = case_study.get("Problem Statement", "").lower()
            solution = case_study.get("Solution", "").lower()
            services = case_study.get("Key Services", "").lower()
            
            # Check for company name match (exact case study about this company)
            if company_name_lower in case_name or company_name_lower in problem:
                relevant.append(case_study)
            # Check for industry/service relevance
            elif (industry_lower in problem or industry_lower in solution or 
                  services_lower in problem or services_lower in solution):
                relevant.append(case_study)
        
        return relevant
    
    @staticmethod
    def enrich_company_data(company: CompanyData, 
                           companies_json_path: str = "linkedin_companies.json",
                           case_studies_json_path: str = "case_studies.json") -> None:
        """
        Enrich company data with verified information from JSON files.
        Only adds data that exists in JSON files to prevent hallucinations.
        """
        # Load JSON files
        companies_data = LinkedInDataMapper.load_companies_json(companies_json_path)
        case_studies_data = LinkedInDataMapper.load_case_studies_json(case_studies_json_path)
        
        # Match company
        if companies_data:
            matched_company = LinkedInDataMapper.match_company(company.name, companies_data)
            if matched_company:
                company.verified_company_data = matched_company
                
                # Enrich with verified data from the matched company
                if not company.linkedin_url and matched_company.get("linkedinUrl"):
                    company.linkedin_url = matched_company.get("linkedinUrl")
                
                if not company.website and matched_company.get("website"):
                    company.website = matched_company.get("website")
                
                if not company.company_size and matched_company.get("employeeCountRange"):
                    emp_range = matched_company.get("employeeCountRange", {})
                    start = emp_range.get("start", "")
                    end = emp_range.get("end", "")
                    if start and end:
                        company.company_size = f"{start} - {end}"
                    elif start:
                        company.company_size = str(start)
                
                if not company.year_founded and matched_company.get("foundedOn"):
                    founded = matched_company.get("foundedOn", {})
                    year = founded.get("year")
                    if year:
                        company.year_founded = str(year)
                
                if not company.industry and matched_company.get("industries"):
                    industries = matched_company.get("industries", [])
                    if industries:
                        company.industry = industries[0].get("name", "")
                
                if not company.headquarters and matched_company.get("locations"):
                    locations = matched_company.get("locations", [])
                    for loc in locations:
                        if loc.get("headquarter"):
                            city = loc.get("city", "")
                            state = loc.get("geographicArea", "")
                            if city and state:
                                company.headquarters = f"{city}, {state}"
                            elif city:
                                company.headquarters = city
                            break
                
                # Tagline
                if matched_company.get("tagline"):
                    company.tagline = matched_company.get("tagline", "")
                
                # Description
                if matched_company.get("description"):
                    company.description = matched_company.get("description", "")
                    if not company.recent_highlights:
                        company.recent_highlights = company.description
                
                # Phone
                phone_data = matched_company.get("phone")
                if phone_data and phone_data.get("number"):
                    company.phone = phone_data.get("number", "")
                
                # Employee count
                emp_count = matched_company.get("employeeCount")
                if emp_count:
                    company.employee_count = str(emp_count)
                
                # Follower count
                follower_count = matched_company.get("followerCount")
                if follower_count:
                    company.follower_count = f"{follower_count:,}"
                
                # All locations
                if matched_company.get("locations"):
                    company.locations = matched_company.get("locations", [])
                    # Build global presence string from locations
                    loc_strs = []
                    for loc in company.locations:
                        parsed = loc.get("parsed", {})
                        city = parsed.get("city", loc.get("city", ""))
                        country = parsed.get("country", loc.get("country", ""))
                        hq = " (HQ)" if loc.get("headquarter") else ""
                        if city and country:
                            loc_strs.append(f"{city}, {country}{hq}")
                    if loc_strs:
                        company.global_presence = "; ".join(loc_strs)
                
                # Specialities
                if matched_company.get("specialities"):
                    company.specialities = matched_company.get("specialities", [])
                    if not company.services_platform:
                        company.services_platform = ", ".join(company.specialities)
                
                # Industries
                if matched_company.get("industries"):
                    company.industries_list = [
                        ind.get("title", ind.get("name", "")) 
                        for ind in matched_company.get("industries", [])
                    ]
                
                # People stats (top skills, schools, service categories)
                for stat in matched_company.get("peopleStats", []):
                    stat_title = stat.get("statTitle", "")
                    values = stat.get("values", [])
                    top_items = [v.get("name", "") for v in values[:5] if v.get("name")]
                    
                    if stat_title == "Skill Explicit":
                        company.top_skills = top_items
                    elif stat_title == "School":
                        company.top_schools = top_items
                    elif stat_title == "Service categories":
                        company.service_categories = top_items
        
        # Find relevant case studies
        if case_studies_data:
            relevant_case_studies = LinkedInDataMapper.find_relevant_case_studies(
                company, case_studies_data
            )
            company.relevant_case_studies = relevant_case_studies


def load_linkedin_json(filepath: str) -> List[Dict[str, Any]]:
    """Load LinkedIn JSON data from file"""
    import json
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def example_usage():
    """Example usage of data mapper"""
    # Load profile data
    profiles = load_linkedin_json("linkedin_profiles_aj.json")
    
    # Group by company
    grouped = LinkedInDataMapper.group_profiles_by_company(profiles)
    
    # Create report for first company
    for company_name, company_profiles in grouped.items():
        print(f"\nProcessing {company_name}...")
        
        # All profiles in this group belong to the same company
        # Use first profile for company data
        report_data = LinkedInDataMapper.create_report_data(
            company_profile=company_profiles[0],
            leader_profiles=company_profiles
        )
        
        print(f"Company: {report_data.company.name}")
        print(f"Leaders: {len(report_data.leaders)}")
        for leader in report_data.leaders:
            print(f"  - {leader.name} ({leader.role})")
            print(f"    Experiences: {len(leader.experiences)}")
            print(f"    Skills: {len(leader.skills)}")
        
        # Show field extraction
        print("\nFields Captured:")
        print(f"  Company: {report_data.company.name}")
        print(f"  Industry: {report_data.company.industry}")
        print(f"  Website: {report_data.company.website}")
        print(f"  Size: {report_data.company.company_size}")
        
        break  # Process only first company for example


if __name__ == "__main__":
    example_usage()
