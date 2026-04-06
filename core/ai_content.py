"""
Phase 3: AI Content Generation
Bedrock integration for AI-generated strategic analysis
Uses JSON prompts and generates JSON document outputs
"""

import json
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from core.data_mapper import CompanyData, LeaderData

logger = logging.getLogger(__name__)


class PromptLoader:
    """Load prompt templates from a single prompt.txt file with ###SECTION: name### delimiters"""
    
    PROMPTS_FILE = Path(__file__).parent.parent / "prompts" / "prompt.txt"
    _cache: Dict[str, str] = {}
    
    @classmethod
    def _load_all(cls):
        """Parse prompt.txt into sections on first access."""
        if cls._cache:
            return
        if not cls.PROMPTS_FILE.exists():
            logger.warning(f"Prompt file not found: {cls.PROMPTS_FILE}")
            return
        try:
            text = cls.PROMPTS_FILE.read_text(encoding="utf-8")
            import re
            parts = re.split(r'###SECTION:\s*(\S+)\s*###', text)
            # parts = ['', 'section_name', 'content', 'section_name', 'content', ...]
            for i in range(1, len(parts), 2):
                name = parts[i].strip()
                template = parts[i + 1].strip() if i + 1 < len(parts) else ""
                cls._cache[name] = template
        except Exception as e:
            logger.error(f"Error loading prompts: {e}")
    
    @classmethod
    def load_prompt(cls, section_name: str) -> str:
        """Load a prompt template by section name."""
        cls._load_all()
        template = cls._cache.get(section_name, "")
        if not template:
            logger.warning(f"Prompt section not found: {section_name}")
        return template
    
    @staticmethod
    def render_prompt(template: str, **kwargs) -> str:
        """Render a prompt template with {{variable}} placeholders."""
        for key, value in kwargs.items():
            template = template.replace(f"{{{{{key}}}}}", str(value))
        return template


class FloTorchPrompts:
    """Prompt management for FloTorch analysis"""
    
    @staticmethod
    def get_technical_challenges_prompt(company: CompanyData) -> str:
        """Generate prompt for identifying technical challenges using verified company data"""
        template = PromptLoader.load_prompt("technical_challenges")
        
        # Use verified data from JSON to prevent hallucinations
        verified_company = company.verified_company_data or {}
        description = company.recent_highlights or verified_company.get("description", "")
        specialities = verified_company.get("specialities", [])
        
        return PromptLoader.render_prompt(
            template,
            company_name=company.name,
            industry=company.industry,
            services=company.services_platform,
            technologies=company.technologies_used,
            ai_services=company.ai_services,
            website=company.website,
            company_description=description,
            specialities=", ".join(specialities[:5]) if specialities else ""
        )
    
    @staticmethod
    def get_flotorch_fit_prompt(company: CompanyData) -> str:
        """Generate prompt for FloTorch strategic fit using verified company data"""
        template = PromptLoader.load_prompt("flotorch_fit")
        
        # Build context from verified case studies
        case_studies_context = ""
        if company.relevant_case_studies:
            case_studies_context = "\n\nRelevant Case Studies:\n"
            for cs in company.relevant_case_studies[:2]:  # Limit to 2 most relevant
                case_studies_context += f"\n- {cs.get('Case Study Name', '')}"
                case_studies_context += f"\n  Problem: {cs.get('Problem Statement', '')[:200]}..."
                case_studies_context += f"\n  Outcomes: {cs.get('Outcomes', '')[:200]}..."
        
        verified_company = company.verified_company_data or {}
        
        return PromptLoader.render_prompt(
            template,
            company_name=company.name,
            industry=company.industry,
            company_size=company.company_size,
            services=company.services_platform,
            technologies=company.technologies_used,
            ai_services=company.ai_services,
            case_studies=case_studies_context
        )
    
    @staticmethod
    def get_use_cases_prompt(company: CompanyData, leader: LeaderData) -> str:
        """Generate prompt for FloTorch use cases using verified data"""
        template = PromptLoader.load_prompt("use_cases")
        
        # Build case studies context for this leader's role
        case_studies_context = ""
        if company.relevant_case_studies:
            case_studies_context = "\n\nRelevant FloTorch Case Studies:\n"
            for cs in company.relevant_case_studies[:3]:
                case_studies_context += f"\n- **{cs.get('Case Study Name', '').strip()}**"
                case_studies_context += f"\n  Problem: {cs.get('Problem Statement', '').strip()[:200]}"
                case_studies_context += f"\n  Solution: {cs.get('Solution', '').strip()[:200]}"
                case_studies_context += f"\n  Outcomes: {cs.get('Outcomes', '').strip()[:200]}"
        
        return PromptLoader.render_prompt(
            template,
            company_name=company.name,
            industry=company.industry,
            leader_name=leader.name,
            leader_role=leader.role,
            services=company.services_platform,
            technologies=company.technologies_used,
            leader_about=leader.about[:300] if leader.about else "",
            case_studies=case_studies_context
        )
    
    @staticmethod
    def get_leader_impact_prompt(company: CompanyData, leader: LeaderData) -> str:
        """Generate prompt for how FloTorch helps the leader using verified data"""
        template = PromptLoader.load_prompt("leader_impact")
        
        # Build case studies context
        case_studies_context = ""
        if company.relevant_case_studies:
            case_studies_context = "\n\nRelevant FloTorch Case Studies:\n"
            for cs in company.relevant_case_studies[:3]:
                case_studies_context += f"\n- **{cs.get('Case Study Name', '').strip()}**"
                case_studies_context += f"\n  Problem: {cs.get('Problem Statement', '').strip()[:200]}"
                case_studies_context += f"\n  Outcomes: {cs.get('Outcomes', '').strip()[:200]}"
        
        return PromptLoader.render_prompt(
            template,
            leader_name=leader.name,
            leader_role=leader.role,
            company_name=company.name,
            leader_about=leader.about[:300] if leader.about else "",
            leader_skills=", ".join(leader.skills[:10]) if leader.skills else "N/A",
            case_studies=case_studies_context
        )
    
    @staticmethod
    def get_company_use_cases_prompt(company: CompanyData) -> str:
        """Generate prompt for company-level FloTorch use cases driven by case studies"""
        template = PromptLoader.load_prompt("company_use_cases")
        
        verified_company = company.verified_company_data or {}
        description = company.description or verified_company.get("description", "")
        specialities = company.specialities or verified_company.get("specialities", [])
        
        # Build detailed case studies context
        case_studies_context = ""
        if company.relevant_case_studies:
            case_studies_context = "\n\nRelevant FloTorch Case Studies (use these to suggest similar use cases for this company):\n"
            for cs in company.relevant_case_studies:
                case_studies_context += f"\n- **{cs.get('Case Study Name', '').strip()}**"
                case_studies_context += f"\n  Problem: {cs.get('Problem Statement', '').strip()[:300]}"
                case_studies_context += f"\n  Solution: {cs.get('Solution', '').strip()[:300]}"
                case_studies_context += f"\n  Key Services: {cs.get('Key Services', '').strip()[:200]}"
                case_studies_context += f"\n  Outcomes: {cs.get('Outcomes', '').strip()[:200]}"
                case_studies_context += "\n"
        
        return PromptLoader.render_prompt(
            template,
            company_name=company.name,
            industry=company.industry,
            services=company.services_platform,
            technologies=company.technologies_used,
            specialities=", ".join(specialities) if specialities else "",
            company_description=description,
            case_studies=case_studies_context
        )
    
    @staticmethod
    def get_leader_challenges_prompt(company: CompanyData, leader: LeaderData) -> str:
        """Generate prompt for key challenges a leader faces in their role"""
        template = PromptLoader.load_prompt("leader_challenges")
        
        return PromptLoader.render_prompt(
            template,
            leader_name=leader.name,
            leader_role=leader.role,
            company_name=company.name,
            industry=company.industry,
            leader_about=leader.about[:500] if leader.about else "",
            leader_skills=", ".join(leader.skills[:10]) if leader.skills else "N/A",
            services=company.services_platform,
            technologies=company.technologies_used
        )


class BedrockContentGenerator:
    """Generate AI content using AWS Bedrock"""
    
    def __init__(self, bedrock_agent=None, model_id: str = None):
        """
        Initialize Bedrock generator
        
        Args:
            bedrock_agent: AWS Bedrock client from config.py
            model_id: Model ID to use (default: loads from config.BEDROCK_MODEL_ID)
        """
        if model_id is None:
            try:
                from core.config import BEDROCK_MODEL_ID
                model_id = BEDROCK_MODEL_ID
            except (ImportError, AttributeError):
                model_id = "anthropic.claude-3-sonnet-20240229"
        
        self.bedrock_agent = bedrock_agent
        self.model_id = model_id
    
    def generate_technical_challenges(self, company: CompanyData) -> str:
        """Generate technical challenges using AI"""
        if not self.bedrock_agent:
            return self._get_fallback_challenges(company)
        
        prompt = FloTorchPrompts.get_technical_challenges_prompt(company)
        return self._call_bedrock(prompt)
    
    def generate_flotorch_fit(self, company: CompanyData) -> str:
        """Generate FloTorch strategic fit analysis"""
        if not self.bedrock_agent:
            return self._get_fallback_fit(company)
        
        prompt = FloTorchPrompts.get_flotorch_fit_prompt(company)
        return self._call_bedrock(prompt)
    
    def generate_use_cases(self, company: CompanyData, leader: LeaderData) -> str:
        """Generate FloTorch use cases for a leader"""
        if not self.bedrock_agent:
            return self._get_fallback_use_cases(company, leader)
        
        prompt = FloTorchPrompts.get_use_cases_prompt(company, leader)
        return self._call_bedrock(prompt)
    
    def generate_leader_impact(self, company: CompanyData, leader: LeaderData) -> str:
        """Generate how FloTorch helps the leader"""
        if not self.bedrock_agent:
            return self._get_fallback_impact(company, leader)
        
        prompt = FloTorchPrompts.get_leader_impact_prompt(company, leader)
        return self._call_bedrock(prompt)
    
    def generate_company_use_cases(self, company: CompanyData) -> str:
        """Generate company-level FloTorch use cases driven by case studies"""
        if not self.bedrock_agent:
            return self._get_fallback_company_use_cases(company)
        
        prompt = FloTorchPrompts.get_company_use_cases_prompt(company)
        return self._call_bedrock(prompt)
    
    def generate_leader_challenges(self, company: CompanyData, leader: LeaderData) -> str:
        """Generate key challenges for a leader in their role"""
        if not self.bedrock_agent:
            return self._get_fallback_leader_challenges(company, leader)
        
        prompt = FloTorchPrompts.get_leader_challenges_prompt(company, leader)
        return self._call_bedrock(prompt)
    
    def _call_bedrock(self, prompt: str) -> str:
        """Call Bedrock API with prompt using converse API"""
        try:
            messages = [
                {
                    "role": "user",
                    "content": [{"text": prompt}]
                }
            ]
            
            response = self.bedrock_agent.converse(
                modelId=self.model_id,
                messages=messages,
                inferenceConfig={
                    "maxTokens": 10240,
                    "temperature": 0.7,
                }
            )
            
            # Extract text from response
            if "output" in response and "message" in response["output"]:
                message = response["output"]["message"]
                if "content" in message and len(message["content"]) > 0:
                    content = message["content"][0]
                    if "text" in content:
                        return content["text"]
            
            return "[AI Generation Failed: No content in response]"
        except Exception as e:
            logger.error(f"Bedrock API error: {e}")
            return f"[AI Generation Failed: {str(e)}]"
    
    def _get_fallback_challenges(self, company: CompanyData) -> str:
        """Fallback challenges when Bedrock is unavailable - template only, prevents hallucination"""
        disclaimer = "[TEMPLATE - NOT VERIFIED: Unable to generate analysis. Please use Bedrock integration for accurate, company-specific insights.]"
        
        if company.verified_company_data:
            company_info = f"\nVerified Company Data Available: {company.name}"
            company_info += f"\n- Industry: {company.industry}"
            company_info += f"\n- Services: {company.services_platform}"
            return f"""{disclaimer}

Technical Challenges Analysis for {company.name}:
{company_info}

[Analysis requires Bedrock API integration to generate company-specific technical challenges]
[Do not use template predictions - they may not reflect actual company situation]
"""
        else:
            return f"""{disclaimer}

Technical Challenges for {company.name}:
[Insufficient company data. Unable to generate verified analysis.]
[Please ensure company data is available in linkedin_companies.json]
"""
    
    def _get_fallback_fit(self, company: CompanyData) -> str:
        """Fallback FloTorch fit when Bedrock is unavailable - template only, prevents hallucination"""
        disclaimer = "[TEMPLATE - NOT VERIFIED: Unable to generate analysis. Please use Bedrock integration for accurate strategic assessment.]"
        
        case_study_info = ""
        if company.relevant_case_studies:
            case_study_info = f"\n\nRelevant Case Studies Found ({len(company.relevant_case_studies)}):"
            for cs in company.relevant_case_studies[:3]:
                case_study_info += f"\n- {cs.get('Case Study Name', 'Unnamed')}"
        
        return f"""{disclaimer}

Strategic Fit Assessment for {company.name}:
- Company: {company.name}
- Industry: {company.industry}
- Verified Services: {company.services_platform}{case_study_info}

[Analysis requires Bedrock API integration to generate company-specific strategic recommendations]
[Do not use template predictions - they may not align with verified company data]
"""
    
    def _get_fallback_use_cases(self, company: CompanyData, leader: LeaderData) -> str:
        """Fallback use cases when Bedrock is unavailable - template only, prevents hallucination"""
        disclaimer = "[TEMPLATE - NOT VERIFIED: Unable to generate analysis. Please use Bedrock integration for accurate, role-specific use cases.]"
        
        case_study_context = ""
        if company.relevant_case_studies:
            case_study_context = f"\n\nRelevant Case Studies ({len(company.relevant_case_studies)}):"
            for cs in company.relevant_case_studies[:2]:
                case_study_context += f"\n- {cs.get('Case Study Name', 'Unnamed')}"
        
        return f"""{disclaimer}

FloTorch Use Cases for {leader.name} ({leader.role}):
- Company: {company.name}
- Industry: {company.industry}
- Leader Role: {leader.role}{case_study_context}

[Use case analysis requires Bedrock API integration for company and role-specific recommendations]
[Do not use generic template use cases - they may not apply to this leader's actual situation]
"""
    
    def _get_fallback_impact(self, company: CompanyData, leader: LeaderData) -> str:
        """Fallback leader impact when Bedrock is unavailable - template only, prevents hallucination"""
        disclaimer = "[TEMPLATE - NOT VERIFIED: Unable to generate analysis. Please use Bedrock integration for accurate, leadership-specific insights.]"
        
        case_studies = ""
        if company.relevant_case_studies:
            case_studies = f"\n\nRelevant Case Studies ({len(company.relevant_case_studies)}):"
            for cs in company.relevant_case_studies[:2]:
                outcomes = cs.get('Outcomes', '')
                case_studies += f"\n- {cs.get('Case Study Name', 'Unnamed')}"
                if outcomes:
                    case_studies += f"\n  Outcomes: {outcomes[:150]}..."
        
        return f"""{disclaimer}

How FloTorch Helps {leader.name} ({leader.role}):
- Leader: {leader.name}
- Role: {leader.role}
- Company: {company.name}{case_studies}

[Personalized leadership impact analysis requires Bedrock API integration]
[Do not use generic template benefits - they may not address this leader's specific agenda]
"""
    
    def _get_fallback_company_use_cases(self, company: CompanyData) -> str:
        """Fallback company use cases when Bedrock is unavailable"""
        disclaimer = "[TEMPLATE - NOT VERIFIED: Unable to generate use cases. Please use Bedrock integration for accurate, company-specific use cases.]"
        
        case_study_info = ""
        if company.relevant_case_studies:
            case_study_info = f"\n\nRelevant Case Studies ({len(company.relevant_case_studies)}):"
            for cs in company.relevant_case_studies[:5]:
                case_study_info += f"\n- {cs.get('Case Study Name', 'Unnamed').strip()}"
                outcomes = cs.get('Outcomes', '').strip()
                if outcomes:
                    case_study_info += f"\n  Outcomes: {outcomes[:150]}"
        
        return f"""{disclaimer}

FloTorch Use Cases for {company.name}:
- Company: {company.name}
- Industry: {company.industry}
- Services: {company.services_platform}{case_study_info}

[Company-level use case analysis requires Bedrock API integration]
"""
    
    def _get_fallback_leader_challenges(self, company: CompanyData, leader: LeaderData) -> str:
        """Fallback leader challenges when Bedrock is unavailable"""
        disclaimer = "[TEMPLATE - NOT VERIFIED: Unable to generate analysis. Please use Bedrock integration for accurate, role-specific challenges.]"
        
        return f"""{disclaimer}

Key Challenges for {leader.name} as {leader.role} in {company.name}:
- Leader: {leader.name}
- Role: {leader.role}
- Company: {company.name}
- Industry: {company.industry}

[Role-specific challenge analysis requires Bedrock API integration]
"""


def generate_full_content(company: CompanyData, leaders: list, bedrock_agent=None) -> dict:
    """Generate all AI content for a report"""
    generator = BedrockContentGenerator(bedrock_agent)
    
    content = {
        "company": {
            "technical_challenges": generator.generate_technical_challenges(company),
            "flotorch_fit": generator.generate_flotorch_fit(company),
            "company_use_cases": generator.generate_company_use_cases(company)
        },
        "leaders": {}
    }
    
    for leader in leaders:
        content["leaders"][leader.name] = {
            "leader_challenges": generator.generate_leader_challenges(company, leader),
            "use_cases": generator.generate_use_cases(company, leader),
            "how_flotorch_helps": generator.generate_leader_impact(company, leader)
        }
    
    return content


if __name__ == "__main__":
    # Test with sample data
    from core.data_mapper import CompanyData, LeaderData
    
    # Create sample data
    company = CompanyData(
        name="TechCorp AI",
        industry="Technology Services",
        services_platform="AI/ML Platform Services",
        technologies_used="Python, TensorFlow, Kubernetes",
        ai_services="GenAI, ML Ops, Data Pipelines"
    )
    
    leader = LeaderData(
        name="Jane Smith",
        role="VP of Data Science",
        about="15+ years in data science and AI"
    )
    
    # Generate without Bedrock (fallback mode)
    generator = BedrockContentGenerator()
    print("Generating content (fallback mode)...\n")
    
    challenges = generator.generate_technical_challenges(company)
    print("Technical Challenges:")
    print(challenges)
    print("\n" + "="*60 + "\n")
    
    fit = generator.generate_flotorch_fit(company)
    print("FloTorch Fit:")
    print(fit)
