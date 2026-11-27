from pydantic_settings import BaseSettings,SettingsConfigDict
from pathlib import Path
class Settings(BaseSettings):
    app_api_key:str=""
    database_url:str="postgresql+psycopg://postgres:postgres@127.0.0.1:5433/filmstudio"
    ai_mode:str="live"
    image_provider:str="cloudflare"
    cloudflare_account_id:str=""
    cloudflare_api_token:str=""
    cloudflare_image_model:str="@cf/black-forest-labs/flux-2-klein-4b"
    openai_base_url:str="https://api.openai.com/v1"
    openai_api_key:str=""
    openai_model:str="gpt-4o-mini"
    comfyui_url:str="http://127.0.0.1:8188"
    model_config=SettingsConfigDict(env_file=".env",extra="ignore")
settings=Settings()
Path("data").mkdir(exist_ok=True)
Path("storage/assets").mkdir(parents=True,exist_ok=True)
