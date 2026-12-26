from pydantic import BaseModel, Field, field_validator, model_validator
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
    title_overlay: str=Field(default='',max_length=80)
    transition_in: Literal['cut','fade']='cut'
    duration: float=Field(gt=0,le=30)
    trim_start: float=Field(default=0,ge=0)
    trim_end: float|None=Field(default=None,gt=0)
    asset: VideoAsset|None=None
    sound_effect_path: str|None=None
    sound_effect_volume: float=Field(default=0.55,ge=0,le=1)
    sound_effect_offset: float=Field(default=0,ge=0,le=30)

    @model_validator(mode='after')
    def apply_trim_range(self):
        if self.trim_end is not None:
            if self.trim_end <= self.trim_start: raise ValueError('Trim end must be greater than trim start')
            selected_duration=self.trim_end-self.trim_start
            if selected_duration > 30: raise ValueError('Selected clip duration cannot exceed 30 seconds')
            self.duration=selected_duration
        if self.sound_effect_offset >= self.duration:
            raise ValueError('Sound effect offset must be shorter than the scene duration')
        return self

class Project(BaseModel):
    title: str=Field(min_length=1,max_length=120)
    aspect_ratio: Literal['9:16']='9:16'
    width: Literal[1080]=1080
    height: Literal[1920]=1920
    fps: Literal[30,60]=30
    scenes: list[Scene]=Field(min_length=1,max_length=60)
    music_path: str|None=None
    music_volume: float=Field(default=0.22,ge=0,le=1)
    music_fade_in: float=Field(default=1.5,ge=0,le=10)
    music_fade_out: float=Field(default=2.0,ge=0,le=10)
    music_ducking: bool=True
    @field_validator('title')
    @classmethod
    def clean_title(cls,value): return value.strip()
