"""Phase 2 - agentic RAG graph (LangGraph).

planner  -> decides whether retrieval is needed and rewrites the question into a search query
retriever-> Qdrant top-k (k=10) then FlashRank re-rank to top 4
responder-> answers only from the retrieved context, with [source] citations
"""
from __future__ import annotations

from typing import TypedDict

from langchain_core.documents import Document
from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, StateGraph

from aicommon.jsonutil import parse_json
from aicommon.vectorstore import rerank

PLANNER_PROMPT = """You plan how to answer a banking-policy question.
Return JSON only: {{"needs_retrieval": true|false, "search_query": "<short keyword query>"}}
needs_retrieval is false only for greetings or small talk.
Question: {question}"""

RESPONDER_PROMPT = """You are a bank policy assistant. Answer ONLY from the context below.
If the answer is not in the context, say "I don't have that in the policy documents."
Cite sources in square brackets like [card_dispute_policy.md].

Context:
{context}

Question: {question}
Answer:"""


class RAGState(TypedDict, total=False):
    question: str
    needs_retrieval: bool
    search_query: str
    documents: list[Document]
    answer: str
    sources: list[str]


def build_graph(llm: BaseChatModel, store, k: int = 10, top_n: int = 4):
    def planner(state: RAGState) -> RAGState:
        plan = parse_json(llm.invoke(PLANNER_PROMPT.format(question=state["question"])),
                          {"needs_retrieval": True, "search_query": state["question"]})
        return {"needs_retrieval": bool(plan.get("needs_retrieval", True)),
                "search_query": plan.get("search_query") or state["question"]}

    def retriever(state: RAGState) -> RAGState:
        hits = store.similarity_search(state["search_query"], k=k)
        return {"documents": rerank(state["question"], hits, top_n=top_n)}

    def responder(state: RAGState) -> RAGState:
        docs = state.get("documents", [])
        if not state.get("needs_retrieval", True):
            msg = llm.invoke(f"Reply briefly and politely: {state['question']}")
            return {"answer": msg.content, "sources": []}
        context = "\n\n".join(f"[{d.metadata.get('source')}] {d.page_content}" for d in docs)
        msg = llm.invoke(RESPONDER_PROMPT.format(context=context, question=state["question"]))
        return {"answer": msg.content,
                "sources": sorted({d.metadata.get("source", "") for d in docs})}

    g = StateGraph(RAGState)
    g.add_node("planner", planner)
    g.add_node("retriever", retriever)
    g.add_node("responder", responder)
    g.set_entry_point("planner")
    g.add_conditional_edges("planner", lambda s: "retriever" if s["needs_retrieval"] else "responder",
                            {"retriever": "retriever", "responder": "responder"})
    g.add_edge("retriever", "responder")
    g.add_edge("responder", END)
    return g.compile()
