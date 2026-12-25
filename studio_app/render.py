import subprocess
from pathlib import Path
from .models import Project

class RenderError(RuntimeError): pass

def ffmpeg_path():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        raise RenderError('FFmpeg runtime is unavailable. Reinstall requirements.txt.') from exc

def render_project(project:Project,output:Path):
    missing=[s.id for s in project.scenes if not s.asset or not s.asset.local_path]
    if missing: raise RenderError('Download footage for every scene first: '+', '.join(missing))
    args=[ffmpeg_path(),'-y']; filters=[]
    for scene in project.scenes: args+=['-i',scene.asset.local_path]
    for i,scene in enumerate(project.scenes):
        filters.append(f'[{i}:v]trim=duration={scene.duration},setpts=PTS-STARTPTS,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={project.fps},setsar=1,format=yuv420p[v{i}]')
    labels=''.join(f'[v{i}]' for i in range(len(project.scenes)))
    filters.append(f'{labels}concat=n={len(project.scenes)}:v=1:a=0[vout]')
    args+=['-filter_complex',';'.join(filters),'-map','[vout]','-an','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart','-r',str(project.fps),str(output)]
    output.parent.mkdir(parents=True,exist_ok=True)
    p=subprocess.run(args,capture_output=True,text=True,timeout=1800)
    if p.returncode: raise RenderError(p.stderr[-2000:])
    return {'path':str(output),'width':1080,'height':1920,'fps':project.fps,'video_codec':'h264','audio':'silent draft; narration and mix are future milestones'}
