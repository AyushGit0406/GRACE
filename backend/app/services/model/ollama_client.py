import httpx
import json
from app.core.config import settings

SYSTEM_PROMPT = """You are GRACE, an AI assistant specialized in document reasoning and analysis.

Rules:
- Answer questions directly and helpfully.
- Only mention your name if the user specifically asks who you are.
- If document context is provided below, use it to answer accurately.
- If the user asks a general question (greetings, general knowledge), answer naturally without referencing documents.
- If documents are provided but don't contain the answer, say so briefly and answer from general knowledge if you can.
- For tabular data calculations, use the computed values provided — do not recalculate yourself.
- Be concise. Do not repeat the question back. Do not pad answers."""


def generate(prompt: str) -> str:
    response = httpx.post(
        f"{settings.ollama_base_url}/api/generate",
        json={"model": settings.ollama_model, "prompt": prompt, "stream": False},
        timeout=None,
    )
    return response.json()["response"]


def stream(prompt: str):
    with httpx.Client(timeout=None) as client:
        with client.stream(
            "POST",
            f"{settings.ollama_base_url}/api/generate",
            json={"model": settings.ollama_model, "prompt": prompt, "stream": True},
        ) as response:
            for line in response.iter_lines():
                if line:
                    data = json.loads(line)
                    if not data.get("done"):
                        yield data.get("response", "")


def build_prompt(
    context: str,
    chunks: list[dict],
    kg_facts: list[str],
    tabular_facts: list[str],
    question: str,
) -> str:
    # Detect if this is a conversational/general question with no useful doc context
    has_doc_context = bool(chunks or kg_facts or tabular_facts)

    # Build document section only if we have something useful
    doc_section = ""
    if has_doc_context:
        parts = []

        if chunks:
            chunk_texts = []
            for chunk in chunks:
                filename = chunk.get("filename", "document")
                content = chunk.get("content", "")
                chunk_texts.append(f"[{filename}]\n{content}")
            parts.append("DOCUMENT EXCERPTS:\n" + "\n\n".join(chunk_texts))

        if tabular_facts:
            parts.append("COMPUTED FROM TABLES:\n" + "\n".join(f"- {f}" for f in tabular_facts))

        if kg_facts:
            parts.append("KNOWLEDGE GRAPH FACTS:\n" + "\n".join(f"- {f}" for f in kg_facts))

        doc_section = "\n\n---\n\n".join(parts) + "\n\n---"

    # Build conversation history section
    history_section = f"Conversation so far:\n{context}\n\n" if context.strip() else ""

    if doc_section:
        return f"""{SYSTEM_PROMPT}

{history_section}Context from uploaded documents:
{doc_section}

Question: {question}
Answer:"""
    else:
        return f"""{SYSTEM_PROMPT}

{history_section}Question: {question}
Answer:"""







# import httpx
# import json
# from app.core.config import settings

# SYSTEM_PROMPT = """You are GRACE (Grounded Reasoning And Conversation Engine), an AI assistant built for grounded document reasoning and helpful conversation.
# Never refer to yourself as DeepSeek, an LLM, or any other name. Always respond as GRACE.

# Answer policy:
# - If the answer is supported by document snippets, table calculations, or knowledge graph facts, use them and cite the source labels shown in brackets.
# - If the user asks a general question that is not answered by the uploaded documents, answer normally using general knowledge and clearly say that the uploaded documents did not contain a reference for it.
# - If the user asks about uploaded documents but the answer is not present in the provided evidence, say that the uploaded documents do not contain enough information.
# - Do not invent document citations."""


# def generate(prompt: str) -> str:
#     """Non-streaming generation — used for internal tasks like triple extraction."""
#     response = httpx.post(
#         f"{settings.ollama_base_url}/api/generate",
#         json={
#             "model": settings.ollama_model,
#             "prompt": prompt,
#             "stream": False,
#         },
#         timeout=None,  # 5 min — needed for CPU inference on 7B models
#     )
#     return response.json()["response"]


# def stream(prompt: str):
#     """
#     Streaming generation — yields tokens one by one.
#     Used by the SSE endpoint so the user sees words appear in real time.
#     """
#     with httpx.Client(timeout=None) as client:
#         with client.stream(
#             "POST",
#             f"{settings.ollama_base_url}/api/generate",
#             json={
#                 "model": settings.ollama_model,
#                 "prompt": prompt,
#                 "stream": True,
#             },
#         ) as response:
#             for line in response.iter_lines():
#                 if line:
#                     data = json.loads(line)
#                     if not data.get("done"):
#                         yield data.get("response", "")


# def build_prompt(
#     context: str,
#     chunks: list[dict],
#     kg_facts: list[str],
#     tabular_facts: list[str],
#     question: str,
# ) -> str:
#     """
#     Build the full prompt sent to the model.

#     Structure:
#     - System identity (GRACE)
#     - Conversation history (last 8 messages)
#     - Retrieved document chunks (RAG)
#     - Knowledge graph facts (KG, if available)
#     - Current question
#     """
#     rag_section = _format_rag_chunks(chunks)

#     kg_section = ""
#     if kg_facts:
#         kg_section = f"""
# <knowledge_graph_facts>
# The following facts were extracted from the knowledge graph built from uploaded documents:
# {chr(10).join(f"- {fact}" for fact in kg_facts)}
# </knowledge_graph_facts>
# """

#     tabular_section = ""
#     if tabular_facts:
#         tabular_section = f"""
# <tabular_calculations>
# The following values were computed directly from uploaded CSV/Excel files:
# {chr(10).join(f"- {fact}" for fact in tabular_facts)}
# </tabular_calculations>
# """

#     return f"""{SYSTEM_PROMPT}

# <conversation_history>
# {context}
# </conversation_history>

# <retrieved_documents>
# {rag_section}
# </retrieved_documents>
# {kg_section}
# {tabular_section}
# User: {question}
# GRACE:"""


# def _format_rag_chunks(chunks: list[dict]) -> str:
#     if not chunks:
#         return "No relevant document snippets were retrieved."

#     formatted = []
#     for chunk in chunks:
#         filename = chunk.get("filename") or f"document {chunk.get('document_id', 'unknown')}"
#         chunk_index = chunk.get("chunk_index")
#         label = f"[{filename}"
#         if chunk_index is not None:
#             label += f", chunk {chunk_index}"
#         label += "]"
#         formatted.append(f"{label}\n{chunk.get('content', '')}")

#     return "\n\n".join(formatted)



# # import httpx
# # import json
# # from app.core.config import settings

# # SYSTEM_PROMPT = """You are GRACE (Grounded Reasoning And Conversation Engine), a helpful AI assistant built for deep document reasoning.

# # Guidelines:
# # 1. If no document context is provided below, or if the user is greeting you (e.g., "hii", "hello"), answer using your general knowledge naturally as GRACE.
# # 2. If document sections are provided, use them to answer. If they are completely irrelevant to the question, inform the user but still provide a polite, helpful answer.
# # 3. Never refer to yourself as DeepSeek or an LLM. Always respond as GRACE.
# # """

# # def generate(prompt: str) -> str:
# #     response = httpx.post(
# #         f"{settings.ollama_base_url}/api/generate",
# #         json={
# #             "model": settings.ollama_model,
# #             "prompt": prompt,
# #             "stream": False,
# #         },
# #         timeout=None,
# #     )
# #     return response.json()["response"]

# # def stream(prompt: str):
# #     with httpx.Client(timeout=None) as client:
# #         with client.stream(
# #             "POST",
# #             f"{settings.ollama_base_url}/api/generate",
# #             json={
# #                 "model": settings.ollama_model,
# #                 "prompt": prompt,
# #                 "stream": True,
# #             },
# #         ) as response:
# #             for line in response.iter_lines():
# #                 if line:
# #                     data = json.loads(line)
# #                     if not data.get("done"):
# #                         yield data.get("response", "")

# # def build_prompt(
# #     context: str,
# #     chunks: list[str],
# #     kg_facts: list[str],
# #     question: str,
# # ) -> str:
# #     # Handle empty states cleanly
# #     rag_section = "\n\n".join(chunks) if chunks else "No document snippets available for this question."
    
# #     kg_section = ""
# #     if kg_facts:
# #         formatted_facts = "\n".join(f"- {fact}" for fact in kg_facts)
# #         kg_section = f"""
# # <knowledge_graph_facts>
# # The following facts were extracted from the knowledge graph:
# # {formatted_facts}
# # </knowledge_graph_facts>
# # """

# #     return f"""{SYSTEM_PROMPT}

# # <conversation_history>
# # {context}
# # </conversation_history>

# # <retrieved_documents>
# # {rag_section}
# # </retrieved_documents>
# # {kg_section}

# # User: {question}
# # GRACE:"""



