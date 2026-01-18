"""
Chrome DevTools MCP 封装
提供浏览器操作接口
"""
import asyncio
import importlib
import logging
import time
from pathlib import Path
from typing import Any, Callable

logger = logging.getLogger(__name__)


class ChromeTools:
    """Chrome DevTools MCP 封装"""

    def __init__(self):
        self.mcp_available = False
        self._check_mcp()

    def _check_mcp(self):
        """检查 MCP 是否可用"""
        try:
            import mcp  # type: ignore

            self.mcp_available = True
            logger.info("Chrome DevTools MCP 客户端已加载")
            return
        except ImportError:
            logger.debug("mcp 包未安装，尝试直接探测 MCP 工具模块")

        try:
            importlib.import_module("mcp__chrome-devtools__navigate_page")
            self.mcp_available = True
            logger.info("Chrome DevTools MCP 工具可用")
        except ImportError as e:
            self.mcp_available = False
            logger.warning("Chrome DevTools MCP 不可用: %s", e)

    def _ensure_available(self):
        if not self.mcp_available:
            raise RuntimeError("Chrome DevTools MCP 不可用")

    def _load_tool(self, module_name: str, func_name: str) -> Callable[..., Any]:
        """加载 MCP 工具函数"""
        self._ensure_available()
        try:
            module = importlib.import_module(module_name)
            return getattr(module, func_name)
        except (ImportError, AttributeError) as e:
            self.mcp_available = False
            raise RuntimeError(f"加载 MCP 工具失败: {module_name}.{func_name}") from e

    async def navigate_page(self, url: str) -> bool:
        """导航到指定页面"""
        tool = self._load_tool("mcp__chrome-devtools__navigate_page", "navigate_page")

        logger.info("正在导航到: %s", url)
        result = await tool(url=url)
        success = bool(result.get("success", False)) if isinstance(result, dict) else bool(result)

        if not success:
            logger.error("导航失败: %s", result)
        return success

    async def take_screenshot(self, save_path: str) -> str:
        """截取屏幕截图"""
        tool = self._load_tool("mcp__chrome-devtools__take_screenshot", "take_screenshot")

        save_path = str(Path(save_path))
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)

        result = await tool(filePath=save_path)
        success = bool(result.get("success", False)) if isinstance(result, dict) else bool(result)

        if not success:
            raise RuntimeError(f"截图失败: {result}")

        logger.debug("截取屏幕截图: %s", save_path)
        return save_path

    async def click_element(self, x: int, y: int, click_type: str = "left") -> bool:
        """点击元素"""
        evaluate_script = self._load_tool(
            "mcp__chrome-devtools__evaluate_script",
            "evaluate_script",
        )

        # 在页面上下文直接模拟点击，支持左/右/双击
        script = f"""
        () => {{
            const el = document.elementFromPoint({x}, {y});
            if (!el) return false;
            const type = "{click_type}";
            const button = type === "right" ? 2 : 0;
            if (type === "double") {{
                el.dispatchEvent(new MouseEvent("dblclick", {{bubbles: true, cancelable: true, button}}));
            }} else {{
                el.dispatchEvent(new MouseEvent("mousedown", {{bubbles: true, cancelable: true, button}}));
                el.dispatchEvent(new MouseEvent("mouseup", {{bubbles: true, cancelable: true, button}}));
            }}
            el.click();
            return true;
        }}
        """

        result = await evaluate_script(function=script)
        success = bool(result.get("success", False)) if isinstance(result, dict) else bool(result)
        if not success and isinstance(result, dict):
            success = bool(result.get("result", False))

        if success:
            logger.debug("点击坐标: (%s, %s)", x, y)
        else:
            logger.error("点击失败: %s", result)
        return success

    async def get_page_html(self) -> str:
        """获取页面 HTML"""
        evaluate_script = self._load_tool(
            "mcp__chrome-devtools__evaluate_script",
            "evaluate_script",
        )
        result = await evaluate_script(function="() => document.documentElement.outerHTML")

        if isinstance(result, dict):
            if result.get("success"):
                return str(result.get("result", ""))
            return ""

        return str(result)

    async def scroll_page(self, delta_x: int = 0, delta_y: int = 500) -> bool:
        """滚动页面"""
        evaluate_script = self._load_tool(
            "mcp__chrome-devtools__evaluate_script",
            "evaluate_script",
        )
        script = f"() => {{ window.scrollBy({delta_x}, {delta_y}); return true; }}"
        result = await evaluate_script(function=script)

        success = bool(result.get("success", False)) if isinstance(result, dict) else bool(result)
        if not success and isinstance(result, dict):
            success = bool(result.get("result", False))

        if success:
            logger.debug("滚动页面: (%s, %s)", delta_x, delta_y)
        else:
            logger.error("滚动失败: %s", result)
        return success

    async def wait_for_element(self, text: str, timeout: int = 5000) -> bool:
        """等待页面元素出现"""
        try:
            wait_for = self._load_tool("mcp__chrome-devtools__wait_for", "wait_for")
            result = await wait_for(text=text, timeout=timeout)
            return bool(result.get("found", False)) if isinstance(result, dict) else bool(result)
        except RuntimeError:
            # 部分环境没有 wait_for 工具，回退为轮询页面文本
            evaluate_script = self._load_tool(
                "mcp__chrome-devtools__evaluate_script",
                "evaluate_script",
            )
            deadline = time.time() + timeout / 1000

            while time.time() < deadline:
                res = await evaluate_script(
                    function=f"() => document.body && document.body.innerText.includes({text!r})"
                )
                found = bool(res.get("result", False)) if isinstance(res, dict) else bool(res)
                if found:
                    logger.debug("找到元素文本: %s", text)
                    return True
                await asyncio.sleep(0.2)

            logger.warning("等待元素超时: %s", text)
            return False

    def is_available(self) -> bool:
        """检查工具是否可用"""
        return self.mcp_available
