'''Application settings, read from the environment or a .env file.

Variable names match the ones the Express app used, so an existing .env keeps
working unchanged.
'''

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    database_url: str = 'postgresql://postgres:postgres@localhost:5432/shortly'
    port: int = 3000
    base_url: str = 'http://localhost:3000'


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    '''One .env parse per process.'''
    return Settings()
