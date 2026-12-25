from pydantic import BaseModel, Field, field_validator
from typing import Literal

class VideoAsset(BaseModel):
    provider: str
    provider_id: str
    title: str
    page_url: str
    download_url: str
    duration: float|None=None
    creator: str|None=None
    license_name: str|None=None
    license_url: str|None=None
    preview_url: str|None=None
    local_path: str|None=None

class Scene(BaseModel):
    id: str
    narration: str=''
    narration_audio_path: str|None=None
    narration_words_path: str|None=None
    visual_query: str
    duration: float=Field(gt=0,le=30)
    asset: VideoAsset|None=None

class Project(BaseModel):
    title: str=Field(min_length=1,max_length=120)
    aspect_ratio: Literal['9:16']='9:16'
    width: Literal[1080]=1080
    height: Literal[1920]=1920
    fps: Literal[30,60]=30
    scenes: list[Scene]=Field(min_length=1,max_length=60)
    @field_validator('title')
    @classmethod
    def clean_title(cls,value): return value.strip()
