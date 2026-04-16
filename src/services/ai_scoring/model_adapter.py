import httpx
import json
import logging
from typing import Optional, Dict, Any


class ModelAdapter:

    def __init__(self, config: Dict[str, Any]):
        self.provider = config.get('provider', 'deepseek')
        self.api_base = config.get('api_base', 'https://api.siliconflow.cn/v1')
        self.model = config.get('model', 'deepseek-ai/DeepSeek-V3.2')
        self.api_key = config.get('api_key', '')
        self.timeout = config.get('timeout', 240)
        self.max_retries = config.get('max_retries', 3)
        self.temperature = config.get('temperature', 0.3)
        self.max_tokens = config.get('max_tokens', 16000)
        self.mock_mode = config.get('mock_mode', False)
        self.logger = logging.getLogger('jobfilter.ai.adapter')

    def call_model(self, prompt: str, **kwargs) -> str:
        if self.mock_mode:
            return self._mock_response(prompt)
        temperature = kwargs.get('temperature', self.temperature)
        max_tokens = kwargs.get('max_tokens', self.max_tokens)
        for attempt in range(self.max_retries):
            try:
                return self._call_api(prompt, temperature, max_tokens)
            except httpx.TimeoutException:
                self.logger.warning(f"API timeout (attempt {attempt + 1}/{self.max_retries})")
                if attempt == self.max_retries - 1:
                    raise Exception(f"API timeout after {self.max_retries} retries")
            except httpx.HTTPStatusError as e:
                self.logger.warning(f"API error (attempt {attempt + 1}/{self.max_retries}): {e.response.status_code}")
                if attempt == self.max_retries - 1:
                    raise Exception(f"API error: {e.response.status_code}")
            except Exception as e:
                self.logger.error(f"Unknown error: {e}")
                raise
        raise Exception("All retries failed")

    def _call_api(self, prompt: str, temperature: float, max_tokens: int) -> str:
        if not self.api_key:
            raise ValueError("API key not configured")
        url = f"{self.api_base}/chat/completions"
        headers = {
            'Authorization': f"Bearer {self.api_key}",
            'Content-Type': 'application/json'
        }
        payload = {
            'model': self.model,
            'messages': [
                {'role': 'system', 'content': '你是一位专业的招聘专家，擅长评估候选人与岗位的匹配度。'},
                {'role': 'user', 'content': prompt}
            ],
            'temperature': temperature,
            'max_tokens': max_tokens
        }
        self.logger.debug(f"Calling API: {url}")
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(url, headers=headers, json=payload)
        if response.status_code != 200:
            error_msg = response.text
            try:
                error_json = response.json()
                if 'error' in error_json:
                    error_msg = error_json['error'].get('message', error_msg)
            except Exception:
                pass
            raise Exception(f"API error {response.status_code}: {error_msg}")
        try:
            response_data = response.json()
            content = response_data['choices'][0]['message']['content']
            usage = response_data.get('usage', {})
            if usage:
                self.logger.info(f"Tokens: {usage.get('prompt_tokens', 0)} + {usage.get('completion_tokens', 0)} = {usage.get('total_tokens', 0)}")
            return content
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            raise Exception(f"Failed to parse API response: {e}")

    def _mock_response(self, prompt: str) -> str:
        self.logger.info("Using mock mode")
        if '岗位匹配' in prompt or 'job_title' in prompt:
            return '{"score": 25, "analysis": "期望职位完全匹配", "strengths": ["职位匹配", "经验丰富"], "weaknesses": []}'
        elif '工作经验' in prompt or 'work_experience' in prompt:
            return '{"score": 22, "analysis": "5年相关经验", "trajectory": "上升", "highlight": "最近担任技术主管"}'
        elif '硬技能' in prompt or 'hard_skills' in prompt:
            return '{"score": 16, "analysis": "技能栈匹配度良好", "strengths": ["技术栈全面"], "weaknesses": ["缺少特定领域经验"]}'
        return '{"score": 20, "analysis": "基本匹配", "strengths": ["基础扎实"], "weaknesses": ["需要进一步提升"]}'

    def validate_config(self) -> bool:
        if self.mock_mode:
            return True
        if not self.api_key:
            return False
        if not self.api_base:
            return False
        if not self.model:
            return False
        return True

    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        input_cost = (prompt_tokens / 1000) * 0.001
        output_cost = (completion_tokens / 1000) * 0.002
        return input_cost + output_cost
