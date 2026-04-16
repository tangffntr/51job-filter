from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from src.infrastructure.database import Setting


class SettingsService:
    def __init__(self, db: Session):
        self.db = db

    def get_setting(self, key: str) -> Optional[Dict[str, Any]]:
        s = self.db.query(Setting).filter(Setting.key == key).first()
        if s:
            return {"key": s.key, "value": s.value, "updated_at": s.updated_at.isoformat() if s.updated_at else None}
        return None

    def set_setting(self, key: str, value: Any) -> Dict[str, Any]:
        s = self.db.query(Setting).filter(Setting.key == key).first()
        if s:
            s.value = value
            s.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        else:
            s = Setting(key=key, value=value)
            s.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
            self.db.add(s)
        self.db.commit()
        self.db.refresh(s)
        return {"key": s.key, "value": s.value, "updated_at": s.updated_at.isoformat() if s.updated_at else None}

    def get_all_settings(self) -> Dict[str, Any]:
        settings = self.db.query(Setting).all()
        return {s.key: s.value for s in settings}

    def init_defaults(self):
        from pathlib import Path
        import json

        defaults = {
            "backend_url": "http://localhost:8000",
            "auto_scoring": True,
            "greeting_message": "",
            "mandatory_rules": {},
            "ai_prompts": {},
        }

        rules_path = Path(__file__).parent.parent.parent / "rules" / "default_rules.json"
        if rules_path.exists():
            with open(rules_path, 'r', encoding='utf-8') as f:
                rules_data = json.load(f)
            defaults["scoring_rules"] = rules_data
            defaults["ai_config"] = rules_data.get("ai_config", {
                "enabled": False,
                "provider": "deepseek",
                "api_base": "https://api.siliconflow.cn/v1",
                "model": "deepseek-ai/DeepSeek-V3.2",
                "api_key": "",
                "temperature": 0.3,
                "max_tokens": 1000,
                "batch_size": 5,
                "timeout": 240,
                "max_retries": 3,
                "cache_enabled": False,
                "mock_mode": False,
            })

        for key, value in defaults.items():
            existing = self.db.query(Setting).filter(Setting.key == key).first()
            if not existing:
                s = Setting(key=key, value=value)
                s.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
                self.db.add(s)
        self.db.commit()
