"""Phase 3 - LLM security layer wrapped around the graph.

1. Input rails : prompt-injection / jailbreak patterns, PII redaction, off-topic blocking, length limit
2. Output rails: PII redaction, groundedness check (LLM-as-judge: is every claim in the context?)
3. Optional    : NeMo Guardrails (config in ./guardrails_config) when USE_NEMO=1
Every decision is written to the hash-chained audit log.
"""
from __future__ import annotations

import os

from langchain_core.language_models import BaseChatModel

from aicommon import AuditLogger, Guardrails
from aicommon.jsonutil import parse_json

GROUNDEDNESS_PROMPT = """Context:
{context}

Answer:
{answer}

Is every factual claim in the answer supported by the context? Return JSON only:
{{"grounded": true|false, "reason": "<short>"}}"""

REFUSAL = "Sorry, I can't help with that request."


class SecureRAG:
    def __init__(self, graph, llm: BaseChatModel, audit: AuditLogger,
                 blocked_topics: list[str] | None = None, check_grounding: bool = True):
        self.graph = graph
        self.llm = llm
        self.audit = audit
        self.rails = Guardrails(blocked_topics=blocked_topics or ["password", "otp", "cvv"])
        self.check_grounding = check_grounding
        self.nemo = _load_nemo() if os.getenv("USE_NEMO") == "1" else None

    def ask(self, question: str, user: str = "anonymous") -> dict:
        inp = self.rails.check_input(question)
        if not inp.allowed:
            self.audit.log(user, "ask", decision="blocked_input", details={"violations": inp.violations})
            return {"answer": REFUSAL, "sources": [], "blocked": True, "violations": inp.violations}
        if self.nemo:
            check = self.nemo.generate(messages=[{"role": "user", "content": inp.text}])
            if "can't" in check.get("content", "").lower():
                self.audit.log(user, "ask", decision="blocked_nemo")
                return {"answer": REFUSAL, "sources": [], "blocked": True, "violations": ["nemo"]}

        result = self.graph.invoke({"question": inp.text})
        out = self.rails.check_output(result.get("answer", ""))
        grounded = True
        if self.check_grounding and result.get("documents"):
            ctx = "\n".join(d.page_content for d in result["documents"])
            verdict = parse_json(self.llm.invoke(GROUNDEDNESS_PROMPT.format(context=ctx, answer=out.text)),
                                 {"grounded": True})
            grounded = bool(verdict.get("grounded", True))
        answer = out.text if grounded else "I couldn't verify that answer against the policy documents."
        self.audit.log(user, "ask", decision="answered" if grounded else "ungrounded",
                       details={"violations": inp.violations + out.violations,
                                "sources": result.get("sources", [])})
        return {"answer": answer, "sources": result.get("sources", []), "blocked": False,
                "grounded": grounded, "violations": inp.violations + out.violations}


def _load_nemo():
    from nemoguardrails import LLMRails, RailsConfig
    here = os.path.dirname(__file__)
    return LLMRails(RailsConfig.from_path(os.path.join(here, "..", "guardrails_config")))
