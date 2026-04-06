# Sales Report Generator

## Overview
Generates professional DOCX sales reports for FloTorch discovery calls by combining LinkedIn data (via Apify) with AI-powered strategic analysis (AWS Bedrock).

## Setup

### 1. Install Dependencies
```bash
python -m venv venv
venv\Scripts\activate     # Windows
# source venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
```

### 2. Configure Environment
Copy `env-example.txt` to `.env` and fill in your credentials:
```
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
BEDROCK_MODEL_ID=us.anthropic.claude-haiku-4-5-20251001-v1:0
APIFY_API_TOKEN=your-apify-token
```

## Usage

### Full Pipeline — Fetch LinkedIn Data + Generate Report
```bash
# Provide a company URL and one or more profile URLs
python apify.py --company "https://www.linkedin.com/company/fission-labs/" \
                --profiles "https://www.linkedin.com/in/anjaneyalu-t-83615661/"

# Multiple profiles
python apify.py --company "https://www.linkedin.com/company/shell/" \
                --profiles "https://www.linkedin.com/in/person1/" \
                           "https://www.linkedin.com/in/person2/"
```

This will:
1. Fetch company data and profile data from LinkedIn via Apify
2. Generate AI-powered analysis via AWS Bedrock
3. Save DOCX and JSON reports to `outputs/docx/` and `outputs/json/`

### Generate Report Without AI (Template Mode)
```bash
python apify.py --company "https://www.linkedin.com/company/fission-labs/" \
                --profiles "https://www.linkedin.com/in/anjaneyalu-t-83615661/" \
                --no-ai
```

### Fetch Data Only (No Report)
```bash
python apify.py --company "https://www.linkedin.com/company/fission-labs/" \
                --profiles "https://www.linkedin.com/in/anjaneyalu-t-83615661/" \
                --fetch-only
```

### Skip Fetch — Use Existing JSON Files
```bash
python apify.py --skip-fetch \
                --profiles-json linkedin_profiles_aj.json \
                --companies-json linkedin_companies.json
```

### Quick Generate from Default JSON Files
```bash
# Uses linkedin_profiles_aj.json and linkedin_companies.json in project root
python generate_report.py

# Without AI
python generate_report.py --no-ai
```

### CLI Options
| Option | Description |
|--------|-------------|
| `--company URL` | LinkedIn company page URL to scrape |
| `--profiles URL [URL ...]` | LinkedIn profile URL(s) to scrape |
| `--no-ai` | Disable AI content generation (use templates) |
| `--skip-fetch` | Skip Apify fetch, use existing JSON files |
| `--fetch-only` | Only fetch data from Apify, don't generate reports |
| `--profiles-json PATH` | Path to existing profiles JSON (with `--skip-fetch`) |
| `--companies-json PATH` | Path to existing companies JSON (with `--skip-fetch`) |
| `--output-dir DIR` | Output directory (default: `outputs`) |

## Output

Reports are saved to the `outputs/` directory:
```
outputs/
├── docx/
│   └── Fission_Labs_20260406_094146_report.docx
└── json/
    └── Fission_Labs_20260406_094146_report.json
```

## Report Structure

Each report includes:

**Company Section**
- Company overview (name, industry, website, HQ, size, employees, followers, founded)
- Office locations table
- Specialities, service categories, top skills, top schools
- Possible Technical Challenges (AI-generated)
- Why FloTorch Is a Strategic Fit (AI-generated)
- FloTorch Use Cases driven by case studies (AI-generated)

**Leadership Section** — Per Leader
- Personal details (name, bio, role, LinkedIn)
- Experience table (Role, Company, Duration, Location)
- Education and Skills
- Key Challenges for the leader (AI-generated)
- How FloTorch Can Help (AI-generated)

**Conclusion**

## Workflow

```
┌─────────────────────────────────────────────────────────────┐
│                      apify.py (CLI)                         │
│  --company URL  --profiles URL [URL ...]                    │
└──────────┬──────────────────────────┬───────────────────────┘
           │                          │
           ▼                          ▼
   fetch_company()             fetch_profiles()
   (harvestapi/               (dev_fusion/
    linkedin-company)          linkedin-profile-scraper)
           │                          │
           ▼                          ▼
   linkedin_companies.json     linkedin_profiles.json
           │                          │
           └────────────┬─────────────┘
                        ▼
              ┌─────────────────────┐
              │  generate_report.py │
              │  ReportGenerator    │
              └────────┬────────────┘
                       │
          ┌────────────┼─────────────┐
          ▼            ▼             ▼
  data_mapper.py  ai_content.py  document_builder.py
  (normalize      (Bedrock AI    (JSON structure →
   LinkedIn data)  + prompt.txt)  DOCX via docx_template)
          │            │             │
          └────────────┼─────────────┘
                       ▼
              ┌─────────────────┐
              │    outputs/     │
              │  docx/ + json/  │
              └─────────────────┘
```

**Step-by-step:**
1. **Fetch** — `apify.py` calls `fetch_profiles()` and `fetch_company()` independently via Apify actors, saves raw JSON
2. **Normalize** — `data_mapper.py` extracts structured `CompanyData` and `LeaderData` from raw JSON, enriches with company details and matches relevant case studies
3. **AI Analysis** — `ai_content.py` loads prompt templates from `prompts/prompt.txt`, renders them with company/leader data, and calls AWS Bedrock to generate strategic content (challenges, fit, use cases, leader impact)
4. **Build Document** — `document_builder.py` combines normalized data + AI content into a JSON document structure, parsing markdown (tables, headers, bullets) from AI responses
5. **Render DOCX** — `docx_template.py` converts the JSON structure into a professionally formatted Word document with styled headings, tables, and bullet lists
6. **Output** — Both JSON (intermediate) and DOCX (final) saved to `outputs/`

## Project Structure
```
sales-report-generator/
├── apify.py                    # CLI: fetch + generate
├── generate_report.py          # Generate from existing JSON
├── linkedin_profiles_aj.json   # Sample profile data
├── linkedin_companies.json     # Sample company data
├── fields_to_capture.md        # Field requirements
├── core/
│   ├── config.py               # AWS Bedrock configuration
│   ├── data_mapper.py          # LinkedIn data normalization
│   ├── docx_template.py        # DOCX formatting
│   ├── ai_content.py           # Bedrock AI integration
│   └── document_builder.py     # JSON → DOCX conversion
├── prompts/
│   └── prompt.txt              # All AI prompt templates
├── case_studies/               # FloTorch case studies
├── examples/                   # Reference reports
└── outputs/                    # Generated reports
```

## Troubleshooting

**Bedrock errors**: Verify `AWS_REGION`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, and `BEDROCK_MODEL_ID` in `.env`.

**Apify errors**: Check `APIFY_API_TOKEN` in `.env` and ensure URLs are valid LinkedIn company/profile pages.

**No AI content**: Reports still generate with template placeholders when Bedrock is unavailable or `--no-ai` is used.

**Issue**: Missing python-docx
- **Solution**: `pip install python-docx`

**Issue**: LinkedIn data not loading
- **Solution**: Verify linkedin_profiles_aj.json exists and is valid JSON

## Example Report Output
```
Company Research: Fission Labs
Research Note
April 3, 2026

Company Overview
- Company Name: Fission Labs
- Industry: Software Development
- Website: https://www.fissionlabs.com/
- Size: 201-500 employees
- LinkedIn: [URL]

Management Leadership
- Director - Data Science and AI: Anjaneyalu T
  [Experience table with 8 roles]
  [Education details]
  [Skills summary]
  [FloTorch use cases and impact]
```

## Contact & Support
For issues or enhancements, refer to the plan document or modify the modules directly.
