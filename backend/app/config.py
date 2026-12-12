from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    es_url: str = ""
    es_username: str = "elastic"
    es_password: str = ""
    es_index_prefix: str = "fp_"
    # 非空时启用阿里云 ES Agent 引擎版（Collection/Slice）模式，值为业务 Slice 名
    es_slice: str = ""

    dashscope_api_key: str = ""
    dashscope_base_url: str = ""
    embedding_model: str = "text-embedding-v4"
    embedding_dims: int = 1024
    llm_model: str = ""

    enable_query_parser: bool = False
    use_es_native_rrf: bool = False

    use_local_es: bool = False
    local_es_dir: str = "data/local_es"

    model_config = SettingsConfigDict(env_file=BACKEND_ROOT / ".env", extra="ignore")

    @property
    def local_es(self) -> bool:
        return self.use_local_es or not self.es_url

    @property
    def local_es_path(self) -> Path:
        p = Path(self.local_es_dir)
        return p if p.is_absolute() else BACKEND_ROOT / p

    @property
    def llm_available(self) -> bool:
        return bool(self.dashscope_api_key and self.dashscope_base_url and self.llm_model)

    @property
    def embedding_available(self) -> bool:
        return bool(self.dashscope_api_key and self.dashscope_base_url)


settings = Settings()


def alias(name: str) -> str:
    return f"{settings.es_index_prefix}{name}"


def physical(name: str) -> str:
    return f"{alias(name)}_v1"