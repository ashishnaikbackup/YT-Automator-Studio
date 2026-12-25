import subprocess
from pathlib import Path
from .models import Project
from .captions import build_word_captions

class RenderError(RuntimeError): pass

def ffmpeg_path():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        raise RenderError('FFmpeg runtime is unavailable. Reinstall requirements.txt.') from exc

def _filter_path(path):
    return str(path.resolve()).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")

def render_project(project:Project,output:Path):
    missing=[s.id for s in project.scenes if not s.asset or not s.asset.local_path]
    if missing: raise RenderError('Download footage for every scene first: '+', '.join(missing))
    args=[ffmpeg_path(),'-y']
    for scene in project.scenes: args += ['-i',scene.asset.local_path]
    audio_indices={}; next_audio=len(project.scenes)
    for i,scene in enumerate(project.scenes):
        if scene.narration_audio_path:
            audio_indices[i]=next_audio; args += ['-i',scene.narration_audio_path]; next_audio+=1
    filters=[]
    for i,scene in enumerate(project.scenes):
        filters.append(f'[{i}:v]trim=start={scene.trim_start}:duration={scene.duration},setpts=PTS-STARTPTS,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={project.fps},setsar=1,format=yuv420p[v{i}]')
        if i in audio_indices:
            filters.append(f'[{audio_indices[i]}:a]atrim=duration={scene.duration},asetpts=PTS-STARTPTS,apad,atrim=duration={scene.duration},aresample=48000[a{i}]')
        else:
            filters.append(f'anullsrc=channel_layout=stereo:sample_rate=48000,atrim=duration={scene.duration}[a{i}]')
    labels=''.join(f'[v{i}][a{i}]' for i in range(len(project.scenes)))
    filters.append(f'{labels}concat=n={len(project.scenes)}:v=1:a=1[vbase][aout]')
    caption_file=output.with_suffix('.captions.ass')
    caption_count=build_word_captions(project.scenes,caption_file)
    video_label='[vbase]'
    if caption_count:
        filters.append(f'[vbase]subtitles=filename={_filter_path(caption_file)}[vout]')
        video_label='[vout]'
    args+=['-filter_complex',';'.join(filters),'-map',video_label,'-map','[aout]','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-r',str(project.fps),str(output)]
    output.parent.mkdir(parents=True,exist_ok=True)
    p=subprocess.run(args,capture_output=True,text=True,timeout=1800)
    if p.returncode: raise RenderError(p.stderr[-3000:])
    return {'path':str(output),'width':1080,'height':1920,'fps':project.fps,'video_codec':'h264','audio':'scene narration where generated; silence for scenes without narration','word_caption_events':caption_count,'caption_file':str(caption_file)}
