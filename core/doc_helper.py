"""
JARVIS AI System - Document & Code Helper Module
Reads PDF and text files, chunks text, generates summaries, and explains code using Groq API.
"""

import os
import re
import asyncio


class DocHelper:
    """Document and Code analysis helper powered by Groq LLM."""

    def __init__(self, brain, max_chars: int = 8000):
        self.brain = brain
        self.max_chars = max_chars
        print("[DOC] Document helper initialized")

    def read_pdf(self, filepath: str) -> str:
        """Extract text from PDF file (up to 15 pages)."""
        try:
            import PyPDF2

            if not os.path.exists(filepath):
                return None

            text = ""
            with open(filepath, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                max_pages = min(15, len(reader.pages))
                for i in range(max_pages):
                    page_text = reader.pages[i].extract_text()
                    if page_text:
                        text += page_text + "\n"
            return text.strip()
        except Exception as e:
            print(f"[DOC] PDF read error: {e}")
            return None

    def read_text_file(self, filepath: str) -> str:
        """Read plain text or source code file."""
        try:
            if not os.path.exists(filepath):
                return None
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()
        except Exception as e:
            print(f"[DOC] Text read error: {e}")
            return None

    def chunk_text(self, text: str, chunk_size: int = 3000) -> list:
        """Split text into word-bounded chunks."""
        words = text.split()
        chunks = []
        current_chunk = []
        current_size = 0

        for word in words:
            current_chunk.append(word)
            current_size += len(word) + 1
            if current_size >= chunk_size:
                chunks.append(" ".join(current_chunk))
                current_chunk = []
                current_size = 0

        if current_chunk:
            chunks.append(" ".join(current_chunk))

        return chunks

    async def summarize_text(self, text: str, question: str = None) -> dict:
        """Summarize text content using Groq LLM."""
        if not text:
            return {"success": False, "message": "No text to summarize"}

        if not self.brain or not self.brain.client:
            return {"success": False, "message": "Brain AI client not available"}

        # Truncate if too long
        if len(text) > self.max_chars:
            text = text[:self.max_chars] + "\n...[truncated]"

        prompt = question or "Summarize this document in 3-5 sentences. Be concise and cover the main points."
        full_prompt = f"{prompt}\n\nDocument:\n{text}"

        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.brain.client.chat.completions.create(
                    model=self.brain.model,
                    messages=[{"role": "user", "content": full_prompt}],
                    max_tokens=500,
                    temperature=0.3,
                )
            )

            result = response.choices[0].message.content.strip()
            result = re.sub(r"<think>.*?</think>", "", result, flags=re.DOTALL).strip()

            return {"success": True, "message": result, "summary": result}
        except Exception as e:
            print(f"[DOC] Summarize error: {e}")
            return {"success": False, "message": f"Summary failed: {e}"}

    async def explain_code(self, code: str, question: str = None) -> dict:
        """Explain source code and identify obvious bugs using Groq LLM."""
        if not code:
            return {"success": False, "message": "No code to explain"}

        if not self.brain or not self.brain.client:
            return {"success": False, "message": "Brain AI client not available"}

        # Truncate
        if len(code) > 6000:
            code = code[:6000] + "\n...[truncated]"

        prompt = question or (
            "Explain what this code does in simple terms. "
            "Identify any obvious bugs or issues. "
            "Keep explanation under 100 words."
        )

        full_prompt = f"{prompt}\n\nCode:\n```\n{code}\n```"

        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.brain.client.chat.completions.create(
                    model=self.brain.model,
                    messages=[{"role": "user", "content": full_prompt}],
                    max_tokens=400,
                    temperature=0.2,
                )
            )

            result = response.choices[0].message.content.strip()
            result = re.sub(r"<think>.*?</think>", "", result, flags=re.DOTALL).strip()

            return {"success": True, "message": result, "explanation": result}
        except Exception as e:
            print(f"[DOC] Code explain error: {e}")
            return {"success": False, "message": f"Code analysis failed: {e}"}

    async def summarize_file(self, filepath: str, question: str = None) -> dict:
        """Read a file by extension and produce a summary or code explanation."""
        if not os.path.exists(filepath):
            return {"success": False, "message": f"File not found: {filepath}"}

        ext = os.path.splitext(filepath)[1].lower()

        if ext == '.pdf':
            text = self.read_pdf(filepath)
        elif ext in ['.txt', '.md', '.py', '.js', '.java', '.cpp', '.c', '.cs', '.ts', '.go', '.rs', '.html', '.css', '.json']:
            text = self.read_text_file(filepath)
        else:
            return {"success": False, "message": f"Unsupported file type: {ext}"}

        if not text:
            return {"success": False, "message": "Could not read file content"}

        # Check if code file
        code_extensions = ['.py', '.js', '.java', '.cpp', '.c', '.cs', '.ts', '.go', '.rs']
        if ext in code_extensions:
            return await self.explain_code(text, question)
        else:
            return await self.summarize_text(text, question)
