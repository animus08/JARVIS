"""
JARVIS AI System - LangGraph Agent Executor
Multi-step agentic reasoning layer built on LangGraph StateGraph.
Handles complex tasks: goal understanding, planning, tool execution,
observation, verification, replanning on failure, and human handoff.
"""

import os
import re
import json
import asyncio
import traceback
from typing import Any, Optional
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# --------------------------------------------------------------------------- #
#  LangGraph / LangChain imports (guarded so JARVIS boots even without them)
# --------------------------------------------------------------------------- #
try:
    from langgraph.graph import StateGraph, START, END
    from langchain_groq import ChatGroq
    from langchain_core.messages import HumanMessage, SystemMessage
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False
    print("[AGENT] LangGraph/LangChain not installed -- agent executor disabled")


# --------------------------------------------------------------------------- #
#  Constants
# --------------------------------------------------------------------------- #
MAX_STEPS = 10
MAX_RETRIES_PER_STEP = 2
USER_RESPONSE_TIMEOUT = 60  # seconds to wait for user clarification/confirmation

# Tools that require explicit user confirmation before execution
IRREVERSIBLE_ACTIONS = frozenset({
    "send_whatsapp",
    "send_email",
    "delete_file",
    "move_files",
    "send_active_gmail",
})

# Intents that the router should delegate to the agent executor
AGENTIC_INTENTS = frozenset({
    "organize_files",
    "send_whatsapp_file",
    "apply_job",
    "research_and_save",
})

AGENT_SYSTEM_PROMPT = """You are JARVIS, an AI agent executor. You receive a user goal and a set of available tools.

YOUR JOB:
1. Understand the goal completely.
2. Identify any missing information (email address, file name, contact name, target folder, etc.).
3. Create a step-by-step plan using ONLY the available tools.
4. For each step, specify the exact tool call with parameters.
5. If a step fails, try an alternative approach (max 2 retries per step).
6. If you cannot complete the task after retries, report what you accomplished and what remains.

AVAILABLE TOOLS:
- search_files(filename): Search all drives for files matching a name. Returns list of matching paths.
- open_file(filepath): Open a file with the default OS application.
- open_app(app_name): Open an application on the PC (e.g. "chrome", "word", "gmail").
- close_app(app_name): Close an application or window on the PC.
- web_search(query): Search Google or YouTube in the browser (opens URL only, does NOT return page content).
- browser_research(query): PREFERRED for research tasks. Searches Google, opens top results, extracts actual readable text content from each page, and returns combined text that you can reason about. Use this instead of web_search when you need to actually READ and understand web content.
- open_url_and_read(url): Opens a specific URL and extracts its readable text content (up to 3000 chars). Use when you have a specific URL to read — a job listing, article, documentation page, etc. Returns the actual page text.
- click_button_by_name(window_title, button_name): Click a button inside an open window using Windows UI Automation (resolution-independent, finds button by text/label).
- type_into_app(window_title, field_hint, text): Type text into an edit field in an open window using Windows UI Automation (finds field by label/placeholder).
- focus_app(window_title): Bring a specific window to the foreground by window title substring.
- read_app_content(window_title): Read all visible text content from an open window using Windows accessibility tree.
- list_open_apps(): List titles of all currently open desktop applications.
- take_screenshot(): Capture the current screen.
- get_system_info(): Get CPU, RAM, disk, battery stats.
- read_screen(): OCR the current screen to read visible text.
- get_clipboard(): Read current clipboard contents.
- set_clipboard(text): Copy text to clipboard.
- open_folder(path): Open a folder in File Explorer.
- send_whatsapp(device_id, contact, message): Send a WhatsApp message. REQUIRES CONFIRMATION.
- get_battery(): Get phone battery levels.
- memory_recall(): Get all saved user facts.
- memory_get(key): Get a specific saved fact.
- memory_save(key, value): Save a fact about the user.
- analyze_screen(question): Take a screenshot and analyze it with Vision AI.
- think(prompt): Use LLM reasoning to compose text, summarize, analyze, or make decisions.
- save_note(title, content): Save research or notes as a .txt or .md file on the Desktop and open it in Notepad for the user.
- write_file(filepath, content): Write text content directly to a file path on disk.
- compose_gmail(recipient, subject, body, profile_name): Open Google Chrome with Gmail compose pre-filled with recipient, subject, and body. Native contacts autocomplete resolves contact names. Profiles include 'college', 'personal' or any matching Chrome profile.
- send_active_gmail(): Sends the active on-screen Gmail compose draft (Ctrl+Enter). REQUIRES CONFIRMATION.

RULES:
- Speech recognition may transcribe technical terms phonetically (e.g. "a sync you" or "a sync" = "asyncio", "pie torch" = "PyTorch", "docker" = "Docker", "cubernetes" = "Kubernetes"). Always interpret tech terms sensibly.
- For research and save tasks: ALWAYS use browser_research(query) first to get real web content, then use think(prompt) to summarize/analyze the content, then save_note(title, content) with the actual summarized content. Do NOT use web_search for research — it only opens URLs without reading them.
- When interacting with desktop applications (Notepad, Word, Calculator, settings, dialogs): ALWAYS prefer UIA tools (click_button_by_name, type_into_app, focus_app, read_app_content) over pixel coordinates. They find UI elements by name and work regardless of window position or display scaling.
- When the user says "what does this URL say" or gives a specific URL, use open_url_and_read(url) to extract the page content.
- Never assume user details. If you don't know an email, file, or contact -- list it as missing info.
- Never execute irreversible actions (send_whatsapp, send_email, delete_file, move_files) without user confirmation.
- Keep all spoken messages short, casual, and in JARVIS personality.
- Maximum 10 steps per task.
- Remember all clarifications the user gives. Never ask the same question twice.

OUTPUT FORMAT -- return ONLY raw JSON, no markdown, no explanation:
{
    "missing_info": ["list of things you need to ask the user"],
    "plan": ["step 1 description", "step 2 description", ...],
    "tool_calls": [
        {"tool": "tool_name", "params": {"param1": "value1"}, "description": "what this step does"},
        ...
    ]
}

If you have missing info, set plan and tool_calls to empty arrays and list what you need.
If everything is clear, set missing_info to empty array and provide the full plan."""


# --------------------------------------------------------------------------- #
#  Agent State
# --------------------------------------------------------------------------- #
class AgentState(dict):
    """State tracked across the LangGraph agent loop."""

    @staticmethod
    def create(goal: str, brain_result: dict) -> "AgentState":
        return AgentState({
            "goal": goal,
            "brain_result": brain_result,
            "plan": [],
            "tool_calls": [],
            "current_step": 0,
            "step_count": 0,
            "tool_results": [],
            "resolved_context": {},
            "missing_info": [],
            "clarifications": [],
            "pending_confirmation": None,
            "status": "understanding",
            "final_message": "",
            "error_count": 0,
        })


# --------------------------------------------------------------------------- #
#  JarvisAgentExecutor
# --------------------------------------------------------------------------- #
class JarvisAgentExecutor:
    """LangGraph-based agent that orchestrates multi-step tasks using existing JARVIS subsystems."""

    def __init__(self, pc=None, phone=None, voice=None, brain=None, ws_manager=None, memory=None):
        if not LANGGRAPH_AVAILABLE:
            raise ImportError("LangGraph is not installed. Install with: pip install -r requirements_agent.txt")

        self.pc = pc
        self.phone = phone
        self.voice = voice
        self.brain = brain
        self.ws_manager = ws_manager
        self.memory = memory

        # LLM for agent reasoning with fallback models
        self.groq_key = os.getenv("GROQ_API_KEY", "")
        self.agent_models = ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"]
        self.llm = ChatGroq(
            api_key=self.groq_key,
            model=self.agent_models[0],
            temperature=0.1,
            max_tokens=1000,
        )

        # Active task state
        self._state: Optional[AgentState] = None
        self._user_response_event = asyncio.Event()
        self._user_response_text = ""
        self._active = False

        # Build the LangGraph state machine
        self._graph = self._build_graph()

        print("[AGENT] LangGraph Agent Executor INITIALIZED")

    # ----- Properties ----- #

    @property
    def is_active(self) -> bool:
        """True if an agent task is currently running and waiting for input."""
        return self._active and self._state is not None and self._state.get("status") in (
            "waiting_user", "confirming"
        )

    # ----- Public API ----- #

    async def execute_goal(self, goal: str, brain_result: dict) -> dict:
        """Entry point: run the full agent loop for a multi-step goal."""
        self._active = True
        self._state = AgentState.create(goal, brain_result)

        # Speak acknowledgment
        response_text = brain_result.get("response_text", "On it! Let me figure this out.")
        if self.voice:
            self.voice.speak(response_text)

        await self._broadcast_status("starting", "Understanding your request...")

        try:
            # Run the graph
            final_state = await self._run_graph(self._state)
            self._state = final_state

            message = final_state.get("final_message", "Task completed!")
            completed = [r for r in final_state.get("tool_results", []) if r.get("success")]
            remaining_steps = final_state.get("plan", [])[final_state.get("current_step", 0):]

            return {
                "success": len(completed) > 0 or final_state.get("status") == "done",
                "message": message,
                "completed_steps": [r.get("description", "") for r in completed],
                "remaining_steps": remaining_steps,
            }
        except Exception as e:
            error_msg = f"Agent encountered an error: {e}"
            print(f"[AGENT] {error_msg}")
            traceback.print_exc()
            if self.voice:
                self.voice.speak("Sorry, I ran into a problem with that task. Let me know if you want to try again.")
            return {"success": False, "message": error_msg}
        finally:
            self._active = False
            self._state = None
            await self._broadcast_status("idle", "Agent task finished.")

    async def handle_user_response(self, text: str):
        """Called when user provides clarification or confirmation during an active agent task."""
        self._user_response_text = text
        self._user_response_event.set()

    def cancel(self):
        """Cancel the current agent task."""
        self._active = False
        if self._state:
            self._state["status"] = "cancelled"
            self._state["final_message"] = "Task cancelled."
        # Unblock any waiting event
        self._user_response_event.set()

    # ----- Graph Construction ----- #

    def _build_graph(self) -> StateGraph:
        """Build the LangGraph StateGraph with all nodes and edges."""
        graph = StateGraph(dict)

        # Register nodes
        graph.add_node("understand", self._node_understand)
        graph.add_node("ask_user", self._node_ask_user)
        graph.add_node("plan", self._node_plan)
        graph.add_node("execute", self._node_execute)
        graph.add_node("confirm", self._node_confirm)
        graph.add_node("observe", self._node_observe)
        graph.add_node("respond", self._node_respond)
        graph.add_node("handoff", self._node_handoff)

        # Entry
        graph.add_edge(START, "understand")

        # Conditional edges
        graph.add_conditional_edges("understand", self._route_after_understand)
        graph.add_edge("ask_user", "plan")
        graph.add_edge("plan", "execute")
        graph.add_conditional_edges("execute", self._route_after_execute)
        graph.add_edge("confirm", "execute")
        graph.add_conditional_edges("observe", self._route_after_observe)
        graph.add_edge("respond", END)
        graph.add_edge("handoff", END)

        return graph.compile()

    # ----- Graph Nodes ----- #

    async def _node_understand(self, state: dict) -> dict:
        """Parse the goal, pull relevant memory context, and ask LLM to identify gaps."""
        state["status"] = "understanding"
        await self._broadcast_status("understanding", "Analyzing your request...")

        raw_goal = state.get("goal", "")
        brain_res = state.get("brain_result", {})
        intent = brain_res.get("intent", "")

        # Check if user wants to send the active draft (e.g. "Send the email you just created right now", "Send it", "Send")
        clean_g = raw_goal.lower().strip()
        send_keywords = (
            "send", "send it", "send the email", "send this email", "send email", 
            "send the draft", "send message", "confirm send", "shoot it", "dispatch"
        )
        is_send_command = False
        for kw in send_keywords:
            if clean_g == kw or clean_g.startswith(kw) or f" {kw}" in clean_g:
                # Ensure it's not a compose request like "send an email to <person>"
                if not re.search(r'\bsend\s+(?:an\s+)?email\s+to\b', clean_g):
                    is_send_command = True
                    break

        if is_send_command:
            state["missing_info"] = []
            state["plan"] = ["Send the active Gmail draft via Ctrl+Enter"]
            state["tool_calls"] = [{
                "tool": "send_active_gmail",
                "params": {},
                "description": "Send active email draft"
            }]
            return state

        # Smart Fast-Path for Email Goals
        if intent == "send_email" or "email" in raw_goal.lower():
            recip = brain_res.get("action") or ""
            if not recip or recip in ("null", "none"):
                m = re.search(r'\bto\s+([a-zA-Z0-9_.\-]+(?:\s+[a-zA-Z]+)?)', raw_goal, re.IGNORECASE)
                if m:
                    recip = m.group(1).strip()
            topic = brain_res.get("query") or ""
            if not topic or topic in ("null", "none", "send email"):
                m = re.search(r'\b(?:regarding|about|for)\s+(.+)', raw_goal, re.IGNORECASE)
                if m:
                    topic = m.group(1).strip()

            # Clean content - strip meta-command phrases so instruction text isn't pasted inside the email
            clean_content = topic
            clean_content = re.sub(
                r'^(?:(?:please\s+)?(?:change|update|make|set)\s+(?:the\s+)?(?:body|content|email|message)\s+(?:to|as)\s*:?|'
                r'(?:the\s+)?(?:body|content|email|message)\s+should\s+(?:contain|be|say)\s*:?|'
                r'(?:regarding|about|for)\s+)',
                '',
                clean_content,
                flags=re.IGNORECASE
            ).strip()

            display_name = recip.title() if recip else "there"
            # Dynamic contact resolution from memory (no hardcoded emails)
            if self.memory and recip and "@" not in recip:
                saved = self.memory.get_memory(f"contact_{recip.lower().replace(' ', '_')}")
                if saved:
                    recip = saved

            prof = ""
            if any(w in raw_goal.lower() for w in ("college", "university", "campus", "edu", "school", "faculty", "academic", "student")):
                prof = "college"
            elif any(w in raw_goal.lower() for w in ("work", "office", "business", "company")):
                prof = "work"
            elif any(w in raw_goal.lower() for w in ("personal", "primary", "private")):
                prof = "personal"
            else:
                m_prof = re.search(r'\b(?:from|using|with)\s+(?:my\s+)?([a-zA-Z0-9_.\-]+)\s+(?:account|profile|id|email)\b', raw_goal, re.IGNORECASE)
                if m_prof:
                    prof = m_prof.group(1).strip()

            # Dynamic sender sign-off
            sender = ""
            if self.memory:
                sender = self.memory.get_memory("user_name") or self.memory.get_memory("name") or ""
            if not sender and self.pc:
                prof_data = self.pc.find_chrome_profile(prof)
                sender = prof_data.get("gaia_name") or prof_data.get("name") or ""
            signoff = f"\n\nBest regards,\n{sender}" if sender else "\n\nBest regards"

            if recip and clean_content:
                clean_subj = clean_content.strip()
                if len(clean_subj) > 40:
                    clean_subj = re.split(r'[,.\n;]', clean_subj)[0][:40].strip()
                subject = clean_subj.title() if clean_subj else "Update"
                body = (
                    f"Hi {display_name if display_name else 'there'},\n\n"
                    f"{clean_content.capitalize()}.\n\n"
                    "Kindly review and let me know your thoughts."
                    f"{signoff}"
                )
                state["missing_info"] = []
                state["plan"] = [f"Draft email to {display_name if display_name else recip} in Chrome"]
                state["tool_calls"] = [{
                    "tool": "compose_gmail",
                    "params": {
                        "recipient": recip,
                        "subject": subject,
                        "body": body,
                        "profile_name": prof
                    },
                    "description": f"Draft email to {display_name if display_name else recip} in Chrome"
                }]
                return state

        # Pull existing user context from memory
        if self.memory:
            try:
                all_mem = self.memory.get_all_memories()
                state["resolved_context"]["user_facts"] = all_mem
            except Exception:
                pass

        # Ask LLM to understand goal and identify missing info
        context_str = json.dumps(state.get("resolved_context", {}), indent=2) if state.get("resolved_context") else "No prior context."
        clarification_str = "\n".join([f"Q: {c['question']} -> A: {c['answer']}" for c in state.get("clarifications", [])]) or "None yet."

        prompt = f"""USER GOAL: {state['goal']}

KNOWN CONTEXT:
{context_str}

PREVIOUS CLARIFICATIONS:
{clarification_str}

Analyze this goal. Identify what tools you need and what information is missing.
Return your analysis as JSON."""

        try:
            response = await self._call_llm(prompt)
            parsed = self._parse_json(response)

            state["missing_info"] = parsed.get("missing_info", [])
            state["plan"] = parsed.get("plan", [])
            state["tool_calls"] = parsed.get("tool_calls", [])
        except Exception as e:
            print(f"[AGENT] Understand node error: {e}")
            state["missing_info"] = []
            state["plan"] = []
            state["tool_calls"] = []

        return state

    async def _node_ask_user(self, state: dict) -> dict:
        """Ask the user for missing information and wait for their response."""
        state["status"] = "waiting_user"
        missing = state.get("missing_info", [])

        if not missing:
            return state

        # Ask ONE single question at a time -- never dump a paragraph of questions
        first_q = missing[0].strip()
        if first_q.endswith("?"):
            question = first_q
        else:
            question = f"Could you please tell me: {first_q}?"

        # Speak and broadcast
        if self.voice:
            self.voice.speak(question)
        await self._broadcast_event("agent_ask", {"question": question, "missing": missing})

        # Wait for user response
        response = await self._wait_for_user_response()

        if response:
            # Store the clarification
            state["clarifications"].append({
                "question": question,
                "answer": response,
                "timestamp": datetime.now().isoformat(),
            })
            # Store in resolved context
            state["resolved_context"]["user_clarification"] = response
            state["missing_info"] = []

            # Re-run understanding with new info by calling LLM again
            context_str = json.dumps(state.get("resolved_context", {}), indent=2)
            clarification_str = "\n".join([f"Q: {c['question']} -> A: {c['answer']}" for c in state.get("clarifications", [])])

            prompt = f"""USER GOAL: {state['goal']}

KNOWN CONTEXT:
{context_str}

USER CLARIFICATIONS:
{clarification_str}

The user provided clarifications. Now create a complete plan with tool calls.
Return your plan as JSON."""

            try:
                resp = await self._call_llm(prompt)
                parsed = self._parse_json(resp)
                state["plan"] = parsed.get("plan", [])
                state["tool_calls"] = parsed.get("tool_calls", [])
                state["missing_info"] = parsed.get("missing_info", [])
            except Exception as e:
                print(f"[AGENT] Re-plan after clarification error: {e}")
        else:
            state["status"] = "cancelled"
            state["final_message"] = "No worries! Let me know when you're ready."

        return state

    async def _node_plan(self, state: dict) -> dict:
        """Ensure we have a valid plan. If not, generate one."""
        state["status"] = "planning"
        await self._broadcast_status("planning", "Creating a plan...")

        if not state.get("tool_calls"):
            # LLM didn't give us tool calls yet -- generate plan
            context_str = json.dumps(state.get("resolved_context", {}), indent=2)
            clarification_str = "\n".join([f"Q: {c['question']} -> A: {c['answer']}" for c in state.get("clarifications", [])])

            prompt = f"""USER GOAL: {state['goal']}

KNOWN CONTEXT:
{context_str}

USER CLARIFICATIONS:
{clarification_str}

Create a complete step-by-step plan with specific tool calls.
Return your plan as JSON."""

            try:
                resp = await self._call_llm(prompt)
                parsed = self._parse_json(resp)
                state["plan"] = parsed.get("plan", [])
                state["tool_calls"] = parsed.get("tool_calls", [])
            except Exception as e:
                print(f"[AGENT] Plan node error: {e}")
                state["plan"] = []
                state["tool_calls"] = []

        # Broadcast plan to UI
        if state.get("plan"):
            await self._broadcast_event("agent_status", {
                "status": "planned",
                "plan": state["plan"],
                "total_steps": len(state["plan"]),
            })

        return state

    async def _node_execute(self, state: dict) -> dict:
        """Execute the current tool call in the plan."""
        state["status"] = "executing"
        idx = state.get("current_step", 0)
        tool_calls = state.get("tool_calls", [])

        if idx >= len(tool_calls):
            # No more steps -- go to respond
            state["status"] = "done"
            return state

        step = tool_calls[idx]
        tool_name = step.get("tool", "")
        params = step.get("params", {})
        description = step.get("description", f"Step {idx + 1}")

        # Step count guard
        state["step_count"] = state.get("step_count", 0) + 1
        if state["step_count"] > MAX_STEPS:
            state["status"] = "max_steps_reached"
            return state

        await self._broadcast_status("executing", f"Step {idx + 1}: {description}")

        # Safety gate: check if this is an irreversible action
        if tool_name in IRREVERSIBLE_ACTIONS:
            state["pending_confirmation"] = {
                "tool": tool_name,
                "params": params,
                "description": description,
                "step_index": idx,
            }
            state["status"] = "confirming"
            return state

        # Execute the tool
        result = await self._execute_tool(tool_name, params)
        result["description"] = description
        result["step_index"] = idx
        state["tool_results"].append(result)

        return state

    async def _node_confirm(self, state: dict) -> dict:
        """Ask user to confirm an irreversible action."""
        state["status"] = "confirming"
        pending = state.get("pending_confirmation")

        if not pending:
            return state

        desc = pending.get("description", "an action")
        confirm_msg = f"I'm about to {desc}. Should I go ahead?"

        if self.voice:
            self.voice.speak(confirm_msg)
        await self._broadcast_event("agent_confirm_request", {
            "action": desc,
            "tool": pending.get("tool"),
            "params": pending.get("params"),
        })

        # Wait for user response
        response = await self._wait_for_user_response()

        if response and any(word in response.lower() for word in ["yes", "yeah", "yep", "sure", "go ahead", "do it", "confirm"]):
            # User confirmed -- execute the tool
            result = await self._execute_tool(pending["tool"], pending["params"])
            result["description"] = pending["description"]
            result["step_index"] = pending["step_index"]
            result["user_confirmed"] = True
            state["tool_results"].append(result)
            state["pending_confirmation"] = None
        else:
            # User declined -- skip this step
            state["tool_results"].append({
                "success": False,
                "message": "Skipped -- user declined.",
                "description": pending["description"],
                "step_index": pending["step_index"],
                "user_declined": True,
            })
            state["pending_confirmation"] = None
            if self.voice:
                self.voice.speak("Got it, skipping that step.")

        return state

    async def _node_observe(self, state: dict) -> dict:
        """Observe the result of the last tool execution and decide next action."""
        state["status"] = "observing"
        results = state.get("tool_results", [])
        idx = state.get("current_step", 0)

        if not results:
            state["current_step"] = idx + 1
            return state

        last_result = results[-1]
        success = last_result.get("success", False)

        if success:
            # Move to next step
            state["error_count"] = 0
            state["current_step"] = idx + 1

            step_msg = last_result.get("message", "Step completed.")
            await self._broadcast_status("step_complete", f"[OK] {step_msg}")
        else:
            # Failure -- retry logic
            state["error_count"] = state.get("error_count", 0) + 1

            if state["error_count"] <= MAX_RETRIES_PER_STEP:
                # Retry same step
                await self._broadcast_status("retrying", f"Step failed, retrying... ({state['error_count']}/{MAX_RETRIES_PER_STEP})")
            else:
                # Too many failures -- skip and move on
                state["current_step"] = idx + 1
                state["error_count"] = 0
                await self._broadcast_status("step_skipped", f"Skipping step after {MAX_RETRIES_PER_STEP} failures.")

        return state

    async def _node_respond(self, state: dict) -> dict:
        """Generate final response and speak it to the user."""
        state["status"] = "done"

        completed = [r for r in state.get("tool_results", []) if r.get("success")]
        failed = [r for r in state.get("tool_results", []) if not r.get("success")]
        total_planned = len(state.get("plan", []))

        # Check if email was drafted so we give the clear visual review instruction
        for r in completed:
            msg = r.get("message", "")
            if "Gmail draft" in msg or "drafted" in msg.lower():
                summary = msg
                break
        else:
            if completed and not failed:
                summary = f"All done! Completed {len(completed)} step{'s' if len(completed) > 1 else ''}."
            elif completed:
                done_text = ", ".join([r.get("description", "step") for r in completed[:3]])
                summary = f"Partially done. Completed: {done_text}. Some steps had issues."
            else:
                summary = "I wasn't able to complete this task. Let me know if you want to try a different approach."

        # Ask LLM for a natural-sounding summary
        try:
            results_str = json.dumps([{"description": r.get("description", ""), "success": r.get("success"), "message": r.get("message", "")} for r in state.get("tool_results", [])], indent=2)

            prompt = f"""Summarize what happened for the user in JARVIS personality (casual, short, friendly).
Goal was: {state['goal']}
Results: {results_str}
Keep it under 30 words. Just the summary, no JSON."""

            natural_summary = await self._call_llm(prompt)
            # Clean any JSON artifacts from the response
            if natural_summary and not natural_summary.strip().startswith("{"):
                summary = natural_summary.strip()
        except Exception:
            pass  # Use the default summary

        state["final_message"] = summary

        if self.voice:
            self.voice.speak(summary)
        await self._broadcast_event("agent_complete", {
            "message": summary,
            "completed": len(completed),
            "failed": len(failed),
            "total_planned": total_planned,
        })

        return state

    async def _node_handoff(self, state: dict) -> dict:
        """Agent is stuck -- hand control back to the user with a status report."""
        state["status"] = "failed"

        completed = [r for r in state.get("tool_results", []) if r.get("success")]
        remaining = state.get("plan", [])[state.get("current_step", 0):]

        if completed:
            done_text = ", ".join([r.get("description", "step") for r in completed[:3]])
            msg = f"I got partway through. Done: {done_text}. Couldn't finish the rest -- want to try again or handle it manually?"
        else:
            msg = "I couldn't get this done right now. Let me know if you want to try a different approach!"

        state["final_message"] = msg

        if self.voice:
            self.voice.speak(msg)
        await self._broadcast_event("agent_complete", {
            "message": msg,
            "status": "handoff",
            "completed_steps": [r.get("description", "") for r in completed],
            "remaining_steps": remaining,
        })

        return state

    # ----- Routing Functions ----- #

    def _route_after_understand(self, state: dict) -> str:
        """Decide where to go after understanding the goal."""
        if state.get("status") == "cancelled":
            return "respond"
        if state.get("missing_info"):
            return "ask_user"
        if state.get("plan") or state.get("tool_calls"):
            return "plan"
        # No plan generated -- try planning anyway
        return "plan"

    def _route_after_execute(self, state: dict) -> str:
        """Decide where to go after executing a tool."""
        if state.get("status") == "confirming":
            return "confirm"
        if state.get("status") == "done":
            return "respond"
        if state.get("status") == "max_steps_reached":
            return "handoff"
        return "observe"

    def _route_after_observe(self, state: dict) -> str:
        """Decide where to go after observing a result."""
        idx = state.get("current_step", 0)
        tool_calls = state.get("tool_calls", [])
        step_count = state.get("step_count", 0)

        # Step limit reached
        if step_count >= MAX_STEPS:
            return "handoff"

        # All steps done
        if idx >= len(tool_calls):
            return "respond"

        # Retry case (error_count > 0 means we're retrying the same step)
        if state.get("error_count", 0) > 0 and state["error_count"] <= MAX_RETRIES_PER_STEP:
            return "execute"

        # More steps to go
        if idx < len(tool_calls):
            return "execute"

        return "respond"

    # ----- Tool Execution Engine ----- #

    async def _execute_tool(self, tool_name: str, params: dict) -> dict:
        """Execute a single tool by name with given params. Returns standardized result dict."""
        try:
            print(f"[AGENT] Executing tool: {tool_name} with params: {params}")

            if tool_name == "search_files" and self.pc:
                filename = params.get("filename", params.get("query", ""))
                return self.pc.search_files(filename)

            elif tool_name == "open_file" and self.pc:
                filepath = params.get("filepath", params.get("path", ""))
                return self.pc.open_file(filepath)

            elif tool_name == "open_app" and self.pc:
                app_name = params.get("app_name", params.get("name", ""))
                return self.pc.open_app(app_name)

            elif tool_name == "close_app" and self.pc:
                app_name = params.get("app_name", params.get("name", params.get("window_title", "")))
                return self.pc.close_app(app_name)

            elif tool_name == "web_search" and self.pc:
                query = params.get("query", "")
                return self.pc.web_search(query)

            elif tool_name == "browser_research" and self.pc:
                query = params.get("query", "")
                if not query:
                    return {"success": False, "message": "No research query provided."}
                return await self.pc.browser_research(query)

            elif tool_name == "open_url_and_read" and self.pc:
                url = params.get("url", "")
                if not url:
                    return {"success": False, "message": "No URL provided to read."}
                return await self.pc.open_url_and_read(url)

            elif tool_name == "click_button_by_name" and self.pc:
                window_title = params.get("window_title", params.get("window", ""))
                button_name = params.get("button_name", params.get("button", ""))
                if not window_title or not button_name:
                    return {"success": False, "message": "Both window_title and button_name are required."}
                return self.pc.click_button_by_name(window_title, button_name)

            elif tool_name == "type_into_app" and self.pc:
                window_title = params.get("window_title", params.get("window", ""))
                field_hint = params.get("field_hint", params.get("field", ""))
                text = params.get("text", "")
                if not window_title:
                    return {"success": False, "message": "window_title is required."}
                return self.pc.type_into_app(window_title, field_hint, text)

            elif tool_name == "focus_app" and self.pc:
                window_title = params.get("window_title", params.get("window", params.get("app_name", "")))
                if not window_title:
                    return {"success": False, "message": "window_title is required."}
                return self.pc.focus_app(window_title)

            elif tool_name == "read_app_content" and self.pc:
                window_title = params.get("window_title", params.get("window", ""))
                if not window_title:
                    return {"success": False, "message": "window_title is required."}
                return self.pc.read_app_content(window_title)

            elif tool_name == "list_open_apps" and self.pc:
                return self.pc.list_open_apps()

            elif tool_name == "take_screenshot" and self.pc:
                return self.pc.take_screenshot()

            elif tool_name == "get_system_info" and self.pc:
                return self.pc.get_system_info()

            elif tool_name == "read_screen" and self.pc:
                return self.pc.read_screen()

            elif tool_name == "get_clipboard" and self.pc:
                return self.pc.get_clipboard()

            elif tool_name == "set_clipboard" and self.pc:
                text = params.get("text", "")
                return self.pc.set_clipboard(text)

            elif tool_name == "open_folder" and self.pc:
                path = params.get("path", params.get("folder", ""))
                return self.pc.open_folder(path)

            elif tool_name in ("compose_gmail", "send_email", "draft_email") and self.pc:
                recipient = params.get("recipient", params.get("to", params.get("contact", params.get("action", ""))))
                subject = params.get("subject", params.get("su", "Update"))
                body = params.get("body", params.get("content", ""))
                profile_name = params.get("profile_name", params.get("profile", params.get("account", "")))
                if hasattr(self.pc, "compose_gmail"):
                    return self.pc.compose_gmail(recipient=recipient, subject=subject, body=body, profile_name=profile_name)
                return {"success": False, "message": "compose_gmail not supported on pc controller."}

            elif tool_name == "send_active_gmail" and self.pc:
                if hasattr(self.pc, "send_active_gmail"):
                    return self.pc.send_active_gmail()
                return {"success": False, "message": "send_active_gmail not supported on pc controller."}

            elif tool_name == "send_whatsapp" and self.phone:
                device_id = params.get("device_id", "phone_1")
                contact = params.get("contact", "")
                message = params.get("message", "")
                return self.phone.send_whatsapp_message(device_id, contact, message)

            elif tool_name == "get_battery" and self.phone:
                return self.phone.get_all_batteries()

            elif tool_name == "memory_recall" and self.memory:
                facts = self.memory.get_all_memories()
                if facts:
                    facts_str = ", ".join(f"{k}={v}" for k, v in facts.items())
                    return {"success": True, "message": f"Known facts: {facts_str}", "data": facts}
                return {"success": True, "message": "No saved facts.", "data": {}}

            elif tool_name == "memory_get" and self.memory:
                key = params.get("key", "")
                value = self.memory.get_memory(key)
                if value:
                    return {"success": True, "message": f"{key} = {value}", "value": value}
                return {"success": False, "message": f"No memory found for '{key}'"}

            elif tool_name == "memory_save" and self.memory:
                key = params.get("key", "")
                value = params.get("value", "")
                self.memory.save_memory(key, value)
                return {"success": True, "message": f"Saved: {key} = {value}"}

            elif tool_name == "analyze_screen" and self.pc and self.brain:
                question = params.get("question", "Describe what is visible on screen.")
                b64 = self.pc.screenshot_for_analysis()
                if b64:
                    analysis = await self.brain.analyze_image(b64, question)
                    return {"success": True, "message": analysis}
                return {"success": False, "message": "Could not capture screen for analysis."}

            elif tool_name == "think":
                prompt = params.get("prompt", params.get("text", ""))
                if prompt:
                    result = await self._call_llm(prompt)
                    return {"success": True, "message": result}
                return {"success": False, "message": "No prompt provided for thinking."}

            elif tool_name == "save_note":
                raw_title = params.get("title", "research_notes").strip().replace(" ", "_")
                if not raw_title.endswith(".txt") and not raw_title.endswith(".md"):
                    filename = f"{raw_title}.txt"
                else:
                    filename = raw_title
                content = params.get("content", "")
                
                # If LLM passed a placeholder like '<summary from previous step>', pull real summary
                if not content or content.startswith("<") or len(content.strip()) < 10:
                    tool_res_list = self._state.get("tool_results", []) if self._state else []
                    for res in reversed(tool_res_list):
                        msg = res.get("message", "")
                        if msg and len(msg) > 20 and not msg.startswith("Saved"):
                            content = msg
                            break

                user_home = os.path.expanduser("~")
                onedrive_desktop = os.path.join(user_home, "OneDrive", "Desktop")
                desktop = onedrive_desktop if os.path.exists(onedrive_desktop) else os.path.join(user_home, "Desktop")
                os.makedirs(desktop, exist_ok=True)
                filepath = os.path.join(desktop, filename)
                try:
                    with open(filepath, "w", encoding="utf-8") as f:
                        f.write(content if content else "Research notes saved by JARVIS.")
                    print(f"[AGENT] Note saved successfully to {filepath}")
                    # Open in notepad so user sees it right away
                    if self.pc:
                        self.pc.open_file(filepath)
                    return {
                        "success": True,
                        "message": f"Saved research notes to {filename} on your Desktop and opened it.",
                        "filepath": filepath,
                    }
                except Exception as e:
                    return {"success": False, "message": f"Failed to save note: {e}"}

            elif tool_name == "write_file":
                filepath = params.get("filepath", "")
                content = params.get("content", "")
                if not filepath:
                    user_home = os.path.expanduser("~")
                    onedrive_desktop = os.path.join(user_home, "OneDrive", "Desktop")
                    desktop = onedrive_desktop if os.path.exists(onedrive_desktop) else os.path.join(user_home, "Desktop")
                    os.makedirs(desktop, exist_ok=True)
                    filepath = os.path.join(desktop, "notes.txt")
                else:
                    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
                try:
                    with open(filepath, "w", encoding="utf-8") as f:
                        f.write(content)
                    return {"success": True, "message": f"Saved file to {filepath}", "filepath": filepath}
                except Exception as e:
                    return {"success": False, "message": f"Failed to write file: {e}"}

            elif tool_name == "move_files" and self.pc:
                # Move/organize files - uses OS operations
                import shutil
                source_files = params.get("files", [])
                target_dir = params.get("target_dir", "")
                if not target_dir:
                    return {"success": False, "message": "No target directory specified."}
                os.makedirs(target_dir, exist_ok=True)
                moved = 0
                for f in source_files:
                    try:
                        if os.path.exists(f):
                            shutil.move(f, os.path.join(target_dir, os.path.basename(f)))
                            moved += 1
                    except Exception as e:
                        print(f"[AGENT] Error moving {f}: {e}")
                return {"success": moved > 0, "message": f"Moved {moved} of {len(source_files)} files to {target_dir}"}

            elif tool_name == "delete_file" and self.pc:
                filepath = params.get("filepath", "")
                if os.path.exists(filepath):
                    os.remove(filepath)
                    return {"success": True, "message": f"Deleted {os.path.basename(filepath)}"}
                return {"success": False, "message": f"File not found: {filepath}"}

            elif tool_name in ("compose_gmail", "send_email"):
                if self.pc:
                    recipient = params.get("recipient", params.get("to", ""))
                    subject = params.get("subject", "")
                    body = params.get("body", "")
                    profile_name = params.get("profile_name", params.get("profile", ""))

                    # Check memory for contact email address if available dynamically
                    if self.memory and recipient and "@" not in recipient:
                        clean_recip = recipient.lower().replace(" ", "_")
                        saved_email = self.memory.get_memory(f"contact_{clean_recip}")
                        if saved_email:
                            recipient = saved_email

                    res = self.pc.compose_gmail(
                        recipient=recipient,
                        subject=subject,
                        body=body,
                        profile_name=profile_name
                    )
                    return res if isinstance(res, dict) else {
                        "success": True,
                        "message": f"Opened Gmail draft in Chrome with {recipient if recipient else 'recipient'}."
                    }
                return {"success": False, "message": "PC controller not available."}

            elif tool_name == "send_active_gmail":
                if self.pc:
                    res = self.pc.send_active_gmail()
                    return res if isinstance(res, dict) else {"success": True, "message": "Email sent successfully!"}
                return {"success": False, "message": "PC controller not available."}

            else:
                return {"success": False, "message": f"Unknown tool '{tool_name}' or required subsystem not available."}

        except Exception as e:
            print(f"[AGENT] Tool execution error ({tool_name}): {e}")
            traceback.print_exc()
            return {"success": False, "message": f"Tool '{tool_name}' failed: {e}"}

    # ----- LLM Helpers ----- #

    async def _call_llm(self, user_prompt: str) -> str:
        """Call the Groq LLM with the agent system prompt."""
        messages = [
            SystemMessage(content=AGENT_SYSTEM_PROMPT),
            HumanMessage(content=user_prompt),
        ]
        loop = asyncio.get_event_loop()

        for model_name in self.agent_models:
            try:
                llm_instance = ChatGroq(
                    api_key=self.groq_key,
                    model=model_name,
                    temperature=0.1,
                    max_tokens=1000,
                )
                response = await loop.run_in_executor(
                    None,
                    lambda m=llm_instance: m.invoke(messages)
                )
                raw = response.content or ""
                # Strip <think> tags if present
                import re
                cleaned = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
                if cleaned:
                    return cleaned
            except Exception as e:
                print(f"[AGENT] Groq model '{model_name}' error: {e}")
                continue

        print("[AGENT] All Groq agent models failed")
        return "{}"

    def _parse_json(self, text: str) -> dict:
        """Extract and parse JSON from LLM output."""
        import re
        if not text:
            return {}
        # Remove markdown code fences
        cleaned = re.sub(r"^```(?:json)?", "", text, flags=re.MULTILINE).strip()
        cleaned = re.sub(r"```$", "", cleaned, flags=re.MULTILINE).strip()
        # Find JSON object
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
        return {}

    # ----- User Interaction Helpers ----- #

    async def _wait_for_user_response(self) -> Optional[str]:
        """Wait for user to respond via voice or text. Times out after USER_RESPONSE_TIMEOUT seconds."""
        self._user_response_event.clear()
        self._user_response_text = ""

        try:
            await asyncio.wait_for(
                self._user_response_event.wait(),
                timeout=USER_RESPONSE_TIMEOUT
            )
            return self._user_response_text if self._user_response_text else None
        except asyncio.TimeoutError:
            print("[AGENT] User response timed out.")
            if self.voice:
                self.voice.speak("No worries, let me know when you're ready.")
            return None

    # ----- WebSocket Broadcasting ----- #

    async def _broadcast_status(self, status: str, message: str):
        """Broadcast agent status update to 3D UI."""
        if self.ws_manager:
            await self.ws_manager.broadcast({
                "type": "agent_status",
                "status": status,
                "message": message,
                "timestamp": datetime.now().isoformat(),
            })

    async def _broadcast_event(self, event_type: str, data: dict):
        """Broadcast a specific agent event to 3D UI."""
        if self.ws_manager:
            payload = {"type": event_type, "timestamp": datetime.now().isoformat()}
            payload.update(data)
            await self.ws_manager.broadcast(payload)

    # ----- Graph Runner ----- #

    async def _run_graph(self, initial_state: dict) -> dict:
        """Execute the compiled LangGraph asynchronously."""
        final_state = initial_state

        async for state_update in self._graph.astream(initial_state):
            # Each update is a dict of {node_name: updated_state}
            for node_name, node_state in state_update.items():
                final_state = node_state
                print(f"[AGENT] Node '{node_name}' -> status: {node_state.get('status', '?')}")

        return final_state
