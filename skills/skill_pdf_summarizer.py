"""
JARVIS Skill: PDF & Document RAG Summarizer
Reads PDF, DOCX, TXT, and source code files, generates summaries, and answers questions using Groq LLM.
"""

import os
from core.base_skill import BaseSkill
from typing import Dict, Any


class PdfSummarizerSkill(BaseSkill):
    name = "pdf_summarizer_skill"
    intents = [
        "pdf_summarize",
        "summarize_doc",
        "read_pdf",
        "explain_code",
        "read_document"
    ]
    description = "Extracts text from PDF, DOCX, and text files and generates AI summaries and code explanations."

    async def execute(self, intent: str, params: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        doc_helper = self.providers.get("doc_helper")
        pc = self.providers.get("pc")

        filepath = params.get("filepath") or params.get("query") or params.get("action")
        question = params.get("question") or context.get("raw_text")

        # If filepath is not a valid direct path, try searching for the file on PC
        if filepath and not os.path.exists(filepath) and pc:
            search_res = pc.search_files(filepath)
            if search_res.get("success") and search_res.get("path"):
                filepath = search_res["path"]

        if not filepath or not os.path.exists(filepath):
            return {
                "success": False,
                "message": "Please specify a valid file path or file name to summarize."
            }

        if doc_helper:
            return await doc_helper.summarize_file(filepath, question)
        else:
            return {"success": False, "message": "Document helper engine not available."}
