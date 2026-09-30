from __future__ import annotations

import os
import asyncio
import traceback
from typing import Optional
from datetime import datetime


# Guard import — JARVIS boots even if Playwright is not installed
try:
    from playwright.async_api import async_playwright, Browser, BrowserContext, Page
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    Browser = BrowserContext = Page = object  # type fallback
    print("[BROWSER] Playwright not installed -- browser controller disabled")
    print("[BROWSER] Install with: pip install playwright && playwright install chromium")



class BrowserController:
    """
    Async browser controller using Playwright.
    Connects to the user's existing Chrome/Edge profile so JARVIS inherits
    logged-in sessions (Gmail, LinkedIn, YouTube, WhatsApp Web, etc.).
    """

    def __init__(self, ws_manager=None, headless: bool = True, page_timeout: int = 15000):
        self.ws_manager = ws_manager
        self.headless = headless
        self.page_timeout = page_timeout  # milliseconds

        # Lazy-init state — browser not launched until first use
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._initialized = False
        self._init_lock = asyncio.Lock()

        # Track availability reason
        self._unavailable_reason = None if PLAYWRIGHT_AVAILABLE else "Playwright not installed"

        if PLAYWRIGHT_AVAILABLE:
            print("[BROWSER] BrowserController created (lazy init — browser not launched yet)")
        else:
            print(f"[BROWSER] BrowserController DISABLED: {self._unavailable_reason}")

    # ------------------------------------------------------------------ #
    #  Lazy Initialization
    # ------------------------------------------------------------------ #

    async def _ensure_browser(self) -> bool:
        """Launch browser on first use. Returns True if ready, False otherwise."""
        if self._initialized:
            return True

        if not PLAYWRIGHT_AVAILABLE:
            return False

        async with self._init_lock:
            # Double-check after acquiring lock
            if self._initialized:
                return True

            try:
                await self._broadcast_status("initializing", "Launching browser engine...")
                self._playwright = await async_playwright().start()

                # Detect user's Chrome/Edge profile directory
                user_data_dir = self._find_chrome_profile()

                if user_data_dir:
                    print(f"[BROWSER] Using Chrome profile: {user_data_dir}")
                    # Launch persistent context that shares the user's login sessions
                    self._context = await self._playwright.chromium.launch_persistent_context(
                        user_data_dir=user_data_dir,
                        headless=self.headless,
                        args=[
                            "--disable-blink-features=AutomationControlled",
                            "--no-first-run",
                            "--disable-extensions",
                            "--disable-default-apps",
                        ],
                        ignore_default_args=["--enable-automation"],
                        viewport={"width": 1280, "height": 900},
                    )
                    self._browser = None  # persistent context owns the browser
                else:
                    print("[BROWSER] No Chrome profile found — using fresh browser context")
                    self._browser = await self._playwright.chromium.launch(
                        headless=self.headless,
                        args=["--disable-blink-features=AutomationControlled"],
                    )
                    self._context = await self._browser.new_context(
                        viewport={"width": 1280, "height": 900},
                    )

                self._initialized = True
                await self._broadcast_status("ready", "Browser engine ready")
                print("[BROWSER] Browser initialized successfully")
                return True

            except Exception as e:
                self._unavailable_reason = str(e)
                print(f"[BROWSER] Initialization failed: {e}")
                traceback.print_exc()
                await self._broadcast_status("error", f"Browser init failed: {e}")
                # Clean up partial state
                await self._cleanup_on_error()
                return False

    async def _cleanup_on_error(self):
        """Clean up partial init state on error."""
        try:
            if self._context:
                await self._context.close()
        except Exception:
            pass
        try:
            if self._browser:
                await self._browser.close()
        except Exception:
            pass
        try:
            if self._playwright:
                await self._playwright.stop()
        except Exception:
            pass
        self._context = None
        self._browser = None
        self._playwright = None
        self._initialized = False

    def _find_chrome_profile(self) -> Optional[str]:
        """Auto-detect Chrome/Edge user data directory on Windows."""
        local_app_data = os.environ.get("LOCALAPPDATA", "")
        if not local_app_data:
            return None

        candidates = [
            os.path.join(local_app_data, "Google", "Chrome", "User Data"),
            os.path.join(local_app_data, "Microsoft", "Edge", "User Data"),
        ]

        for path in candidates:
            if os.path.isdir(path):
                # Verify it has a Default profile
                default_profile = os.path.join(path, "Default")
                if os.path.isdir(default_profile):
                    return path

        return None

    def _not_available_result(self) -> dict:
        """Standard error response when browser is not available."""
        reason = self._unavailable_reason or "Browser controller not initialized"
        return {"success": False, "message": f"Browser controller not available: {reason}"}

    # ------------------------------------------------------------------ #
    #  Helper: get a new tab
    # ------------------------------------------------------------------ #

    async def _new_page(self) -> Optional[Page]:
        """Create a new page (tab) in the browser context."""
        if not self._context:
            return None
        page = await self._context.new_page()
        page.set_default_timeout(self.page_timeout)
        page.set_default_navigation_timeout(self.page_timeout)
        return page

    # ------------------------------------------------------------------ #
    #  WebSocket Broadcasting
    # ------------------------------------------------------------------ #

    async def _broadcast_status(self, status: str, message: str):
        """Broadcast browser operation status to the UI."""
        if self.ws_manager:
            try:
                await self.ws_manager.broadcast({
                    "type": "agent_status",
                    "status": status,
                    "message": message,
                    "timestamp": datetime.now().isoformat(),
                })
            except Exception:
                pass  # Don't let broadcast failures break browser operations

    # ================================================================== #
    #                       PUBLIC API METHODS                             #
    # ================================================================== #

    async def open_url(self, url: str) -> dict:
        """Open a URL in a new tab and wait for page load."""
        if not await self._ensure_browser():
            return self._not_available_result()

        await self._broadcast_status("executing", f"Opening {url[:60]}...")

        page = None
        try:
            page = await self._new_page()
            if not page:
                return {"success": False, "message": "Could not create new browser tab"}

            await page.goto(url, wait_until="domcontentloaded")
            title = await page.title()

            await self._broadcast_status("complete", f"Opened: {title[:50]}")
            return {
                "success": True,
                "message": f"Opened '{title}' successfully",
                "title": title,
                "url": page.url,
            }
        except Exception as e:
            await self._broadcast_status("error", f"Failed to open URL: {e}")
            return {"success": False, "message": f"Failed to open URL: {e}"}
        finally:
            if page:
                try:
                    await page.close()
                except Exception:
                    pass

    async def search_google(self, query: str) -> dict:
        """
        Search Google and extract top 5 results with titles, URLs, and snippets.
        """
        if not await self._ensure_browser():
            return self._not_available_result()

        await self._broadcast_status("executing", f"Searching Google: '{query[:40]}'...")

        page = None
        try:
            page = await self._new_page()
            if not page:
                return {"success": False, "message": "Could not create new browser tab"}

            import urllib.parse
            search_url = f"https://www.google.com/search?q={urllib.parse.quote(query)}"
            await page.goto(search_url, wait_until="domcontentloaded")

            # Wait for search results to appear
            try:
                await page.wait_for_selector("div#search", timeout=8000)
            except Exception:
                pass  # Results might load differently

            # Extract search results
            results = await page.evaluate("""() => {
                const items = [];
                // Standard Google result selectors
                const resultElements = document.querySelectorAll('div.g, div[data-sokoban-container]');
                for (const el of resultElements) {
                    if (items.length >= 5) break;
                    const linkEl = el.querySelector('a[href^="http"]');
                    const titleEl = el.querySelector('h3');
                    const snippetEl = el.querySelector('div[data-sncf], div.VwiC3b, span.aCOpRe, div[style*="-webkit-line-clamp"]');
                    if (linkEl && titleEl) {
                        items.push({
                            title: titleEl.innerText || '',
                            url: linkEl.href || '',
                            snippet: snippetEl ? snippetEl.innerText.substring(0, 200) : ''
                        });
                    }
                }
                return items;
            }""")

            await self._broadcast_status("complete", f"Found {len(results)} results for '{query[:30]}'")

            if results:
                return {
                    "success": True,
                    "message": f"Found {len(results)} Google results for '{query}'",
                    "results": results,
                    "query": query,
                }
            else:
                return {
                    "success": True,
                    "message": f"Search completed but couldn't extract structured results for '{query}'",
                    "results": [],
                    "query": query,
                }
        except Exception as e:
            await self._broadcast_status("error", f"Google search failed: {e}")
            return {"success": False, "message": f"Google search failed: {e}"}
        finally:
            if page:
                try:
                    await page.close()
                except Exception:
                    pass

    async def extract_page_text(self, url: str, max_chars: int = 3000) -> dict:
        """
        Open a URL, strip HTML/scripts, return clean readable text.
        This is the agent's primary tool for actually reading web pages.
        """
        if not await self._ensure_browser():
            return self._not_available_result()

        await self._broadcast_status("executing", f"Reading page content: {url[:50]}...")

        page = None
        try:
            page = await self._new_page()
            if not page:
                return {"success": False, "message": "Could not create new browser tab"}

            await page.goto(url, wait_until="domcontentloaded")

            # Wait a bit for dynamic content to render
            try:
                await page.wait_for_load_state("networkidle", timeout=5000)
            except Exception:
                pass  # Page might not reach networkidle, that's ok

            title = await page.title()

            # Extract clean text — remove scripts, styles, nav, footer, etc.
            text = await page.evaluate("""(maxChars) => {
                // Remove non-content elements
                const removeSelectors = [
                    'script', 'style', 'noscript', 'iframe', 'svg',
                    'nav', 'footer', 'header',
                    '[role="navigation"]', '[role="banner"]', '[role="contentinfo"]',
                    '.cookie-banner', '.ad', '.advertisement', '.sidebar',
                    '#cookie-consent', '#ad-container'
                ];
                removeSelectors.forEach(sel => {
                    document.querySelectorAll(sel).forEach(el => el.remove());
                });

                // Try to find main content area first
                const mainSelectors = [
                    'article', 'main', '[role="main"]',
                    '.post-content', '.article-body', '.entry-content',
                    '#content', '#main-content', '.content'
                ];
                let contentEl = null;
                for (const sel of mainSelectors) {
                    contentEl = document.querySelector(sel);
                    if (contentEl && contentEl.innerText.trim().length > 100) break;
                    contentEl = null;
                }

                const textSource = contentEl || document.body;
                let text = textSource.innerText || '';

                // Clean up whitespace
                text = text.replace(/\\n{3,}/g, '\\n\\n').trim();

                return text.substring(0, maxChars);
            }""", max_chars)

            await self._broadcast_status("complete", f"Extracted {len(text)} chars from {title[:40]}")

            return {
                "success": True,
                "message": f"Extracted content from '{title}'",
                "title": title,
                "url": url,
                "text": text,
                "char_count": len(text),
            }
        except Exception as e:
            await self._broadcast_status("error", f"Page extraction failed: {e}")
            return {"success": False, "message": f"Failed to extract page text: {e}"}
        finally:
            if page:
                try:
                    await page.close()
                except Exception:
                    pass

    async def search_and_read(self, query: str, max_results: int = 3) -> dict:
        """
        Search Google, open top results, extract text from each.
        Returns combined research-ready text. This is the agent's research tool.
        """
        if not await self._ensure_browser():
            return self._not_available_result()

        await self._broadcast_status("executing", f"Researching: '{query[:40]}'...")

        # Step 1: Search Google
        search_result = await self.search_google(query)
        if not search_result.get("success") or not search_result.get("results"):
            return {
                "success": False,
                "message": f"Could not find search results for '{query}'",
            }

        results = search_result["results"][:max_results]
        combined_text = []

        # Step 2: Extract text from each result
        for i, result in enumerate(results):
            url = result.get("url", "")
            title = result.get("title", f"Result {i+1}")

            if not url:
                continue

            await self._broadcast_status("executing", f"Reading ({i+1}/{len(results)}): {title[:40]}...")

            extraction = await self.extract_page_text(url, max_chars=2000)
            if extraction.get("success") and extraction.get("text"):
                combined_text.append(
                    f"--- Source {i+1}: {title} ---\n"
                    f"URL: {url}\n"
                    f"{extraction['text']}\n"
                )

        if combined_text:
            full_text = "\n".join(combined_text)
            await self._broadcast_status("complete", f"Research complete — read {len(combined_text)} sources")
            return {
                "success": True,
                "message": f"Researched '{query}' — extracted content from {len(combined_text)} sources",
                "text": full_text,
                "sources": [r.get("url") for r in results[:len(combined_text)]],
                "source_count": len(combined_text),
            }
        else:
            await self._broadcast_status("complete", "Research complete but no text extracted")
            return {
                "success": True,
                "message": f"Searched for '{query}' but couldn't extract readable content from the results",
                "text": "",
                "sources": [],
                "source_count": 0,
            }

    async def fill_and_submit(self, url: str, fields: dict, submit_selector: str) -> dict:
        """
        Navigate to URL, fill form fields by placeholder/label, click submit.
        fields: {"placeholder_or_label": "value_to_fill", ...}
        """
        if not await self._ensure_browser():
            return self._not_available_result()

        await self._broadcast_status("executing", f"Filling form at {url[:50]}...")

        page = None
        try:
            page = await self._new_page()
            if not page:
                return {"success": False, "message": "Could not create new browser tab"}

            await page.goto(url, wait_until="domcontentloaded")

            filled_count = 0
            for field_key, value in fields.items():
                try:
                    # Try by placeholder first
                    input_el = page.locator(f'input[placeholder*="{field_key}" i], textarea[placeholder*="{field_key}" i]').first
                    if await input_el.count() > 0:
                        await input_el.fill(str(value))
                        filled_count += 1
                        continue
                except Exception:
                    pass

                try:
                    # Try by associated label
                    label = page.locator(f'label:has-text("{field_key}")').first
                    if await label.count() > 0:
                        for_attr = await label.get_attribute("for")
                        if for_attr:
                            await page.locator(f"#{for_attr}").fill(str(value))
                            filled_count += 1
                            continue
                except Exception:
                    pass

                try:
                    # Try by name attribute
                    name_el = page.locator(f'input[name*="{field_key}" i], textarea[name*="{field_key}" i]').first
                    if await name_el.count() > 0:
                        await name_el.fill(str(value))
                        filled_count += 1
                except Exception:
                    pass

            # Click submit
            try:
                await page.locator(submit_selector).first.click()
                await page.wait_for_load_state("domcontentloaded", timeout=8000)
            except Exception as e:
                return {
                    "success": False,
                    "message": f"Filled {filled_count} fields but submit failed: {e}",
                    "filled_count": filled_count,
                }

            await self._broadcast_status("complete", f"Form submitted — filled {filled_count} fields")
            return {
                "success": True,
                "message": f"Form submitted successfully. Filled {filled_count} of {len(fields)} fields.",
                "filled_count": filled_count,
                "url": page.url,
            }
        except Exception as e:
            await self._broadcast_status("error", f"Form fill failed: {e}")
            return {"success": False, "message": f"Form fill failed: {e}"}
        finally:
            if page:
                try:
                    await page.close()
                except Exception:
                    pass

    async def get_page_title_and_text(self, url: str) -> dict:
        """
        Lightweight: get just the title and first 1500 chars of visible text.
        Faster than full extract_page_text for quick checks.
        """
        if not await self._ensure_browser():
            return self._not_available_result()

        await self._broadcast_status("executing", f"Quick read: {url[:50]}...")

        page = None
        try:
            page = await self._new_page()
            if not page:
                return {"success": False, "message": "Could not create new browser tab"}

            await page.goto(url, wait_until="domcontentloaded")
            title = await page.title()

            text = await page.evaluate("""() => {
                document.querySelectorAll('script, style, noscript, iframe, svg, nav, footer').forEach(el => el.remove());
                let text = document.body.innerText || '';
                text = text.replace(/\\n{3,}/g, '\\n\\n').trim();
                return text.substring(0, 1500);
            }""")

            await self._broadcast_status("complete", f"Read: {title[:40]}")
            return {
                "success": True,
                "message": f"Page title: '{title}'",
                "title": title,
                "url": url,
                "text": text,
            }
        except Exception as e:
            await self._broadcast_status("error", f"Quick read failed: {e}")
            return {"success": False, "message": f"Failed to read page: {e}"}
        finally:
            if page:
                try:
                    await page.close()
                except Exception:
                    pass

    async def close(self) -> None:
        """Close the browser instance cleanly."""
        print("[BROWSER] Closing browser controller...")
        try:
            if self._context:
                await self._context.close()
        except Exception as e:
            print(f"[BROWSER] Context close error: {e}")
        try:
            if self._browser:
                await self._browser.close()
        except Exception as e:
            print(f"[BROWSER] Browser close error: {e}")
        try:
            if self._playwright:
                await self._playwright.stop()
        except Exception as e:
            print(f"[BROWSER] Playwright stop error: {e}")

        self._context = None
        self._browser = None
        self._playwright = None
        self._initialized = False
        print("[BROWSER] Browser controller closed")
