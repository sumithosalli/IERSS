from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    MONGO_URI: str = "mongodb://localhost:27017"
    DB_NAME: str = "ierss"
    GEMINI_API_KEY: str = ""
    HF_TOKEN: str = ""

    class Config:
        env_file = ".env"


settings = Settings()
