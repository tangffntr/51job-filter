import json
import hashlib
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, Optional


class CacheManager:

    def __init__(self, cache_dir: str = './data/cache/ai_scoring', ttl_days: int = 7):
        self.cache_dir = Path(cache_dir)
        self.ttl_days = ttl_days
        self.logger = logging.getLogger('jobfilter.ai.cache')
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'deletes': 0
        }

    def get(self, resume_id: str, dimension: str, params: Optional[Dict] = None) -> Optional[Dict[str, Any]]:
        cache_key = self._generate_cache_key(resume_id, dimension, params)
        cache_file = self.cache_dir / f"{cache_key}.json"

        if not cache_file.exists():
            self.stats['misses'] += 1
            self.logger.debug(f"Cache miss: {cache_key}")
            return None

        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)

            cache_time = datetime.fromisoformat(cache_data.get('timestamp', ''))
            if datetime.now() - cache_time > timedelta(days=self.ttl_days):
                cache_file.unlink()
                self.stats['misses'] += 1
                self.stats['deletes'] += 1
                self.logger.info(f"Cache expired: {cache_key}")
                return None

            self.stats['hits'] += 1
            self.logger.info(f"Cache hit: {cache_key}")
            return cache_data.get('result')

        except (json.JSONDecodeError, ValueError, KeyError) as e:
            self.logger.warning(f"Cache read failed: {cache_key}, error: {e}")
            if cache_file.exists():
                cache_file.unlink()
            return None

    def set(self, resume_id: str, dimension: str, result: Dict[str, Any],
            params: Optional[Dict] = None) -> bool:
        cache_key = self._generate_cache_key(resume_id, dimension, params)
        cache_file = self.cache_dir / f"{cache_key}.json"

        cache_data = {
            'timestamp': datetime.now().isoformat(),
            'resume_id': resume_id,
            'dimension': dimension,
            'params': params or {},
            'result': result
        }

        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)
            self.stats['sets'] += 1
            self.logger.info(f"Cache saved: {cache_key}")
            return True
        except (IOError, TypeError) as e:
            self.logger.error(f"Cache save failed: {cache_key}, error: {e}")
            return False

    def _generate_cache_key(self, resume_id: str, dimension: str, params: Optional[Dict] = None) -> str:
        key_parts = [resume_id, dimension]
        if params:
            sorted_params = sorted(params.items())
            params_str = json.dumps(sorted_params, ensure_ascii=False, sort_keys=True)
            key_parts.append(params_str)
        key_string = '|'.join(key_parts)
        return hashlib.md5(key_string.encode('utf-8')).hexdigest()

    def clear(self, resume_id: Optional[str] = None, dimension: Optional[str] = None):
        if resume_id and dimension:
            cache_key = self._generate_cache_key(resume_id, dimension, None)
            cache_file = self.cache_dir / f"{cache_key}.json"
            if cache_file.exists():
                cache_file.unlink()
                self.stats['deletes'] += 1
                self.logger.info(f"Cache cleared: {cache_key}")
        elif resume_id:
            for cache_file in self.cache_dir.glob(f"*{resume_id}*.json"):
                cache_file.unlink()
                self.stats['deletes'] += 1
        elif dimension:
            for cache_file in self.cache_dir.glob(f"*{dimension}*.json"):
                cache_file.unlink()
                self.stats['deletes'] += 1
        else:
            for cache_file in self.cache_dir.glob('*.json'):
                cache_file.unlink()
                self.stats['deletes'] += 1
            self.logger.info("All cache cleared")

    def cleanup_expired(self):
        expired_count = 0
        now = datetime.now()
        for cache_file in self.cache_dir.glob('*.json'):
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    cache_data = json.load(f)
                cache_time = datetime.fromisoformat(cache_data.get('timestamp', ''))
                if now - cache_time > timedelta(days=self.ttl_days):
                    cache_file.unlink()
                    expired_count += 1
                    self.stats['deletes'] += 1
            except (json.JSONDecodeError, ValueError):
                cache_file.unlink()
                expired_count += 1
                self.stats['deletes'] += 1
        self.logger.info(f"Expired cache cleanup done, deleted {expired_count} files")

    def get_stats(self) -> Dict[str, Any]:
        total = self.stats['hits'] + self.stats['misses']
        hit_rate = self.stats['hits'] / total if total > 0 else 0
        cache_files = list(self.cache_dir.glob('*.json'))
        cache_size = sum(f.stat().st_size for f in cache_files) / 1024
        return {
            'hits': self.stats['hits'],
            'misses': self.stats['misses'],
            'sets': self.stats['sets'],
            'deletes': self.stats['deletes'],
            'hit_rate': f"{hit_rate * 100:.1f}%",
            'cache_files': len(cache_files),
            'cache_size_kb': f"{cache_size:.1f}",
            'cache_dir': str(self.cache_dir)
        }
