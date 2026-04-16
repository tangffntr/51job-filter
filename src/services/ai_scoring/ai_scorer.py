import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

from .model_adapter import ModelAdapter
from .output_parser import OutputParser
from .cache_manager import CacheManager
from .prompt_templates import PromptTemplates


class AIScorer:

    def __init__(self, config: dict, rules: dict = None, custom_prompts: dict = None):
        self.logger = logging.getLogger('jobfilter.ai.scorer')
        self.config = config
        self.rules = rules or {}

        self.adapter = ModelAdapter(config)
        self.parser = OutputParser()
        self.prompts = PromptTemplates(custom_prompts)

        self._scoring_rules_instance = None

        if config.get('cache_enabled', True):
            cache_dir = config.get('cache_dir', './data/cache/ai_scoring')
            self.cache = CacheManager(cache_dir=cache_dir)
            self.logger.info("AI scoring cache enabled")
        else:
            self.cache = None

        self.dimensions_config = {}
        if isinstance(rules, dict):
            for dim in rules.get('dimensions', []):
                self.dimensions_config[dim.get('id')] = {
                    'max_score': dim.get('max_score', 0),
                    'enabled': dim.get('enabled', True),
                }
        if not self.dimensions_config:
            self.dimensions_config = config.get('dimensions', {})
        self.batch_size = config.get('batch_size', 5)

        if not self.adapter.validate_config():
            self.logger.warning("Config validation failed, continuing anyway")

        self.logger.info(f"AI Scorer initialized, model: {config.get('model')}")

    def score_resume(self, resume: dict, job_data: dict, rule_scores: Optional[dict] = None,
                     mandatory_rule: dict = None) -> dict:
        result = {
            'enabled': True,
            'dimensions': {},
            'insights': {},
            'metadata': {
                'model': self.config.get('model'),
                'provider': self.config.get('provider'),
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            }
        }

        resume_data = resume.get('raw_data', {})
        if not resume_data:
            resume_data = resume

        resume_id = resume.get('encrypt_user_id', resume_data.get('encryptUserId', 'unknown'))

        job_title_config = self.dimensions_config.get('job_title', {})
        if job_title_config.get('enabled', True):
            result['dimensions']['job_title'] = self._score_job_title(
                resume_data, job_data, rule_scores, resume_id, mandatory_rule
            )

        work_exp_config = self.dimensions_config.get('work_experience', {})
        if work_exp_config.get('enabled', True):
            result['dimensions']['work_experience'] = self._score_work_experience(
                resume_data, job_data, resume_id, mandatory_rule
            )

        hard_skills_config = self.dimensions_config.get('hard_skills', {})
        if hard_skills_config.get('enabled', True):
            result['dimensions']['hard_skills'] = self._score_hard_skills(
                resume_data, job_data, resume_id, mandatory_rule
            )

        if rule_scores:
            self._add_rule_dimensions(result, rule_scores)
        else:
            computed_rule_scores = self._get_rule_scores(resume_data, job_data)
            if computed_rule_scores:
                self._add_rule_dimensions(result, computed_rule_scores)

        self._calculate_total_score(result)
        result['insights'] = self._generate_insights(result['dimensions'])

        return result

    def score_batch(self, resumes: list, job_data: dict, rules: dict = None,
                    mandatory_rule: dict = None) -> list:
        if not resumes:
            return []

        results = []
        batch_size = self.batch_size

        for i in range(0, len(resumes), batch_size):
            batch = resumes[i:i + batch_size]
            self.logger.info(f"Processing batch {i // batch_size + 1}: {len(batch)} resumes")

            try:
                batch_results = self._score_batch_n(batch, job_data, mandatory_rule)
                results.extend(batch_results)
            except Exception as e:
                self.logger.error(f"Batch scoring failed: {e}, falling back to individual")
                for resume in batch:
                    try:
                        result = self.score_resume(resume, job_data, None, mandatory_rule)
                        result['resume_id'] = resume.get('encrypt_user_id', '')
                        results.append(result)
                    except Exception as e2:
                        self.logger.error(f"Individual scoring failed: {e2}")

        return results

    def score_batch_n_resumes(self, resumes: list, job_data: dict,
                              mandatory_rule: dict = None) -> list:
        if len(resumes) > 20:
            self.logger.warning(f"Too many resumes ({len(resumes)}), limiting to 20")
            resumes = resumes[:20]

        self.logger.info(f"Starting batch evaluation of {len(resumes)} resumes")

        mandatory_certs = []
        mandatory_skills = []
        if mandatory_rule:
            ai_checks = mandatory_rule.get('ai_required_checks', {})
            cert_cfg = ai_checks.get('certificates', {})
            if cert_cfg.get('enabled', False):
                mandatory_certs = cert_cfg.get('items', []) or cert_cfg.get('required_certificates', [])
            skill_cfg = ai_checks.get('skills', {})
            if skill_cfg.get('enabled', False):
                mandatory_skills = skill_cfg.get('items', []) or skill_cfg.get('required_skills', [])

        job_title_max = self.dimensions_config.get('job_title', {}).get('max_score', 28)
        work_exp_max = self.dimensions_config.get('work_experience', {}).get('max_score', 28)
        hard_skills_max = self.dimensions_config.get('hard_skills', {}).get('max_score', 20)

        resume_data_list = []
        for r in resumes:
            rd = r.get('raw_data', {})
            if not rd:
                rd = r
            rd_copy = dict(rd)
            rd_copy['encryptUserId'] = r.get('encrypt_user_id', rd.get('encryptUserId', 'unknown'))
            resume_data_list.append(rd_copy)

        prompt = self.prompts._format_batch_n_resumes_prompt(
            resume_data_list, job_data, job_title_max, work_exp_max, hard_skills_max,
            mandatory_certs, mandatory_skills
        )

        try:
            response = self.adapter.call_model(prompt, temperature=0.3, max_tokens=30000)
            batch_results = self.parser.parse_batch_n_resumes(
                response, job_title_max, work_exp_max, hard_skills_max
            )

            full_results = []
            for resume in resumes:
                resume_id = resume.get('encrypt_user_id', '')
                resume_data = resume.get('raw_data', {})
                if not resume_data:
                    resume_data = resume

                if resume_id not in batch_results:
                    alt_id = resume_data.get('encryptUserId', '')
                    if alt_id and alt_id in batch_results:
                        resume_id = alt_id
                    else:
                        self.logger.warning(f"Resume {resume_id} not found in batch results")
                        continue

                result = {
                    'enabled': True,
                    'dimensions': {},
                    'insights': {},
                    'metadata': {
                        'model': self.config.get('model'),
                        'provider': self.config.get('provider'),
                        'method': 'batch_n_resumes',
                        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    }
                }

                batch_result = batch_results[resume_id]
                result['dimensions']['job_title'] = batch_result.get('job_title', {})
                result['dimensions']['work_experience'] = batch_result.get('work_experience', {})
                result['dimensions']['hard_skills'] = batch_result.get('hard_skills', {})

                mandatory_check = batch_result.get('mandatory_check', {})
                result['mandatory_rules'] = self._build_mandatory_result(resume_data, mandatory_check, mandatory_rule)

                rule_scores = self._get_rule_scores(resume_data, job_data)
                if rule_scores:
                    self._add_rule_dimensions(result, rule_scores)

                self._calculate_total_score(result)
                result['insights'] = self._generate_insights(result['dimensions'])
                result['resume_id'] = resume_id
                result['resume_name'] = resume_data.get('baseInfo', {}).get('userName', '未知')
                full_results.append(result)

            self.logger.info(f"Batch complete: {len(full_results)}/{len(resumes)} scored")
            return full_results

        except Exception as e:
            self.logger.error(f"Batch evaluation failed: {e}, falling back to individual")
            return self._fallback_to_individual_scoring(resumes, job_data, mandatory_rule)

    def _score_batch_n(self, resumes: list, job_data: dict,
                       mandatory_rule: dict = None) -> list:
        if len(resumes) > 20:
            self.logger.warning(f"Too many resumes ({len(resumes)}), limiting to 20")
            resumes = resumes[:20]

        resume_data_list = []
        for r in resumes:
            rd = r.get('raw_data', {})
            if not rd:
                rd = r
            rd_copy = dict(rd)
            rd_copy['encryptUserId'] = r.get('encrypt_user_id', rd.get('encryptUserId', 'unknown'))
            resume_data_list.append(rd_copy)

        job_title_max = self.dimensions_config.get('job_title', {}).get('max_score', 28)
        work_exp_max = self.dimensions_config.get('work_experience', {}).get('max_score', 28)
        hard_skills_max = self.dimensions_config.get('hard_skills', {}).get('max_score', 20)

        mandatory_certs = []
        mandatory_skills = []
        if mandatory_rule:
            ai_checks = mandatory_rule.get('ai_required_checks', {})
            cert_cfg = ai_checks.get('certificates', {})
            if cert_cfg.get('enabled', False):
                mandatory_certs = cert_cfg.get('items', []) or cert_cfg.get('required_certificates', [])
            skill_cfg = ai_checks.get('skills', {})
            if skill_cfg.get('enabled', False):
                mandatory_skills = skill_cfg.get('items', []) or skill_cfg.get('required_skills', [])

        prompt = self.prompts._format_batch_n_resumes_prompt(
            resume_data_list, job_data, job_title_max, work_exp_max, hard_skills_max,
            mandatory_certs, mandatory_skills
        )

        response = self.adapter.call_model(prompt, temperature=0.3, max_tokens=30000)

        batch_results = self.parser.parse_batch_n_resumes(
            response, job_title_max, work_exp_max, hard_skills_max
        )

        full_results = []
        for resume in resumes:
            resume_id = resume.get('encrypt_user_id', '')

            resume_data = resume.get('raw_data', {})
            if not resume_data:
                resume_data = resume

            if resume_id not in batch_results:
                alt_id = resume_data.get('encryptUserId', '')
                if alt_id and alt_id in batch_results:
                    resume_id = alt_id
                else:
                    self.logger.warning(f"Resume {resume_id} not found in batch results")
                    continue

            result = {
                'enabled': True,
                'dimensions': {},
                'insights': {},
                'metadata': {
                    'model': self.config.get('model'),
                    'provider': self.config.get('provider'),
                    'method': 'batch',
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
            }

            batch_result = batch_results[resume_id]
            result['dimensions']['job_title'] = batch_result.get('job_title', {})
            result['dimensions']['work_experience'] = batch_result.get('work_experience', {})
            result['dimensions']['hard_skills'] = batch_result.get('hard_skills', {})

            mandatory_check = batch_result.get('mandatory_check', {})
            result['mandatory_rules'] = self._build_mandatory_result(resume_data, mandatory_check, mandatory_rule)

            rule_scores = self._get_rule_scores(resume_data, job_data)
            if rule_scores:
                self._add_rule_dimensions(result, rule_scores)

            self._calculate_total_score(result)
            result['insights'] = self._generate_insights(result['dimensions'])

            result['resume_id'] = resume_id
            result['resume_name'] = resume_data.get('baseInfo', {}).get('userName', '未知')

            full_results.append(result)

        self.logger.info(f"Batch complete: {len(full_results)}/{len(resumes)} scored")
        return full_results

    def _score_job_title(self, resume: dict, job_data: dict,
                         rule_scores: Optional[dict], resume_id: str,
                         mandatory_rule: dict = None) -> dict:
        config = self.dimensions_config.get('job_title', {})
        max_score = config.get('max_score', 28)

        if config.get('use_rule_first', True) and rule_scores:
            if self._has_code_match(resume, job_data):
                self.logger.info(f"[{resume_id}] job_title using rule score (code match)")
                return {
                    'score': rule_scores.get('job_title_score', 0),
                    'analysis': rule_scores.get('job_title_analysis', ''),
                    'method': 'rule'
                }

        self.logger.info(f"[{resume_id}] job_title using AI")
        return self._ai_score_dimension('job_title', resume, job_data, max_score, mandatory_rule)

    def _score_work_experience(self, resume: dict, job_data: dict, resume_id: str,
                               mandatory_rule: dict = None) -> dict:
        self.logger.info(f"[{resume_id}] work_experience using AI")
        max_score = self.dimensions_config.get('work_experience', {}).get('max_score', 28)
        return self._ai_score_dimension('work_experience', resume, job_data, max_score, mandatory_rule)

    def _score_hard_skills(self, resume: dict, job_data: dict, resume_id: str,
                           mandatory_rule: dict = None) -> dict:
        self.logger.info(f"[{resume_id}] hard_skills using AI")
        max_score = self.dimensions_config.get('hard_skills', {}).get('max_score', 20)
        return self._ai_score_dimension('hard_skills', resume, job_data, max_score, mandatory_rule)

    def _ai_score_dimension(self, dimension: str, resume: dict, job_data: dict,
                            max_score: int, mandatory_rule: dict = None) -> dict:
        resume_id = resume.get('encryptUserId', 'unknown')

        if self.cache:
            cached_result = self.cache.get(resume_id, dimension)
            if cached_result:
                return cached_result

        prompt = self.prompts.get_prompt(dimension, resume, job_data, max_score, mandatory_rule)

        try:
            response = self.adapter.call_model(prompt)
            parsed_result = self.parser.parse_score(response, max_score, dimension)
            parsed_result['method'] = 'ai'

            if self.cache:
                self.cache.set(resume_id, dimension, parsed_result)

            return parsed_result
        except Exception as e:
            self.logger.error(f"AI scoring failed for {dimension}: {e}")
            return {
                'score': 0,
                'analysis': f'AI scoring failed: {str(e)}',
                'method': 'ai',
                'strengths': [],
                'weaknesses': []
            }

    def _has_code_match(self, resume: dict, job_data: dict) -> bool:
        func_type = job_data.get('func_type', [])
        job_func_code = ''
        if isinstance(func_type, list) and len(func_type) > 0:
            job_func_code = func_type[0].get('code', '') if isinstance(func_type[0], dict) else ''
        if not job_func_code:
            return False

        expect_func_code = resume.get('resumeExpectInfo', {}).get('expectWorkFunc', '')
        if expect_func_code and expect_func_code == job_func_code:
            return True

        recent_func_code = resume.get('recentWorkInfo', {}).get('recentFuncType', '')
        if recent_func_code and recent_func_code == job_func_code:
            return True

        return False

    def _get_rule_scores(self, resume: dict, job_data: dict) -> dict:
        try:
            if self._scoring_rules_instance is None:
                from src.services.scoring_service import ScoringRules
                self._scoring_rules_instance = ScoringRules(self.rules)
                self.logger.info("ScoringRules instance cached (first load)")

            sr = self._scoring_rules_instance
            rule_scores = {}

            degree_score, degree_analysis = sr.calculate_degree_score(resume, job_data)
            rule_scores['degree_score'] = degree_score
            rule_scores['degree_analysis'] = degree_analysis

            salary_score, salary_analysis = sr.calculate_salary_score(resume, job_data)
            rule_scores['salary_score'] = salary_score
            rule_scores['salary_analysis'] = salary_analysis

            location_score, location_analysis = sr.calculate_location_score(resume, job_data)
            rule_scores['location_score'] = location_score
            rule_scores['location_analysis'] = location_analysis

            age_score, age_analysis = sr.calculate_age_score(resume, job_data)
            rule_scores['age_score'] = age_score
            rule_scores['age_analysis'] = age_analysis

            return rule_scores

        except Exception as e:
            self.logger.warning(f"Rule scoring failed: {e}")
            return {}

    def _add_rule_dimensions(self, result: dict, rule_scores: dict):
        dimension_map = {
            'degree': ('degree_score', 'degree_analysis'),
            'salary': ('salary_score', 'salary_analysis'),
            'location': ('location_score', 'location_analysis'),
            'age': ('age_score', 'age_analysis')
        }

        for dim_key, (score_key, analysis_key) in dimension_map.items():
            config = self.dimensions_config.get(dim_key, {})
            if config.get('enabled', True):
                result['dimensions'][dim_key] = {
                    'score': rule_scores.get(score_key, 0),
                    'analysis': rule_scores.get(analysis_key, ''),
                    'method': 'rule'
                }

    def _calculate_total_score(self, result: dict):
        total_score = sum(
            dim['score'] for dim in result['dimensions'].values()
        )
        result['total_score'] = round(total_score, 1)
        result['grade'] = self._get_grade(result['total_score'])

    def _get_grade(self, score: float) -> str:
        thresholds = [('S', 85), ('A', 70), ('B', 55), ('C', 40), ('D', 0)]
        for grade, threshold in thresholds:
            if score >= threshold:
                return grade
        return 'D'

    def _generate_insights(self, dimensions: dict) -> dict:
        strengths = []
        weaknesses = []

        for dim_name, dim_data in dimensions.items():
            if 'strengths' in dim_data:
                strengths.extend(dim_data['strengths'])
            if 'weaknesses' in dim_data:
                weaknesses.extend(dim_data['weaknesses'])

        strengths = list(set(strengths))
        weaknesses = list(set(weaknesses))

        total_score = sum(dim['score'] for dim in dimensions.values())
        grade = self._get_grade(total_score)

        if grade in ['S', 'A']:
            recommendation = "优秀匹配，强烈推荐面试"
        elif grade == 'B':
            recommendation = "基本匹配，可考虑面试"
        elif grade == 'C':
            recommendation = "匹配度一般，需要权衡"
        else:
            recommendation = "不匹配，不推荐"

        if weaknesses:
            recommendation += f"，需重点关注：{', '.join(weaknesses[:2])}"

        return {
            'strengths': strengths[:5],
            'weaknesses': weaknesses[:5],
            'recommendation': recommendation
        }

    def _check_objective_filters(self, resume_data: dict, mandatory_rule: dict = None):
        if not mandatory_rule:
            return True, []
        from src.services.scoring_service import ScoringRules
        rules_dict = self.rules or {}
        scorer = ScoringRules(rules_dict)
        return scorer.check_objective_filters(resume_data, mandatory_rule)

    def _build_mandatory_result(self, resume_data: dict, ai_mandatory_check: dict, mandatory_rule: dict = None) -> dict:
        ai_check_passed = ai_mandatory_check.get('certificates_met', True) and ai_mandatory_check.get('skills_met', True)
        objective_passed, objective_reasons = self._check_objective_filters(resume_data, mandatory_rule)
        combined_passed = ai_check_passed and objective_passed

        reason_parts = []
        if not ai_check_passed:
            reason_parts.append(self._format_mandatory_check_reason(ai_mandatory_check))
        if not objective_passed:
            reason_parts.extend(objective_reasons)

        return {
            'passed': combined_passed,
            'objective_passed': objective_passed,
            'ai_check_passed': ai_check_passed,
            'reason': '; '.join(reason_parts) if reason_parts else '通过'
        }

    def _format_mandatory_check_reason(self, mandatory_check: dict) -> str:
        parts = []
        if not mandatory_check.get('certificates_met', True):
            missing_certs = mandatory_check.get('missing_certificates', [])
            if missing_certs:
                parts.append(f"缺少证书: {', '.join(missing_certs)}")
        if not mandatory_check.get('skills_met', True):
            missing_skills = mandatory_check.get('missing_skills', [])
            if missing_skills:
                parts.append(f"缺少技能: {', '.join(missing_skills)}")

        if parts:
            return '; '.join(parts)
        else:
            return '通过'

    def _fallback_to_individual_scoring(self, resumes: list, job_data: dict,
                                         mandatory_rule: dict = None) -> list:
        results = []
        for resume in resumes:
            try:
                result = self.score_resume(resume, job_data, None, mandatory_rule)
                resume_data = resume.get('raw_data', {}) or resume
                result['resume_id'] = resume.get('encrypt_user_id', resume_data.get('encryptUserId', 'unknown'))
                result['resume_name'] = resume_data.get('baseInfo', {}).get('userName', '未知')
                results.append(result)
            except Exception as e:
                self.logger.error(f"Resume {resume.get('encrypt_user_id')} evaluation failed: {e}")
                continue
        return results

    def get_stats(self) -> Dict[str, Any]:
        stats = {
            'model': self.config.get('model'),
            'provider': self.config.get('provider'),
            'cache_enabled': self.cache is not None
        }
        if self.cache:
            stats['cache'] = self.cache.get_stats()
        return stats
