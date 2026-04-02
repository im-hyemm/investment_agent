"""프롬프트 패키지 공개 모듈."""

from src.prompts.company_researcher import SYSTEM_PROMPT as COMPANY_SYSTEM_PROMPT
from src.prompts.market_analyst import SYSTEM_PROMPT as MARKET_SYSTEM_PROMPT
from src.prompts.competitor_analyst import SYSTEM_PROMPT as COMPETITOR_SYSTEM_PROMPT
from src.prompts.risk_checker import SYSTEM_PROMPT as RISK_SYSTEM_PROMPT
from src.prompts.reviewer import SYSTEM_PROMPT as REVIEW_SYSTEM_PROMPT
from src.prompts.query_rewriter import SYSTEM_PROMPT as REWRITE_SYSTEM_PROMPT
from src.prompts.investment_decider import SYSTEM_PROMPT as DECISION_SYSTEM_PROMPT
from src.prompts.report_writer import SYSTEM_PROMPT as REPORT_SYSTEM_PROMPT

__all__ = [
    "COMPANY_SYSTEM_PROMPT",
    "MARKET_SYSTEM_PROMPT",
    "COMPETITOR_SYSTEM_PROMPT",
    "RISK_SYSTEM_PROMPT",
    "REVIEW_SYSTEM_PROMPT",
    "REWRITE_SYSTEM_PROMPT",
    "DECISION_SYSTEM_PROMPT",
    "REPORT_SYSTEM_PROMPT",
]
