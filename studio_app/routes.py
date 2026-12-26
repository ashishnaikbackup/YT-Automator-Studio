import uuid
from pathlib import Path
from flask import jsonify,request,send_file
from pydantic import ValidationError
from .models import Project,VideoAsset
from .providers import PixabayVideos,CommonsVideos,ProviderError
from .media import download_asset,safe_name,probe
from .narration import generate_narration,NarrationError,VOICES
from .render import render_project,RenderError
from .research import ResearchBrief,build_research_plan

def register_routes(app):
    def cfg(): return app.extensions['studio_settings']
    @app.get('/')
    def home(): return send_file(cfg().root/'web'/'studio.html')
    @app.get('/api/health')
    def health(): return jsonify({'status':'ok','stage':'narration-enabled-foundation'})
    @app.get('/api/narration/voices')
    def voices(): return jsonify(voices=sorted(VOICES))
    @app.post('/api/narration/generate')
    def narration():
        d=request.get_json(silent=True) or {}
        text=d.get('text',''); voice=d.get('voice','en-US-AriaNeural')
        if not isinstance(text,str) or not isinstance(voice,str): return jsonify(error='Text and voice must be strings'),400
        name=uuid.uuid4().hex+'.mp3'; dest=cfg().workspace/'narration'/name
        try:
            result=generate_narration(text,voice,dest,d.get('rate','+0%'))
            return jsonify(audio_path=str(dest),words_path=str(dest.with_suffix('.words.json')),word_count=len(result['words']),voice=voice,download_url='/api/narration/audio/'+name)
        except NarrationError as e: return jsonify(error=str(e)),422
    @app.get('/api/narration/audio/<name>')
    def narration_audio(name):
        if Path(name).name!=name: return jsonify(error='Invalid name'),400
        p=cfg().workspace/'narration'/name
        return send_file(p,mimetype='audio/mpeg') if p.is_file() else (jsonify(error='Not found'),404)
    @app.post('/api/audio/upload')
    def audio_upload():
        uploaded=request.files.get('audio')
        if not uploaded or not uploaded.filename: return jsonify(error='Choose an audio file'),400
        suffix=Path(uploaded.filename).suffix.lower()
        if suffix not in {'.mp3','.wav','.m4a','.aac','.ogg','.flac'}: return jsonify(error='Supported audio formats: MP3, WAV, M4A, AAC, OGG and FLAC'),400
        folder=cfg().workspace/'audio'; folder.mkdir(parents=True,exist_ok=True)
        name=uuid.uuid4().hex+suffix; target=folder/name
        uploaded.save(target)
        if target.stat().st_size>25*1024*1024:
            target.unlink(missing_ok=True); return jsonify(error='Audio file must be 25 MB or smaller'),413
        return jsonify(audio_path=str(target),preview_url='/api/audio/preview/'+name)
    @app.get('/api/audio/preview/<name>')
    def audio_preview(name):
        if Path(name).name!=name: return jsonify(error='Invalid name'),400
        root=(cfg().workspace/'audio').resolve(); p=(root/name).resolve()
        if root not in p.parents or not p.is_file(): return jsonify(error='Not found'),404
        return send_file(p,conditional=True)
    @app.get('/api/media/preview/<name>')
    def media_preview(name):
        if Path(name).name!=name: return jsonify(error='Invalid name'),400
        root=(cfg().workspace/'media').resolve(); p=(root/name).resolve()
        if root not in p.parents or not p.is_file(): return jsonify(error='Not found'),404
        return send_file(p,conditional=True)
    @app.post('/api/media/search')
    def search():
        d=request.get_json(silent=True) or {}; q=(d.get('query') or '').strip(); provider=d.get('provider','commons')
        if not q or len(q)>160: return jsonify(error='Enter a search phrase of 1–160 characters'),400
        try:
            items=PixabayVideos(cfg().pixabay_key).search(q) if provider=='pixabay' else CommonsVideos().search(q) if provider=='commons' else None
            if items is None: return jsonify(error='Unknown provider'),400
            return jsonify(items=[x.model_dump() for x in items])
        except ProviderError as e: return jsonify(error=str(e)),400
        except Exception as e: return jsonify(error='Provider search failed: '+str(e)),502
    @app.post('/api/media/download')
    def download():
        d=request.get_json(silent=True) or {}
        try: asset=VideoAsset.model_validate(d.get('asset'))
        except ValidationError as e: return jsonify(error=e.errors(include_url=False)),400
        dest=cfg().workspace/'media'/(safe_name(asset.provider+'_'+asset.provider_id)+'.mp4')
        try:
            if not dest.exists(): download_asset(asset,dest,cfg().max_asset_mb*1024*1024)
            details=probe(dest); asset.local_path=str(dest)
            return jsonify(asset=asset.model_dump(),probe=details)
        except Exception as e:
            dest.unlink(missing_ok=True); return jsonify(error=str(e)),422
    @app.post('/api/research/plan')
    def research_plan():
        d=request.get_json(silent=True) or {}
        try: brief=ResearchBrief.model_validate(d)
        except ValidationError as e: return jsonify(error=e.errors(include_url=False)),400
        return jsonify(plan=build_research_plan(brief))
    @app.post('/api/project/render')
    def render():
        d=request.get_json(silent=True) or {}
        try: project=Project.model_validate(d.get('project'))
        except ValidationError as e: return jsonify(error=e.errors(include_url=False)),400
        media_root=(cfg().workspace/'media').resolve()
        narration_root=(cfg().workspace/'narration').resolve()
        audio_root=(cfg().workspace/'audio').resolve()
        if project.music_path:
            music=Path(project.music_path).resolve()
            if audio_root not in music.parents or not music.is_file(): return jsonify(error='Music file is outside the local audio library'),400
        for scene in project.scenes:
            if not scene.asset or not scene.asset.local_path: return jsonify(error='Every scene needs downloaded footage'),400
            p=Path(scene.asset.local_path).resolve()
            if media_root not in p.parents or not p.is_file(): return jsonify(error='Scene file is outside the local media library'),400
            if scene.sound_effect_path:
                fx=Path(scene.sound_effect_path).resolve()
                if audio_root not in fx.parents or not fx.is_file(): return jsonify(error='Sound effect file is outside the local audio library'),400
            if scene.narration_audio_path:
                a=Path(scene.narration_audio_path).resolve()
                if narration_root not in a.parents or not a.is_file(): return jsonify(error='Narration file is outside the local narration library'),400
        job=app.extensions['render_jobs'].start(project)
        return jsonify(job),202
    @app.get('/api/render/<job_id>')
    def render_status(job_id):
        if len(job_id)!=32 or any(ch not in '0123456789abcdef' for ch in job_id): return jsonify(error='Invalid job id'),400
        job=app.extensions['render_jobs'].get(job_id)
        return jsonify(job) if job else (jsonify(error='Render job not found'),404)
    @app.post('/api/render/<job_id>/cancel')
    def cancel_render(job_id):
        if len(job_id)!=32 or any(ch not in '0123456789abcdef' for ch in job_id): return jsonify(error='Invalid job id'),400
        job=app.extensions['render_jobs'].cancel(job_id)
        return jsonify(job) if job else (jsonify(error='Render job not found'),404)
    @app.get('/api/exports/<name>')
    def export(name):
        if Path(name).name!=name: return jsonify(error='Invalid name'),400
        p=cfg().exports/name
        return send_file(p,as_attachment=True) if p.is_file() else (jsonify(error='Not found'),404)
