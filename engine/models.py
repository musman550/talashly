"""Talashly ke jawab dene wale models (profiles). Sab free hain, koi limit-per-model nahi.

HONEST NOTE: ye "answer engine" profiles hain jo ek hi apne index par alag tareeqe se kaam karte hain
(tez / gehra / code / multilingual). Ye alag-alag trained neural networks nahi hain. Agar aap apna local LLM
(llama.cpp) chalate hain to wo har profile ke jawab ko likhne mein madad karta hai, lekin har jumla phir bhi
sources se verify hota hai.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Model:
    id: str
    name: str
    tagline: str
    description: str
    deep: bool = False
    live: bool = True            # index kamzor ho to live sources se la sakta hai
    sentences: int = 5           # jawab mein zyada se zyada jumle
    sources: int = 6             # kitne sources dikhane hain
    weak_cov: float | None = None  # is se kam coverage par live research chalta hai (None = default)
    code_first: bool = False     # pehle apna code index dekho
    context: str = "balanced"
    agent: bool = False          # tools + planner (engine/agent.py)

    def public(self) -> dict:
        return {"id": self.id, "name": self.name, "tagline": self.tagline, "description": self.description,
                "free": True, "deep": self.deep, "live_research": self.live, "max_sentences": self.sentences,
                "max_sources": self.sources, "code_first": self.code_first, "agent": self.agent}


MODELS: dict[str, Model] = {m.id: m for m in (
    Model("mus-7.01", "MUS 7.01", "Balanced - everyday questions",
          "Default model. Searches its own index first, then live sources if the answer is weak. Short answers; sources are shown only when you ask for them."),
    Model("mus-7.01-flash", "MUS 7.01 Flash", "Fastest",
          "Index only (no live fetching), very short answers in milliseconds.",
          live=False, sentences=3, sources=4),
    Model("mus-7.01-deep", "MUS 7.01 Deep", "Deep research",
          "Splits the question into parts, reads more sources, longer answers, and it shows its sources and the research steps.",
          deep=True, sentences=8, sources=10, context="deep"),
    Model("mus-7.01-code", "MUS 7.01 Code", "Coding help",
          "Searches code you indexed first (functions, classes, identifiers), then documentation.",
          code_first=True, sentences=6, sources=6, context="code"),
    Model("mus-7.01-agent", "MUS 7.01 Agent", "Plans, uses tools, checks its work",
          "Makes a plan, runs tools in parallel (calculator, clock, your index, web pages you paste, a safe Python sandbox that tests the code it writes), "
          "then writes one compact answer. Uses very few tokens; shows every step.",
          sentences=8, sources=6, context="agent", agent=True),
    Model("mus-7.01-polyglot", "MUS 7.01 Polyglot", "Any language",
          "Urdu, Arabic, Hindi, Chinese, Russian and more. Fetches live pages in the question's language sooner when the index is thin.",
          weak_cov=0.9, sentences=5, sources=8, context="multilingual"),
)}
DEFAULT_MODEL = "mus-7.01"

# Open-model mode: saare MUS profiles band; public ko sirf ek open-source model (Qwen3) dikhta hai
OPEN = Model("qwen3", "Qwen3", "Open-source model",
             "Qwen3 by Alibaba Cloud (open weights), running on community-donated free hardware.", live=False)
OPEN_ONLY = False


def visible() -> list[Model]:
    return [OPEN] if OPEN_ONLY else list(MODELS.values())


def get_model(mid: str | None, strict: bool = False) -> Model | None:
    """strict=False: ghalat/khali naam par default model; strict=True: ghalat naam par None (API ke liye)."""
    if OPEN_ONLY:
        return OPEN   # purane "mus-*" naam bhi chalte hain (API clients na tootein), jawab hamesha Qwen3
    if not mid:
        return MODELS[DEFAULT_MODEL]
    m = MODELS.get(mid.strip().lower())
    if m is None and not strict:
        return MODELS[DEFAULT_MODEL]
    return m
