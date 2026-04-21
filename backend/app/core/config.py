from pydantic_settings import BaseSettings
from typing import Optional
import secrets

class Settings(BaseSettings):
    # 数据库
    DATABASE_URL: str = "sqlite:///./poly_qna.db"

    # JWT - 生产环境请使用环境变量设置 SECRET_KEY
    # 首次运行时会自动生成并保存到 .env 文件
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 小时

    # Agent
    AGENT_RUNTIME_ENDPOINT: Optional[str] = None
    ANTHROPIC_BASE_URL: str = "https://api.minimaxi.com/anthropic"
    ANTHROPIC_AUTH_TOKEN: str = ""
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "MiniMax-M2.7-highspeed"
    API_TIMEOUT_MS: int = 3000000

    # 知识目录 - V3 直接读取整理后的 MD 文档
    KNOWLEDGE_BASE_DIR: str = "G:/AI/Project/PolyQAv3/v3/data"

    class Config:
        env_file = ".env"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # 如果 SECRET_KEY 为空，自动生成并保存
        if not self.SECRET_KEY:
            self.SECRET_KEY = secrets.token_urlsafe(32)
            self._save_secret_key()

    def _save_secret_key(self):
        """自动保存 SECRET_KEY 到 .env 文件"""
        env_file = self.Config.env_file
        try:
            # 读取现有内容
            existing_content = ""
            try:
                with open(env_file, 'r') as f:
                    existing_content = f.read()
            except FileNotFoundError:
                pass

            # 检查是否已有 SECRET_KEY
            if "SECRET_KEY=" not in existing_content:
                with open(env_file, 'a') as f:
                    f.write(f"\nSECRET_KEY={self.SECRET_KEY}\n")
                print(f"[INFO] SECRET_KEY 已生成并保存到 {env_file}")
                print(f"[INFO] 请备份此密钥，重启后 token 不会失效")
        except Exception as e:
            print(f"[WARNING] 无法保存 SECRET_KEY: {e}")


settings = Settings()
