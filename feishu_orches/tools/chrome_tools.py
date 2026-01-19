"""
Chrome Browser Automation using pyppeteer

Provides browser automation interfaces for Feishu order monitoring.
"""
import asyncio
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)


class ChromeTools:
    """Browser automation tools using pyppeteer"""

    def __init__(self, headless: bool = False):
        """Initialize Chrome tools

        Args:
            headless: Whether to run browser in headless mode
        """
        self.headless = headless
        self.browser = None
        self.page = None
        self._initialized = False

    async def _ensure_browser(self):
        """Ensure browser is initialized"""
        if self._initialized:
            return

        from pyppeteer import launch

        # 尝试使用系统已安装的浏览器
        executable_path = None
        if os.name == 'nt':  # Windows
            # 优先使用 Chrome
            chrome_path = os.environ.get('CHROME_PATH', 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe')
            if os.path.exists(chrome_path):
                executable_path = chrome_path
            else:
                # 尝试 Edge
                edge_path = os.environ.get('EDGE_PATH', 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe')
                if os.path.exists(edge_path):
                    executable_path = edge_path

        launch_kwargs = {
            'headless': self.headless,
            'args': [
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-dev-shm-usage',
                '--disable-gpu',
            ]
        }

        if executable_path:
            launch_kwargs['executablePath'] = executable_path

        # 设置代理（如果有）
        proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('HTTP_PROXY')
        if proxy:
            launch_kwargs['args'].append(f'--proxy-server={proxy}')

        try:
            self.browser = await launch(**launch_kwargs)
        except Exception as e:
            # 如果指定浏览器失败，回退到默认方式
            self.browser = await launch(
                headless=self.headless,
                args=[
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-dev-shm-usage',
                    '--disable-gpu',
                ]
            )

        self.page = await self.browser.newPage()
        await self.page.setViewport({'width': 1280, 'height': 720})
        self._initialized = True

    async def navigate_page(self, url: str) -> bool:
        """Navigate to specified URL

        Args:
            url: Target URL

        Returns:
            True if navigation successful
        """
        await self._ensure_browser()

        try:
            await self.page.goto(url, waitUntil='networkidle0', timeout=30000)
            return True
        except Exception as e:
            return False

    async def take_screenshot(self, save_path: str) -> str:
        """Take screenshot of current page

        Args:
            save_path: Path to save screenshot

        Returns:
            Path to saved screenshot
        """
        await self._ensure_browser()

        Path(save_path).parent.mkdir(parents=True, exist_ok=True)

        await self.page.screenshot(path=save_path, fullPage=True)
        return save_path

    async def click_element(self, x: int, y: int, click_type: str = "left") -> bool:
        """Click element at specified coordinates

        Args:
            x: X coordinate
            y: Y coordinate
            click_type: Type of click ('left', 'right', 'double')

        Returns:
            True if click successful
        """
        await self._ensure_browser()

        try:
            button_map = {'left': 'left', 'right': 'right', 'double': 'left'}
            button = button_map.get(click_type, 'left')

            await self.page.mouse.click(x, y, {'button': button})

            if click_type == 'double':
                await self.page.mouse.click(x, y, {'button': 'left'})

            return True
        except Exception as e:
            return False

    async def get_page_html(self) -> str:
        """Get page HTML content

        Returns:
            HTML content as string
        """
        await self._ensure_browser()

        try:
            return await self.page.content()
        except Exception as e:
            logger.error("Failed to get page HTML: %s", e)
            return ""

    async def scroll_page(self, delta_x: int = 0, delta_y: int = 500) -> bool:
        """Scroll page by specified amounts

        Args:
            delta_x: Horizontal scroll amount
            delta_y: Vertical scroll amount

        Returns:
            True if scroll successful
        """
        await self._ensure_browser()

        try:
            await self.page.evaluate(f'window.scrollBy({delta_x}, {delta_y})')
            logger.debug("Scrolled page: (%s, %s)", delta_x, delta_y)
            return True
        except Exception as e:
            logger.error("Scroll failed: %s", e)
            return False

    async def wait_for_element(self, text: str, timeout: int = 5000) -> bool:
        """Wait for element with specified text to appear

        Args:
            text: Text to wait for
            timeout: Timeout in milliseconds

        Returns:
            True if element found within timeout
        """
        await self._ensure_browser()

        deadline = asyncio.get_event_loop().time() + timeout / 1000

        try:
            while asyncio.get_event_loop().time() < deadline:
                # Check if text appears in page
                content = await self.page.content()
                if text in content:
                    logger.debug("Found text: %s", text)
                    return True
                await asyncio.sleep(0.2)

            logger.warning("Timeout waiting for text: %s", text)
            return False
        except Exception as e:
            logger.error("Wait for element failed: %s", e)
            return False

    async def close(self):
        """Close browser and cleanup resources"""
        if self.browser:
            try:
                await self.browser.close()
            except Exception:
                pass
            finally:
                self.browser = None
                self.page = None
                self._initialized = False

    async def __aenter__(self):
        """Async context manager entry"""
        await self._ensure_browser()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()

    def is_available(self) -> bool:
        """Check if tools are available"""
        return self._initialized
