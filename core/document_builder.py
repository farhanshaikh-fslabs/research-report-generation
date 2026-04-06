"""
JSON Document Schema and DOCX Converter
Converts JSON document structure to DOCX files
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from core.data_mapper import ReportData
from core.docx_template import DocxTemplate


@dataclass
class DocumentSection:
    """Represents a section in a document"""
    type: str  # "heading", "paragraph", "table", "bulleted_list"
    level: Optional[int] = None  # For headings
    content: Optional[str] = None  # For paragraphs
    title: Optional[str] = None  # For titled sections
    items: Optional[List[str]] = None  # For lists
    headers: Optional[List[str]] = None  # For tables
    rows: Optional[List[List[str]]] = None  # For tables


class ContentParser:
    """Parse structured content from AI-generated text"""
    
    @staticmethod
    def strip_leading_headings(sections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove leading heading(s) from parsed sections.
        
        AI responses often start with their own title heading which duplicates
        the heading already added by the document builder. This strips consecutive
        headings at the start of the section list.
        """
        i = 0
        while i < len(sections) and sections[i].get("type") == "heading":
            i += 1
        return sections[i:]
    
    @staticmethod
    def _is_separator_line(line: str) -> bool:
        """Check if a line is a separator/divider (e.g., ---, --, ***, ===)"""
        stripped = line.strip().replace(' ', '')
        if len(stripped) < 2:
            return False
        return all(c == stripped[0] for c in stripped) and stripped[0] in ('-', '*', '=', '_')

    @staticmethod
    def _is_table_separator(line: str) -> bool:
        """Check if a line is a markdown table separator (e.g., |---|---|)"""
        stripped = line.strip()
        return bool(re.match(r'^\|[\s\-:|]+\|$', stripped))

    @staticmethod
    def _is_table_row(line: str) -> bool:
        """Check if a line is a markdown table row"""
        stripped = line.strip()
        return stripped.startswith('|') and stripped.endswith('|') and stripped.count('|') >= 3

    @staticmethod
    def _parse_table_row(line: str) -> List[str]:
        """Parse a markdown table row into cell values"""
        stripped = line.strip()
        # Remove leading/trailing pipes and split
        cells = stripped.strip('|').split('|')
        return [cell.strip() for cell in cells]

    @staticmethod
    def _collect_markdown_table(lines: List[str], start_idx: int) -> Tuple[Optional[Dict[str, Any]], int]:
        """
        Try to parse a markdown table starting at start_idx.
        Returns (table_section, next_index) or (None, start_idx) if not a table.
        """
        if start_idx >= len(lines):
            return None, start_idx

        first_line = lines[start_idx].strip()
        if not ContentParser._is_table_row(first_line):
            return None, start_idx

        # Check if next line is a separator (header row + separator pattern)
        if start_idx + 1 < len(lines) and ContentParser._is_table_separator(lines[start_idx + 1].strip()):
            headers = ContentParser._parse_table_row(first_line)
            rows = []
            i = start_idx + 2  # Skip header and separator
            while i < len(lines):
                line = lines[i].strip()
                if ContentParser._is_table_row(line) and not ContentParser._is_table_separator(line):
                    row = ContentParser._parse_table_row(line)
                    # Pad or trim row to match header count
                    while len(row) < len(headers):
                        row.append("")
                    rows.append(row[:len(headers)])
                    i += 1
                else:
                    break
            return {"type": "table", "headers": headers, "rows": rows}, i

        return None, start_idx

    @staticmethod
    def parse_structured_content(content: str) -> List[Dict[str, Any]]:
        """
        Parse markdown-style content into structured sections.
        Recognizes:
        - # Heading 1, ## Heading 2, ### Heading 3
        - Bullet points starting with - or • or *
        - Numbered lists starting with 1.
        - Markdown tables (| col | col |)
        - Separator lines (---, ===) are skipped
        """
        sections = []
        
        if not content or not isinstance(content, str):
            return sections
        
        lines = content.split('\n')
        current_paragraph = []
        current_bullets = []
        
        def flush_paragraph():
            nonlocal current_paragraph
            if current_paragraph:
                para_text = '\n'.join(current_paragraph).strip()
                if para_text:
                    sections.append({"type": "paragraph", "content": para_text})
                current_paragraph = []
        
        def flush_bullets():
            nonlocal current_bullets
            if current_bullets:
                sections.append({"type": "bulleted_list", "items": current_bullets})
                current_bullets = []
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            # Skip empty lines but track them
            if not line:
                if current_paragraph and not current_bullets:
                    flush_paragraph()
                i += 1
                continue
            
            # Skip separator/divider lines (---, --, ***, ===)
            if ContentParser._is_separator_line(line):
                i += 1
                continue
            
            # Try to parse a markdown table
            if ContentParser._is_table_row(line):
                flush_paragraph()
                flush_bullets()
                table_section, next_i = ContentParser._collect_markdown_table(lines, i)
                if table_section:
                    sections.append(table_section)
                    i = next_i
                    continue
                # Single pipe row without table structure — treat as paragraph
                current_paragraph.append(line)
                i += 1
                continue
            
            # Check for heading level 3 (### must come before ##)
            if line.startswith('###'):
                flush_paragraph()
                flush_bullets()
                heading_text = line.lstrip('#').strip()
                sections.append({
                    "type": "heading",
                    "level": 3,
                    "content": heading_text
                })
            
            # Check for heading level 2
            elif line.startswith('##') and not line.startswith('###'):
                flush_paragraph()
                flush_bullets()
                heading_text = line.lstrip('#').strip()
                sections.append({
                    "type": "heading",
                    "level": 2,
                    "content": heading_text
                })
            
            # Check for heading level 1 (single #)
            elif line.startswith('#') and not line.startswith('##'):
                flush_paragraph()
                flush_bullets()
                heading_text = line.lstrip('#').strip()
                sections.append({
                    "type": "heading",
                    "level": 2,
                    "content": heading_text
                })
            
            # Check for bullet point (but not separator lines like ---)
            elif line.startswith(('-', '•', '*')) and len(line) > 1 and not ContentParser._is_separator_line(line):
                flush_paragraph()
                bullet_text = line[1:].strip()
                if bullet_text:  # Skip empty bullets
                    current_bullets.append(bullet_text)
            
            # Check for numbered list items (e.g., "1. Item")
            elif re.match(r'^\d+\.\s+', line):
                flush_paragraph()
                bullet_text = re.sub(r'^\d+\.\s+', '', line).strip()
                if bullet_text:
                    current_bullets.append(bullet_text)
            
            # Regular text
            else:
                flush_bullets()
                current_paragraph.append(line)
            
            i += 1
        
        # Save any remaining content
        flush_paragraph()
        flush_bullets()
        
        return sections


class DocumentBuilder:
    """Builds JSON document structure from report data"""
    
    @staticmethod
    def build_document_json(report_data: ReportData) -> Dict[str, Any]:
        """Build complete document JSON structure"""
        document = {
            "metadata": {
                "title": f"Company Research: {report_data.company.name}",
                "date": report_data.generated_date,
                "company": report_data.company.name,
                "leader_count": len(report_data.leaders),
                "report_type": "Research Note"
            },
            "sections": []
        }
        
        # Cover page section
        document["sections"].append({
            "type": "cover_page",
            "title": f"Company Research: {report_data.company.name}",
            "date": report_data.generated_date,
            "report_type": "Research Note"
        })
        
        # Company Overview Section
        company_sections = DocumentBuilder._build_company_section(report_data.company)
        document["sections"].extend(company_sections)
        
        # Leadership Section
        if report_data.leaders:
            document["sections"].append({
                "type": "heading",
                "level": 1,
                "content": "Leadership Team"
            })
            
            for leader in report_data.leaders:
                leader_sections = DocumentBuilder._build_leader_section(leader, report_data.company)
                document["sections"].extend(leader_sections)
        
        # Conclusion Section
        document["sections"].append({
            "type": "heading",
            "level": 1,
            "content": "Conclusion"
        })
        
        # Build leader names for conclusion
        leader_names = [f"{l.name} ({l.role})" for l in report_data.leaders]
        leader_mention = ""
        if leader_names:
            leader_mention = f" For {', '.join(leader_names)}, aligning technology strategy with measurable business outcomes is critical."
        
        conclusion = f"""As {report_data.company.name} continues to scale its {report_data.company.services_platform if report_data.company.services_platform else 'technology'} offerings, the ability to unify platforms, accelerate innovation, and govern complexity becomes critical.{leader_mention}

FloTorch provides that foundation — enabling {report_data.company.name} to operationalize AI and data at scale, streamline integration across platforms, and turn complex data into real-time, actionable intelligence. Together, FloTorch and {report_data.company.name} can drive measurable impact across the organization."""
        
        document["sections"].append({
            "type": "paragraph",
            "content": conclusion.strip()
        })
        
        return document
    
    @staticmethod
    def _build_company_section(company) -> List[Dict[str, Any]]:
        """Build company overview section"""
        sections = []
        
        sections.append({
            "type": "heading",
            "level": 1,
            "content": "Company Overview"
        })
        
        # Tagline
        if company.tagline:
            sections.append({
                "type": "paragraph",
                "content": f"*{company.tagline}*"
            })
        
        # Company description
        if company.description:
            sections.append({
                "type": "paragraph",
                "content": company.description
            })
        
        # Company details as field-value pairs
        fields = [
            ("Company Name", company.name),
            ("LinkedIn URL", company.linkedin_url),
            ("Industry", company.industry),
            ("Website", company.website),
            ("Phone", company.phone),
            ("Headquarters", company.headquarters),
            ("Company Size", company.company_size),
            ("Employee Count", company.employee_count),
            ("LinkedIn Followers", company.follower_count),
            ("Year Founded", company.year_founded),
            ("Revenue", company.revenue),
            ("Global Presence", company.global_presence),
            ("Recent Funding", company.recent_funding),
        ]
        
        for label, value in fields:
            if value:
                sections.append({
                    "type": "field",
                    "label": label,
                    "value": value
                })
        
        # Industries
        if company.industries_list:
            sections.append({
                "type": "field",
                "label": "Industries",
                "value": ", ".join(company.industries_list)
            })
        
        # Locations table
        if company.locations and len(company.locations) > 1:
            sections.append({
                "type": "heading",
                "level": 2,
                "content": "Office Locations"
            })
            headers = ["City", "State/Region", "Country", "Type"]
            rows = []
            for loc in company.locations:
                parsed = loc.get("parsed", {})
                city = parsed.get("city", loc.get("city", ""))
                state = parsed.get("state", loc.get("geographicArea", ""))
                country = parsed.get("country", loc.get("country", ""))
                loc_type = "Headquarters" if loc.get("headquarter") else "Office"
                rows.append([city, state, country, loc_type])
            sections.append({
                "type": "table",
                "headers": headers,
                "rows": rows
            })
        
        # Specialities
        if company.specialities:
            sections.append({
                "type": "heading",
                "level": 2,
                "content": "Specialities"
            })
            sections.append({
                "type": "bulleted_list",
                "items": company.specialities
            })
        
        # Services section
        if company.services_platform and not company.specialities:
            sections.append({
                "type": "heading",
                "level": 2,
                "content": "Services and Platform"
            })
            sections.append({
                "type": "paragraph",
                "content": company.services_platform
            })
        
        # Service Categories (from people stats)
        if company.service_categories:
            sections.append({
                "type": "heading",
                "level": 2,
                "content": "Service Categories"
            })
            sections.append({
                "type": "bulleted_list",
                "items": company.service_categories
            })
        
        # Technologies section
        if company.technologies_used:
            sections.append({
                "type": "heading",
                "level": 2,
                "content": "Technologies Used"
            })
            sections.append({
                "type": "paragraph",
                "content": company.technologies_used
            })
        
        # Top Skills (from people stats)
        if company.top_skills:
            sections.append({
                "type": "heading",
                "level": 2,
                "content": "Top Employee Skills"
            })
            sections.append({
                "type": "bulleted_list",
                "items": company.top_skills
            })
        
        # Top Schools (from people stats)
        if company.top_schools:
            sections.append({
                "type": "heading",
                "level": 2,
                "content": "Top Employee Schools"
            })
            sections.append({
                "type": "bulleted_list",
                "items": company.top_schools
            })
        
        # AI Services section
        if company.ai_services:
            sections.append({
                "type": "heading",
                "level": 2,
                "content": "AI Services"
            })
            sections.append({
                "type": "paragraph",
                "content": company.ai_services
            })
        
        # Rankings section
        if company.rankings_recognition:
            sections.append({
                "type": "heading",
                "level": 2,
                "content": "Rankings & Recognition"
            })
            sections.append({
                "type": "paragraph",
                "content": company.rankings_recognition
            })
        
        # Recent Highlights / Description
        if company.recent_highlights and company.recent_highlights != company.description:
            sections.append({
                "type": "heading",
                "level": 2,
                "content": "Recent Highlights"
            })
            sections.append({
                "type": "paragraph",
                "content": company.recent_highlights
            })
        
        # Technical Challenges
        if company.technical_challenges:
            sections.append({
                "type": "heading",
                "level": 2,
                "content": f"Possible Technical Challenges of {company.name}"
            })
            parsed = ContentParser.parse_structured_content(company.technical_challenges)
            if parsed:
                sections.extend(ContentParser.strip_leading_headings(parsed))
            else:
                sections.append({
                    "type": "paragraph",
                    "content": company.technical_challenges
                })
        
        # Strategic Fit
        if company.flotorch_fit:
            sections.append({
                "type": "heading",
                "level": 2,
                "content": f"Why FloTorch Is a Strategic Fit for {company.name}"
            })
            parsed = ContentParser.parse_structured_content(company.flotorch_fit)
            if parsed:
                sections.extend(ContentParser.strip_leading_headings(parsed))
            else:
                sections.append({
                    "type": "paragraph",
                    "content": company.flotorch_fit
                })
        
        # Company-level FloTorch Use Cases (driven by case studies)
        if company.company_use_cases:
            sections.append({
                "type": "heading",
                "level": 2,
                "content": f"FloTorch Use Cases for {company.name}"
            })
            parsed = ContentParser.parse_structured_content(company.company_use_cases)
            if parsed:
                sections.extend(ContentParser.strip_leading_headings(parsed))
            else:
                sections.append({
                    "type": "paragraph",
                    "content": company.company_use_cases
                })
        
        return sections
    
    @staticmethod
    def _build_leader_section(leader, company) -> List[Dict[str, Any]]:
        """Build leader profile section matching example format"""
        sections = []
        
        # Personal details heading
        sections.append({
            "type": "heading",
            "level": 2,
            "content": "Personal Details"
        })
        
        # Name, Role, LinkedIn as fields
        sections.append({
            "type": "field",
            "label": "Name",
            "value": leader.name
        })
        
        if leader.about:
            sections.append({
                "type": "paragraph",
                "content": leader.about
            })
        
        sections.append({
            "type": "field",
            "label": "Role",
            "value": leader.role
        })
        
        if leader.linkedin_url:
            sections.append({
                "type": "field",
                "label": "LinkedIn Profile",
                "value": leader.linkedin_url
            })
        
        # Experience table
        if leader.experiences:
            sections.append({
                "type": "heading",
                "level": 3,
                "content": "Experience"
            })
            
            headers = ["Role", "Company", "Duration", "Location"]
            rows = [
                [
                    exp.get("role", ""),
                    exp.get("company", ""),
                    exp.get("duration", ""),
                    exp.get("location", "")
                ]
                for exp in leader.experiences
            ]
            
            sections.append({
                "type": "table",
                "headers": headers,
                "rows": rows
            })
        
        # Education
        if leader.education:
            sections.append({
                "type": "heading",
                "level": 3,
                "content": "Education"
            })
            
            for edu in leader.education:
                edu_text = edu.get("school", "")
                if edu.get("degree"):
                    edu_text += f"\n{edu.get('degree', '')}"
                if edu.get("period"):
                    edu_text += f"\n{edu.get('period', '')}"
                
                sections.append({
                    "type": "paragraph",
                    "content": edu_text
                })
        
        # Skills
        if leader.skills:
            sections.append({
                "type": "heading",
                "level": 3,
                "content": "Skills"
            })
            sections.append({
                "type": "bulleted_list",
                "items": leader.skills[:15]
            })
        
        # Key Challenges for the Leader
        if leader.leader_challenges:
            sections.append({
                "type": "heading",
                "level": 2,
                "content": f"Key Challenges for {leader.name} as {leader.role} in {company.name}"
            })
            parsed = ContentParser.parse_structured_content(leader.leader_challenges)
            if parsed:
                sections.extend(ContentParser.strip_leading_headings(parsed))
            else:
                sections.append({
                    "type": "paragraph",
                    "content": leader.leader_challenges
                })
        
        # How FloTorch Can Help the Leader & His Agenda
        if leader.how_flotorch_helps:
            sections.append({
                "type": "heading",
                "level": 2,
                "content": f"How FloTorch Can Help {leader.name} & His Agenda"
            })
            parsed = ContentParser.parse_structured_content(leader.how_flotorch_helps)
            if parsed:
                sections.extend(ContentParser.strip_leading_headings(parsed))
            else:
                sections.append({
                    "type": "paragraph",
                    "content": leader.how_flotorch_helps
                })
        
        return sections


class JSONToDOCXConverter:
    """Converts JSON document structure to DOCX"""
    
    @staticmethod
    def convert(doc_json: Dict[str, Any], output_path: str) -> str:
        """Convert JSON document to DOCX file"""
        doc = DocxTemplate()
        
        metadata = doc_json.get("metadata", {})
        sections = doc_json.get("sections", [])
        
        # Add cover page if present
        cover = next((s for s in sections if s.get("type") == "cover_page"), None)
        if cover:
            doc.add_cover_page(
                cover.get("title", ""),
                cover.get("date", ""),
                cover.get("report_type", "Research Note")
            )
        
        # Process remaining sections
        for section in sections:
            if section.get("type") == "cover_page":
                continue
            elif section.get("type") == "heading":
                doc.add_section_heading(section.get("content", ""), level=section.get("level", 1))
            elif section.get("type") == "paragraph":
                doc.add_paragraph(section.get("content", ""))
            elif section.get("type") == "field":
                doc.add_field_value(section.get("label", ""), section.get("value", ""))
            elif section.get("type") == "bulleted_list":
                doc.add_bulleted_list(section.get("items", []))
            elif section.get("type") == "table":
                doc.add_table_with_data(section.get("headers", []), section.get("rows", []))
        
        doc.save(output_path)
        return output_path


def save_document_json(doc_json: Dict[str, Any], output_path: str) -> str:
    """Save document JSON to file"""
    output_file = Path(output_path).with_suffix(".json")
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(doc_json, f, indent=2, ensure_ascii=False)
    return str(output_file)


if __name__ == "__main__":
    # Example usage
    print("Document schema and converter module loaded")
