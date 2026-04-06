"""
Phase 2: DOCX Template
Helper functions and templates for building professional Word reports
Based on analysis from examples (Phase 0)
"""

import re
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from typing import List, Dict, Tuple


class ReportStyles:
    """Styling constants based on existing reports"""
    # Colors
    HEADER_COLOR = RGBColor(0, 51, 102)  # Dark blue
    ACCENT_COLOR = RGBColor(0, 102, 204)  # Bright blue
    TEXT_COLOR = RGBColor(0, 0, 0)  # Black
    LIGHT_GRAY = RGBColor(242, 242, 242)  # Light gray for table backgrounds
    
    # Fonts
    TITLE_FONT = "Calibri"
    BODY_FONT = "Calibri"
    
    # Sizes (in points)
    TITLE_SIZE = 24
    HEADING1_SIZE = 16
    HEADING2_SIZE = 14
    HEADING3_SIZE = 12
    BODY_SIZE = 11
    SMALL_SIZE = 10


class DocxTemplate:
    """Template builder for professional sales reports"""
    
    def __init__(self):
        self.doc = Document()
        self._setup_styles()
    
    def _setup_styles(self):
        """Configure document-wide styles"""
        # Set default font for Normal style
        style = self.doc.styles['Normal']
        style.font.name = ReportStyles.BODY_FONT
        style.font.size = Pt(ReportStyles.BODY_SIZE)
        style.font.color.rgb = ReportStyles.TEXT_COLOR
    
    def add_cover_page(self, company_name: str, report_date: str, report_type: str = "Research Note"):
        """Add professional cover page"""
        # Title
        title = self.doc.add_paragraph()
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title.add_run(company_name)
        title_run.font.size = Pt(ReportStyles.TITLE_SIZE)
        title_run.font.bold = True
        title_run.font.color.rgb = ReportStyles.HEADER_COLOR
        
        # Add spacing
        self.doc.add_paragraph()
        
        # Report type and date
        meta = self.doc.add_paragraph()
        meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
        meta_run = meta.add_run(f"{report_type}\n{report_date}")
        meta_run.font.size = Pt(ReportStyles.BODY_SIZE)
        meta_run.font.color.rgb = ReportStyles.TEXT_COLOR
        
        # Page break
        self.doc.add_page_break()
    
    def add_section_heading(self, title: str, level: int = 1):
        """Add section heading with proper spacing"""
        heading = self.doc.add_heading(title, level=level)
        heading.style = f'Heading {level}'
        
        if level == 1:
            heading.paragraph_format.space_before = Pt(18)
            heading.paragraph_format.space_after = Pt(12)
            for run in heading.runs:
                run.font.size = Pt(ReportStyles.HEADING1_SIZE)
                run.font.color.rgb = ReportStyles.HEADER_COLOR
                run.font.bold = True
        elif level == 2:
            heading.paragraph_format.space_before = Pt(12)
            heading.paragraph_format.space_after = Pt(8)
            for run in heading.runs:
                run.font.size = Pt(ReportStyles.HEADING2_SIZE)
                run.font.color.rgb = ReportStyles.ACCENT_COLOR
                run.font.bold = True
        elif level == 3:
            heading.paragraph_format.space_before = Pt(8)
            heading.paragraph_format.space_after = Pt(6)
            for run in heading.runs:
                run.font.size = Pt(ReportStyles.HEADING3_SIZE)
                run.font.bold = True
                run.font.color.rgb = ReportStyles.ACCENT_COLOR
    
    def add_field_value(self, field_name: str, value: str):
        """Add a field-value pair with proper formatting"""
        para = self.doc.add_paragraph()
        
        # Bold field name
        label_run = para.add_run(f"{field_name}: ")
        label_run.font.bold = True
        label_run.font.size = Pt(ReportStyles.BODY_SIZE)
        label_run.font.color.rgb = ReportStyles.ACCENT_COLOR
        
        # Value
        value_run = para.add_run(value)
        value_run.font.size = Pt(ReportStyles.BODY_SIZE)
        
        para.paragraph_format.space_after = Pt(8)
        para.paragraph_format.line_spacing = 1.1
    
    def _add_markdown_runs(self, paragraph, text: str):
        """Parse inline markdown (bold, italic, bold+italic) and add as runs to a paragraph"""
        # Pattern matches **bold**, *italic*, ***bold+italic***, __bold__, _italic_
        pattern = re.compile(
            r'(\*\*\*(.+?)\*\*\*)'   # ***bold+italic***
            r'|(\*\*(.+?)\*\*)'       # **bold**
            r'|(\*(.+?)\*)'           # *italic*
            r'|(__(.+?)__)'            # __bold__
            r'|(_(.+?)_)'             # _italic_
        )
        
        last_end = 0
        for match in pattern.finditer(text):
            # Add text before the match as normal run
            if match.start() > last_end:
                run = paragraph.add_run(text[last_end:match.start()])
                run.font.size = Pt(ReportStyles.BODY_SIZE)
            
            if match.group(2):  # ***bold+italic***
                run = paragraph.add_run(match.group(2))
                run.font.bold = True
                run.font.italic = True
            elif match.group(4):  # **bold**
                run = paragraph.add_run(match.group(4))
                run.font.bold = True
            elif match.group(6):  # *italic*
                run = paragraph.add_run(match.group(6))
                run.font.italic = True
            elif match.group(8):  # __bold__
                run = paragraph.add_run(match.group(8))
                run.font.bold = True
            elif match.group(10):  # _italic_
                run = paragraph.add_run(match.group(10))
                run.font.italic = True
            
            run.font.size = Pt(ReportStyles.BODY_SIZE)
            last_end = match.end()
        
        # Add remaining text
        if last_end < len(text):
            run = paragraph.add_run(text[last_end:])
            run.font.size = Pt(ReportStyles.BODY_SIZE)
    
    def add_paragraph(self, text: str, bold: bool = False, italic: bool = False):
        """Add a paragraph with markdown formatting support (bold, italic, line breaks)"""
        if not text:
            return self.doc.add_paragraph()
        
        # Split by double newlines to create separate paragraphs
        blocks = re.split(r'\n{2,}', text.strip())
        last_para = None
        
        for block in blocks:
            block = block.strip()
            if not block:
                continue
            
            para = self.doc.add_paragraph()
            para.alignment = WD_ALIGN_PARAGRAPH.LEFT
            para.paragraph_format.space_after = Pt(10)
            para.paragraph_format.line_spacing = 1.15
            
            # Handle single newlines as line breaks within the paragraph
            lines = block.split('\n')
            for i, line in enumerate(lines):
                line = line.strip()
                if not line:
                    continue
                
                if bold or italic:
                    run = para.add_run(line)
                    run.font.size = Pt(ReportStyles.BODY_SIZE)
                    if bold:
                        run.font.bold = True
                    if italic:
                        run.font.italic = True
                else:
                    self._add_markdown_runs(para, line)
                
                # Add line break between lines within the same block (not after last)
                if i < len(lines) - 1:
                    run = para.add_run()
                    run.add_break()
            
            last_para = para
        
        return last_para
    
    def add_bulleted_list(self, items: List[str]):
        """Add bulleted list with markdown formatting support"""
        for item in items:
            para = self.doc.add_paragraph(style='List Bullet')
            para.paragraph_format.space_after = Pt(6)
            para.paragraph_format.line_spacing = 1.1
            # Clear the default run and use markdown-aware runs
            self._add_markdown_runs(para, item)
    
    def add_experience_table(self, experiences: List[Dict[str, str]]):
        """Add experience table with standardized format from examples"""
        if not experiences:
            return
        
        # Determine column count based on available data
        has_highlights = any(exp.get("highlights") for exp in experiences)
        num_cols = 5 if has_highlights else 4
        
        # Create table
        table = self.doc.add_table(rows=1, cols=num_cols)
        table.style = 'Table Grid'
        table.autofit = False
        
        # Add headers
        header_cells = table.rows[0].cells
        headers = ["Role", "Company", "Duration", "Location"]
        if has_highlights:
            headers.append("Key Highlights")
        
        for idx, header_text in enumerate(headers):
            cell = header_cells[idx]
            cell.text = header_text
            
            # Style header row with better formatting
            self._style_header_cell(cell)
            # Add padding
            tcPr = cell._element.get_or_add_tcPr()
            tcMar = OxmlElement('w:tcMar')
            for margin_name in ['top', 'left', 'bottom', 'right']:
                node = OxmlElement(f'w:{margin_name}')
                node.set(qn('w:w'), '100')
                node.set(qn('w:type'), 'dxa')
                tcMar.append(node)
            tcPr.append(tcMar)
        
        # Add data rows
        for idx, exp in enumerate(experiences):
            row = table.add_row()
            row.cells[0].text = exp.get("role", "")
            row.cells[1].text = exp.get("company", "")
            row.cells[2].text = exp.get("duration", "")
            row.cells[3].text = exp.get("location", "")
            if has_highlights and len(row.cells) > 4:
                row.cells[4].text = exp.get("highlights", "")[:100]  # Truncate
            
            # Alternate row colors for better readability
            if idx % 2 == 0:
                self._shade_cells(row.cells, color='F0F0F0')
            
            # Set text properties for better formatting
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.size = Pt(ReportStyles.SMALL_SIZE)
                    paragraph.paragraph_format.space_before = Pt(2)
                    paragraph.paragraph_format.space_after = Pt(2)
        
        # Set column widths properly
        widths = [Inches(1.2), Inches(1.5), Inches(1.0), Inches(1.2)]
        if has_highlights:
            widths = [Inches(1.0), Inches(1.2), Inches(0.9), Inches(1.0), Inches(1.2)]
        
        for row in table.rows:
            for cell_idx, width in enumerate(widths):
                if cell_idx < len(row.cells):
                    row.cells[cell_idx].width = width
        
        # Set minimum row height
        for row in table.rows:
            row.height = Inches(0.3)
        
        self.doc.add_paragraph()  # Add spacing after table
    
    def add_education_list(self, education: List[Dict[str, str]]):
        """Add education details"""
        if not education:
            return
        
        self.add_section_heading("Education", level=3)
        
        for edu in education:
            para = self.doc.add_paragraph()
            
            school_run = para.add_run(edu.get("school", ""))
            school_run.font.bold = True
            school_run.font.size = Pt(ReportStyles.BODY_SIZE)
            
            if edu.get("degree"):
                degree_run = para.add_run(f"\n{edu.get('degree', '')}")
                degree_run.font.size = Pt(ReportStyles.SMALL_SIZE)
            
            if edu.get("period"):
                period_run = para.add_run(f"\n{edu.get('period', '')}")
                period_run.font.italic = True
                period_run.font.size = Pt(ReportStyles.SMALL_SIZE)
            
            para.paragraph_format.space_after = Pt(6)
    
    def add_skills_summary(self, skills: List[str]):
        """Add skills as comma-separated list"""
        if not skills:
            return
        
        para = self.doc.add_paragraph()
        label_run = para.add_run("Skills: ")
        label_run.font.bold = True
        label_run.font.size = Pt(ReportStyles.BODY_SIZE)
        
        skills_run = para.add_run(", ".join(skills[:15]))  # Limit to top 15 skills
        skills_run.font.size = Pt(ReportStyles.BODY_SIZE)
        
        para.paragraph_format.space_after = Pt(6)
    
    def add_table_with_data(self, headers: List[str], rows: List[List[str]]) -> None:
        """Add a generic table with headers and data rows"""
        table = self.doc.add_table(rows=1, cols=len(headers))
        table.style = 'Table Grid'
        table.autofit = False
        
        # Add headers
        header_cells = table.rows[0].cells
        for idx, header_text in enumerate(headers):
            cell = header_cells[idx]
            cell.text = header_text
            self._style_header_cell(cell)
            
            # Add cell padding
            tcPr = cell._element.get_or_add_tcPr()
            tcMar = OxmlElement('w:tcMar')
            for margin_name in ['top', 'left', 'bottom', 'right']:
                node = OxmlElement(f'w:{margin_name}')
                node.set(qn('w:w'), '100')
                node.set(qn('w:type'), 'dxa')
                tcMar.append(node)
            tcPr.append(tcMar)
        
        # Add data rows
        for row_idx, row_data in enumerate(rows):
            row = table.add_row()
            row.height = Inches(0.35)  # Set row height
            
            for idx, cell_text in enumerate(row_data):
                if idx < len(row.cells):
                    cell = row.cells[idx]
                    cell.text = str(cell_text)
                    
                    # Add cell padding
                    tcPr = cell._element.get_or_add_tcPr()
                    tcMar = OxmlElement('w:tcMar')
                    for margin_name in ['top', 'left', 'bottom', 'right']:
                        node = OxmlElement(f'w:{margin_name}')
                        node.set(qn('w:w'), '80')
                        node.set(qn('w:type'), 'dxa')
                        tcMar.append(node)
                    tcPr.append(tcMar)
            
            # Alternate row colors
            if row_idx % 2 == 0:
                self._shade_cells(row.cells)
            
            # Format text in data rows
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.size = Pt(ReportStyles.SMALL_SIZE)
                    paragraph.paragraph_format.space_before = Pt(2)
                    paragraph.paragraph_format.space_after = Pt(2)
        
        # Set header row height
        table.rows[0].height = Inches(0.4)
        
        # Set equal column widths
        if len(headers) > 0:
            col_width = Inches(5.5 / len(headers))
            for row in table.rows:
                for cell in row.cells:
                    cell.width = col_width
        
        self.doc.add_paragraph()  # Add spacing after table
    
    def _style_header_cell(self, cell):
        """Apply header styling to a cell"""
        # Set cell background color
        shading_elm = OxmlElement('w:shd')
        shading_elm.set(qn('w:fill'), '003366')  # Dark blue
        cell._element.get_or_add_tcPr().append(shading_elm)
        
        # Set text color and bold
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)  # White
                run.font.size = Pt(ReportStyles.BODY_SIZE)
    
    def _shade_cells(self, cells, color: str = 'F2F2F2'):
        """Apply background color to cells"""
        for cell in cells:
            shading_elm = OxmlElement('w:shd')
            shading_elm.set(qn('w:fill'), color)
            cell._element.get_or_add_tcPr().append(shading_elm)
    
    def add_page_break(self):
        """Add a page break"""
        self.doc.add_page_break()
    
    def save(self, filename: str):
        """Save document to file"""
        self.doc.save(filename)
        print(f"Report saved to {filename}")


def create_basic_report(company_name: str, report_date: str, filepath: str):
    """Create a basic report template"""
    template = DocxTemplate()
    
    # Cover page
    template.add_cover_page(company_name, report_date)
    
    # Sample content
    template.add_section_heading("Company Overview", level=1)
    template.add_field_value("Company Name", company_name)
    template.add_field_value("Industry", "Technology")
    template.add_field_value("Website", "https://example.com")
    
    # Save
    template.save(filepath)


if __name__ == "__main__":
    create_basic_report("Test Company", "April 3, 2026", "test_report.docx")
