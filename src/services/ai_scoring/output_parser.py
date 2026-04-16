import json
import re
import logging
from typing import Dict, Any, Optional


class OutputParser:

    def __init__(self):
        self.logger = logging.getLogger('jobfilter.ai_scoring')

    def parse_score(self, response: str, max_score: int, dimension: str = '') -> Dict[str, Any]:
        dimension_str = f"[{dimension}] " if dimension else ""

        cleaned_response = self._preprocess_json(response)

        try:
            data = json.loads(cleaned_response)
            result = self._validate_and_extract(data, max_score)
            self.logger.info(f"{dimension_str}JSON\u89e3\u6790\u6210\u529f: {result['score']}\u5206")
            return result
        except json.JSONDecodeError as e:
            self.logger.warning(f"{dimension_str}JSON\u89e3\u6790\u5931\u8d25: {e}\uff0c\u5c1d\u8bd5\u964d\u7ea7\u5904\u7406")
            return self._fallback_parse(response, max_score, dimension)

    def parse_batch_n_resumes(self, response: str,
                               job_title_max: int, work_exp_max: int,
                               hard_skills_max: int) -> dict:
        cleaned_response = self._preprocess_json(response)

        try:
            data = json.loads(cleaned_response)

            if 'results' not in data:
                raise ValueError("\u54cd\u5e94\u4e2d\u7f3a\u5c11'results'\u5b57\u6bb5")

            results = {}
            for item in data['results']:
                resume_id = item.get('resume_id', '')
                if not resume_id:
                    continue

                result = {
                    'mandatory_check': {},
                    'job_title': {},
                    'work_experience': {},
                    'hard_skills': {}
                }

                if 'mandatory_check' in item:
                    mandatory_data = item['mandatory_check']
                    result['mandatory_check'] = {
                        'certificates_met': mandatory_data.get('certificates_met', True),
                        'skills_met': mandatory_data.get('skills_met', True),
                        'missing_certificates': mandatory_data.get('missing_certificates', []),
                        'missing_skills': mandatory_data.get('missing_skills', [])
                    }
                else:
                    result['mandatory_check'] = {
                        'certificates_met': True,
                        'skills_met': True,
                        'missing_certificates': [],
                        'missing_skills': []
                    }

                if 'job_title' in item:
                    result['job_title'] = self._validate_and_extract(
                        item['job_title'], job_title_max
                    )
                    result['job_title']['method'] = 'ai'

                if 'work_experience' in item:
                    result['work_experience'] = self._validate_and_extract(
                        item['work_experience'], work_exp_max
                    )
                    result['work_experience']['method'] = 'ai'

                if 'hard_skills' in item:
                    result['hard_skills'] = self._validate_and_extract(
                        item['hard_skills'], hard_skills_max
                    )
                    result['hard_skills']['method'] = 'ai'

                results[resume_id] = result

            self.logger.info(f"\u6279\u91cf\u89e3\u6790\u6210\u529f: {len(results)}\u4efd\u7b80\u5386")
            return results

        except json.JSONDecodeError as e:
            self.logger.error(f"\u6279\u91cfJSON\u89e3\u6790\u5931\u8d25: {e}\uff0c\u4f4d\u7f6e: line {e.lineno}, col {e.colno}")
            return self._fallback_parse_batch_n(response, job_title_max,
                                                work_exp_max, hard_skills_max)

    def _preprocess_json(self, response: str) -> str:
        pattern = r'```json\s*(.*?)\s*```'
        match = re.search(pattern, response, re.DOTALL)
        if match:
            self.logger.debug("\u79fb\u9664```json\u4ee3\u7801\u5757\u6807\u8bb0")
            return match.group(1)

        pattern = r'```\s*(.*?)\s*```'
        match = re.search(pattern, response, re.DOTALL)
        if match:
            self.logger.debug("\u79fb\u9664```\u4ee3\u7801\u5757\u6807\u8bb0")
            return match.group(1)

        if response.startswith('\ufeff'):
            response = response[1:]

        response = ''.join(char for char in response
                           if char.isprintable() or char in '\n\t')

        return response.strip()

    def _validate_and_extract(self, data: Dict[str, Any], max_score: int) -> Dict[str, Any]:
        result = {
            'score': 0,
            'analysis': '',
            'strengths': [],
            'weaknesses': []
        }

        if 'score' in data:
            score = float(data['score'])
            score = max(0, min(score, max_score))
            result['score'] = score

        result['analysis'] = data.get('analysis', '')

        strengths = data.get('strengths', [])
        if isinstance(strengths, list):
            result['strengths'] = [s for s in strengths if isinstance(s, str)]
        elif isinstance(strengths, str):
            result['strengths'] = [strengths]

        weaknesses = data.get('weaknesses', [])
        if isinstance(weaknesses, list):
            result['weaknesses'] = [w for w in weaknesses if isinstance(w, str)]
        elif isinstance(weaknesses, str):
            result['weaknesses'] = [weaknesses]

        if 'trajectory' in data:
            result['trajectory'] = data['trajectory']

        if 'highlight' in data:
            result['highlight'] = data['highlight']

        return result

    def _fallback_parse(self, response: str, max_score: int, dimension: str) -> Dict[str, Any]:
        result = {
            'score': 0,
            'analysis': response[:200] if len(response) > 200 else response,
            'strengths': [],
            'weaknesses': []
        }

        score_patterns = [
            r'"score"\s*:\s*(\d+(?:\.\d+)?)',
            r'score["\']?\s*[:=]\s*(\d+(?:\.\d+)?)',
            r'(\d+(?:\.\d+)?)\s*\u5206',
            r'\u8bc4\u5206[\uff1a:]\s*(\d+(?:\.\d+)?)'
        ]

        for pattern in score_patterns:
            match = re.search(pattern, response)
            if match:
                score = float(match.group(1))
                score = max(0, min(score, max_score))
                result['score'] = score
                self.logger.info(f"{dimension}\u964d\u7ea7\u89e3\u6790\u6210\u529f\uff0c\u63d0\u53d6\u5206\u6570: {score}")
                break

        analysis_patterns = [
            r'"analysis"\s*:\s*"([^"]+)"',
            r'\u5206\u6790[\uff1a:]\s*([^\n]+)',
        ]

        for pattern in analysis_patterns:
            match = re.search(pattern, response)
            if match:
                result['analysis'] = match.group(1).strip()
                break

        strengths_pattern = r'"strengths"\s*:\s*\[(.*?)\]'
        match = re.search(strengths_pattern, response, re.DOTALL)
        if match:
            strengths_str = match.group(1)
            strengths_items = re.findall(r'"([^"]+)"', strengths_str)
            if strengths_items:
                result['strengths'] = strengths_items

        weaknesses_pattern = r'"weaknesses"\s*:\s*\[(.*?)\]'
        match = re.search(weaknesses_pattern, response, re.DOTALL)
        if match:
            weaknesses_str = match.group(1)
            weaknesses_items = re.findall(r'"([^"]+)"', weaknesses_str)
            if weaknesses_items:
                result['weaknesses'] = weaknesses_items

        if result['score'] == 0:
            self.logger.warning(f"{dimension}\u964d\u7ea7\u89e3\u6790\u5931\u8d25\uff0c\u8fd4\u56de\u9ed8\u8ba4\u5206\u6570")
            result['analysis'] = f"AI\u8f93\u51fa\u683c\u5f0f\u5f02\u5e38\uff0c\u65e0\u6cd5\u89e3\u6790\u3002\u539f\u59cb\u5185\u5bb9: {response[:100]}"

        return result

    def _fallback_parse_batch_n(self, response: str, job_title_max: int,
                                  work_exp_max: int, hard_skills_max: int) -> dict:
        results = {}

        pattern = r'"resume_id"\s*:\s*"([^"]+)"'
        resume_ids = re.findall(pattern, response)

        self.logger.info(f"\u964d\u7ea7\u89e3\u6790\uff1a\u627e\u5230{len(resume_ids)}\u4e2aresume_id")

        for resume_id in resume_ids:
            try:
                id_pos = response.find(f'"resume_id": "{resume_id}"')
                if id_pos == -1:
                    continue

                start = response.find('{', id_pos)
                if start == -1:
                    continue

                brace_count = 0
                end = start
                for i in range(start, len(response)):
                    if response[i] == '{':
                        brace_count += 1
                    elif response[i] == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            end = i + 1
                            break

                if end == start:
                    continue

                json_str = response[start:end]
                candidate_data = json.loads(json_str)

                result = {
                    'mandatory_check': {
                        'certificates_met': True,
                        'skills_met': True,
                        'missing_certificates': [],
                        'missing_skills': []
                    },
                    'job_title': {},
                    'work_experience': {},
                    'hard_skills': {}
                }

                if 'job_title' in candidate_data:
                    result['job_title'] = self._validate_and_extract(
                        candidate_data['job_title'], job_title_max
                    )
                    result['job_title']['method'] = 'ai'

                if 'work_experience' in candidate_data:
                    result['work_experience'] = self._validate_and_extract(
                        candidate_data['work_experience'], work_exp_max
                    )
                    result['work_experience']['method'] = 'ai'

                if 'hard_skills' in candidate_data:
                    result['hard_skills'] = self._validate_and_extract(
                        candidate_data['hard_skills'], hard_skills_max
                    )
                    result['hard_skills']['method'] = 'ai'

                results[resume_id] = result
                self.logger.info(f"  {resume_id} \u964d\u7ea7\u89e3\u6790\u6210\u529f")

            except Exception as e:
                self.logger.warning(f"  {resume_id} \u964d\u7ea7\u89e3\u6790\u5931\u8d25: {e}")
                continue

        return results

    def validate_json_structure(self, response: str) -> bool:
        try:
            data = json.loads(response.strip())
            return isinstance(data, dict)
        except json.JSONDecodeError:
            return False

    def extract_error_info(self, response: str) -> str:
        try:
            data = json.loads(response)
            if 'error' in data:
                error = data['error']
                if isinstance(error, dict):
                    return error.get('message', str(error))
                return str(error)
        except Exception:
            pass

        return response[:200]
