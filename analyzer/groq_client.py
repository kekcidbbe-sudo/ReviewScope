"""LLM API 客户端封装（支持 OpenAI 和 Anthropic 两种协议）"""

import json
import time
from typing import Optional
import config


class GroqClient:
    """LLM API 客户端，根据配置自动选择 OpenAI 或 Anthropic 协议"""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None,
                 model: Optional[str] = None, api_format: Optional[str] = None):
        self.api_key = api_key or config.LLM_API_KEY
        self.base_url = base_url or config.LLM_BASE_URL
        self.model = model or config.LLM_MODEL
        self.api_format = api_format or os.getenv("LLM_API_FORMAT", "openai")

        if not self.api_key:
            raise ValueError("未配置 API Key，请在侧边栏设置")

    def chat(self, system_prompt: str, user_prompt: str, temperature: float = 0.1) -> str:
        """发送对话请求，返回文本响应"""
        for attempt in range(config.MAX_RETRIES):
            try:
                if self.api_format == "anthropic":
                    return self._chat_anthropic(system_prompt, user_prompt, temperature)
                else:
                    return self._chat_openai(system_prompt, user_prompt, temperature)
            except Exception as e:
                if attempt < config.MAX_RETRIES - 1:
                    time.sleep(config.RETRY_DELAY * (attempt + 1))
                else:
                    raise RuntimeError(f"API 调用失败（已重试{config.MAX_RETRIES}次）: {e}")

    def _chat_openai(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        """OpenAI 协议"""
        from openai import OpenAI
        client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=2048,
        )
        return response.choices[0].message.content.strip()

    def _chat_anthropic(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        """Anthropic 协议"""
        from anthropic import Anthropic
        client = Anthropic(api_key=self.api_key, base_url=self.base_url)
        response = client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        # 优先找 TextBlock
        for block in response.content:
            if hasattr(block, "text") and block.type == "text":
                return block.text.strip()
        # 其次找 ThinkingBlock 的 thinking 内容（DeepSeek 等会把思考过程放在这里）
        for block in response.content:
            if hasattr(block, "thinking") and block.type == "thinking":
                return block.thinking.strip()
        # 兜底：返回第一个有 text 属性的块
        for block in response.content:
            if hasattr(block, "text"):
                return block.text.strip()
        return str(response.content)

    def chat_json(self, system_prompt: str, user_prompt: str, temperature: float = 0.1) -> dict:
        """发送对话请求，返回 JSON 解析后的结果"""
        raw = self.chat(system_prompt, user_prompt, temperature)
        return self._extract_json(raw)

    @staticmethod
    def _extract_json(text: str) -> dict:
        """从文本中提取 JSON 对象（兼容混合文本）"""
        # 1. 直接解析
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # 2. 提取 ```json ... ``` 代码块
        import re
        json_blocks = re.findall(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.DOTALL)
        for block in json_blocks:
            try:
                return json.loads(block.strip())
            except json.JSONDecodeError:
                continue

        # 3. 找最后一个完整的 { ... } 块（跳过前面的思考文本）
        last_brace = text.rfind("}")
        if last_brace != -1:
            # 从后往前找匹配的 {
            depth = 0
            for i in range(last_brace, -1, -1):
                if text[i] == "}":
                    depth += 1
                elif text[i] == "{":
                    depth -= 1
                    if depth == 0:
                        try:
                            return json.loads(text[i:last_brace + 1])
                        except json.JSONDecodeError:
                            pass

        # 4. 从前往后找第一个完整的 { ... }
        start = text.find("{")
        if start != -1:
            depth = 0
            for i in range(start, len(text)):
                if text[i] == "{":
                    depth += 1
                elif text[i] == "}":
                    depth -= 1
                    if depth == 0:
                        try:
                            return json.loads(text[start:i + 1])
                        except json.JSONDecodeError:
                            pass

        raise ValueError(f"无法从响应中提取 JSON: {text[:200]}...")


# 模块级便捷函数
import os
