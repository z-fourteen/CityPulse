from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")


@dataclass(frozen=True)
class DatabaseConfig:
    host: str = os.getenv("DB_HOST", "127.0.0.1")
    port: int = int(os.getenv("DB_PORT", "3306"))
    user: str = os.getenv("DB_USER", "root")
    password: str = os.getenv("DB_PASSWORD", "")
    database: str = os.getenv("DB_NAME", "CityPulse")
    charset: str = os.getenv("DB_CHARSET", "utf8mb4")


@dataclass(frozen=True)
class AMapConfig:
    web_key: str = os.getenv("AMAP_WEB_KEY", "")
    security_js_code: str = os.getenv("AMAP_SECURITY_JS_CODE", "")
    web_service_key: str = os.getenv("AMAP_WEB_SERVICE_KEY", "")
    service_host: str = os.getenv("AMAP_SERVICE_HOST", "")
    map_style: str = os.getenv("AMAP_MAP_STYLE", "amap://styles/normal")

    @property
    def is_configured(self) -> bool:
        return bool(self.web_key.strip())


db_config = DatabaseConfig()
amap_config = AMapConfig()
