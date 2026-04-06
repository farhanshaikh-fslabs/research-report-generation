"""
Phase 4: Report Generation Pipeline
Main orchestration script that combines all modules to generate complete reports
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Optional

# Import modules
from core.data_mapper import LinkedInDataMapper, ReportData, load_linkedin_json
from core.docx_template import DocxTemplate
from core.ai_content import generate_full_content
from core.document_builder import DocumentBuilder, JSONToDOCXConverter, save_document_json


class ReportGenerator:
    """Main report generation orchestration"""
    
    def __init__(self, bedrock_agent=None, enable_ai: bool = True):
        """
        Initialize report generator
        
        Args:
            bedrock_agent: Optional AWS Bedrock agent from config.py
            enable_ai: Whether to generate AI content (can be disabled for testing)
        """
        self.bedrock_agent = bedrock_agent
        self.enable_ai = enable_ai
    
    def generate_report_for_company(self, company_name: str, profiles: List[dict], 
                                   output_filename: Optional[str] = None,
                                   output_dir: str = "outputs") -> tuple:
        """
        Generate a complete report for a company with all its leaders
        
        Args:
            company_name: Name of company to generate report for
            profiles: List of LinkedIn profiles for company (all leaders)
            output_filename: Custom output filename (default: {CompanyName}_{Date}_report)
            output_dir: Directory to save reports (default: outputs)
        
        Returns:
            Tuple of (docx_path, json_path)
        """
        print(f"\n{'='*60}")
        print(f"Generating report for: {company_name}")
        print(f"{'='*60}")
        
        # Extract report data
        print("Step 1: Extracting data from LinkedIn profiles...")
        report_data = LinkedInDataMapper.create_report_data(
            company_profile=profiles[0],
            leader_profiles=profiles
        )
        
        print(f"  [OK] Company: {report_data.company.name}")
        print(f"  [OK] Leaders: {len(report_data.leaders)}")
        for leader in report_data.leaders:
            print(f"    - {leader.name} ({leader.role})")
        
        # Generate AI content
        if self.enable_ai:
            print("\nStep 2: Generating AI content...")
            ai_content = generate_full_content(
                report_data.company, 
                report_data.leaders, 
                self.bedrock_agent
            )
            
            # Inject AI content into report data
            report_data.company.technical_challenges = ai_content["company"]["technical_challenges"]
            report_data.company.flotorch_fit = ai_content["company"]["flotorch_fit"]
            report_data.company.company_use_cases = ai_content["company"]["company_use_cases"]
            
            for leader in report_data.leaders:
                if leader.name in ai_content["leaders"]:
                    leader_content = ai_content["leaders"][leader.name]
                    leader.leader_challenges = leader_content["leader_challenges"]
                    leader.flotorch_use_cases = leader_content["use_cases"]
                    leader.how_flotorch_helps = leader_content["how_flotorch_helps"]
            
            print("  [OK] AI content generated")
        else:
            print("\nStep 2: Skipping AI content generation (disabled)")
        
        # Create document
        print("\nStep 3: Building document structure...")
        doc_json = DocumentBuilder.build_document_json(report_data)
        print("  [OK] JSON document structure created")
        
        # Save JSON output
        print("\nStep 4: Saving JSON output...")
        if output_filename is None:
            # Generate default filename with detailed timestamp
            date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            sanitized_name = report_data.company.name.replace(" ", "_").replace("/", "_")
            output_filename = f"{sanitized_name}_{date_str}_report"
        
        # Create separate directories for each file type
        json_dir = Path(output_dir) / "json"
        docx_dir = Path(output_dir) / "docx"
        json_dir.mkdir(exist_ok=True, parents=True)
        docx_dir.mkdir(exist_ok=True, parents=True)
        
        json_path = save_document_json(doc_json, str(json_dir / output_filename))
        print(f"  [OK] Saved to: {json_path}")
        
        # Convert to DOCX
        print("\nStep 5: Converting to DOCX...")
        docx_filename = (docx_dir / output_filename).with_suffix(".docx")
        JSONToDOCXConverter.convert(doc_json, str(docx_filename))
        print(f"  [OK] Saved to: {docx_filename}")
        
        return (str(docx_filename), json_path)
    
    def _build_document(self, doc: DocxTemplate, report_data: ReportData):
        """Build the complete document structure"""
        
        # Cover page
        company = report_data.company
        doc.add_cover_page(
            company.name,
            report_data.generated_date,
            report_type="Research Note"
        )
        
        # Company Overview Section
        doc.add_section_heading("Company Overview", level=1)
        
        # Company description
        if company.name:
            doc.add_paragraph(f"{company.name} Overview", bold=True)
        
        # Company details (fields 1-18)
        doc.add_field_value("Company Name", company.name)
        doc.add_field_value("LinkedIn URL", company.linkedin_url)
        doc.add_field_value("Industry", company.industry)
        doc.add_field_value("Website", company.website)
        doc.add_field_value("Headquarters", company.headquarters)
        doc.add_field_value("Company Size", company.company_size)
        doc.add_field_value("Year Founded", company.year_founded)
        
        if company.revenue:
            doc.add_field_value("Revenue", company.revenue)
        if company.global_presence:
            doc.add_field_value("Global Presence", company.global_presence)
        if company.recent_funding:
            doc.add_field_value("Recent Funding", company.recent_funding)
        if company.recent_highlights:
            doc.add_field_value("Recent Highlights", company.recent_highlights)
        
        # Services and Technologies
        if company.services_platform:
            doc.add_section_heading("Services and Platform", level=2)
            doc.add_paragraph(company.services_platform)
        
        if company.technologies_used:
            doc.add_section_heading("Technologies Used", level=2)
            doc.add_paragraph(company.technologies_used)
        
        if company.ai_services:
            doc.add_section_heading("AI Services", level=2)
            doc.add_paragraph(company.ai_services)
        
        if company.rankings_recognition:
            doc.add_section_heading("Rankings & Recognition", level=2)
            doc.add_paragraph(company.rankings_recognition)
        
        # Technical Challenges (AI-generated or fallback)
        if company.technical_challenges:
            doc.add_section_heading("Technical Challenges", level=2)
            doc.add_paragraph(company.technical_challenges)
        
        # Strategic Fit (AI-generated or fallback)
        if company.flotorch_fit:
            doc.add_section_heading("Why FloTorch is a Strategic Fit", level=2)
            doc.add_paragraph(company.flotorch_fit)
        
        # Management Leaders Section
        if report_data.leaders:
            doc.add_page_break()
            doc.add_section_heading("Management Leadership", level=1)
            
            for leader in report_data.leaders:
                self._build_leader_section(doc, leader, company)
                if leader != report_data.leaders[-1]:
                    doc.add_page_break()
        
        # Conclusion
        doc.add_section_heading("Conclusion", level=1)
        conclusion_text = f"""
{company.name} represents a strategic opportunity for FloTorch partnership. With its focus on 
{company.services_platform if company.services_platform else 'innovative solutions'} and 
commitment to AI-driven operations, the organization stands to benefit significantly from 
FloTorch's unified data orchestration platform. By implementing FloTorch, {company.name} 
can accelerate time-to-insights, reduce operational complexity, and establish a scalable 
foundation for future AI/ML initiatives.
"""
        doc.add_paragraph(conclusion_text)
    
    def _build_leader_section(self, doc: DocxTemplate, leader, company):
        """Build a leader profile section"""
        
        # Leader header
        doc.add_section_heading(leader.name, level=2)
        doc.add_field_value("Role", leader.role)
        
        if leader.linkedin_url:
            doc.add_field_value("LinkedIn Profile", leader.linkedin_url)
        
        # About/Biography
        if leader.about:
            doc.add_section_heading("Background", level=3)
            doc.add_paragraph(leader.about)
        
        # Experience table
        if leader.experiences:
            doc.add_section_heading("Experience", level=3)
            doc.add_experience_table(leader.experiences)
        
        # Education
        if leader.education:
            doc.add_education_list(leader.education)
        
        # Skills
        if leader.skills:
            doc.add_section_heading("Skills", level=3)
            doc.add_skills_summary(leader.skills)
        
        # FloTorch Use Cases (AI-generated)
        if leader.flotorch_use_cases:
            doc.add_section_heading(f"FloTorch Use Cases for {leader.name}", level=3)
            doc.add_paragraph(leader.flotorch_use_cases)
        
        # How FloTorch Helps (AI-generated)
        if leader.how_flotorch_helps:
            doc.add_section_heading(f"How FloTorch Can Help {leader.name}&His Agenda", level=3)
            doc.add_paragraph(leader.how_flotorch_helps)
    
    def generate_reports_from_file(self, json_file: str, output_dir: str = "outputs") -> List[str]:
        """
        Generate reports for all companies in a JSON file
        
        Args:
            json_file: Path to LinkedIn profiles JSON file
            output_dir: Directory to save reports (default: outputs)
        
        Returns:
            List of generated report filenames
        """
        # Create outputs directory if it doesn't exist
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        print(f"\nLoading profiles from: {json_file}")
        profiles = load_linkedin_json(json_file)
        print(f"Loaded {len(profiles)} profiles")
        
        # Group by company
        grouped = LinkedInDataMapper.group_profiles_by_company(profiles)
        print(f"Found {len(grouped)} unique companies")
        
        generated_docx = []
        generated_json = []
        
        # Generate report for each company
        for idx, (company_name, company_profiles) in enumerate(grouped.items(), 1):
            print(f"\n[{idx}/{len(grouped)}]")
            
            try:
                # Generate filename with detailed timestamp
                date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
                sanitized_name = company_name.replace(" ", "_").replace("/", "_")
                output_filename = f"{sanitized_name}_{date_str}_report"
                
                docx_file, json_file_path = self.generate_report_for_company(
                    company_name,
                    company_profiles,
                    output_filename,
                    output_dir
                )
                generated_docx.append(docx_file)
                generated_json.append(json_file_path)
            except Exception as e:
                print(f"  [ERROR] Error generating report for {company_name}: {e}")
                import traceback
                traceback.print_exc()
        
        print(f"\n{'='*60}")
        print(f"Report generation complete!")
        print(f"Generated {len(generated_docx)} DOCX reports")
        print(f"Generated {len(generated_json)} JSON outputs")
        print(f"{'='*60}\n")
        
        return (generated_docx, generated_json)


def main():
    """Main entry point"""
    
    # Check if running with test/demo mode
    test_mode = "--test" in sys.argv
    ai_disabled = "--no-ai" in sys.argv
    
    if test_mode:
        print("Running in TEST MODE")
    if ai_disabled:
        print("AI generation DISABLED (will use templates)")
    
    # Try to load Bedrock agent from config (optional)
    bedrock_agent = None
    try:
        from core.config import bedrock_agent as cfg_agent
        bedrock_agent = cfg_agent
        print("[OK] Bedrock agent loaded from config")
    except Exception as e:
        print(f"Note: Bedrock agent not available ({e}). Using template mode.")
    
    # Initialize generator
    generator = ReportGenerator(
        bedrock_agent=bedrock_agent,
        enable_ai=not ai_disabled
    )
    
    # Generate reports from linkedin_profiles_aj.json
    json_file = "linkedin_profiles_aj.json"
    
    if not Path(json_file).exists():
        print(f"Error: {json_file} not found")
        sys.exit(1)
    
    # Generate reports to outputs folder
    docx_files, json_files = generator.generate_reports_from_file(json_file, output_dir="outputs")
    
    if docx_files:
        print("\nGenerated DOCX Reports:")
        for report in docx_files:
            print(f"  • {report}")
    
    if json_files:
        print("\nGenerated JSON Outputs:")
        for report in json_files:
            print(f"  • {report}")


if __name__ == "__main__":
    main()
