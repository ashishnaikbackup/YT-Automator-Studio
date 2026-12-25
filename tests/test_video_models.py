import pytest
from pydantic import ValidationError
from studio_app.models import Project,Scene,VideoAsset

def test_project_vertical_defaults():
    p=Project(title='Test',scenes=[Scene(id='s1',visual_query='ocean',duration=4)])
    assert (p.width,p.height,p.fps)==(1080,1920,30)

def test_scene_duration_limit():
    with pytest.raises(ValidationError): Scene(id='s1',visual_query='x',duration=31)

def test_asset_local_path_is_serializable():
    a=VideoAsset(provider='x',provider_id='1',title='clip',page_url='https://x',download_url='https://x/a.mp4',local_path='/tmp/a.mp4')
    assert a.model_dump()['local_path']=='/tmp/a.mp4'
