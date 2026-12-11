import os
from backend.app.config.base import BaseConfig


class ProdConfig(BaseConfig):
    DEBUG: bool = False
    
    prod_database_url: str = os.getenv("DATABASE_URL", "")
    if prod_database_url.startswith("postgres://"):
        prod_database_url = prod_database_url.replace("postgres://", "postgresql://", 1)
        
    SQLALCHEMY_DATABASE_URI: str = prod_database_url

    database_pool_recycle_seconds: int = 300
    database_pool_size: int = 5
    database_pool_overflow: int = 2
    database_pool_timeout_seconds: int = 10

    SQLALCHEMY_ENGINE_OPTIONS: dict[str, int | bool] = {
        "pool_pre_ping": True,
        "pool_recycle": database_pool_recycle_seconds,
        "pool_size": database_pool_size,
        "max_overflow": database_pool_overflow,
        "pool_timeout": database_pool_timeout_seconds,
    }
