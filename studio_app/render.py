import subprocess
import json
import tempfile
import time
import threading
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

def render_project(project:Project,output:Path,progress_callback=None,cancel_event=None):
    missing=[s.id for s in project.scenes if not s.asset or not s.asset.local_path]
    if missing: raise RenderError('Download footage for every scene first: '+', '.join(missing))
    total=sum(s.duration for s in project.scenes)
    args=[ffmpeg_path(),'-y']
    for scene in project.scenes: args += ['-i',scene.asset.local_path]
    narration={}; next_input=len(project.scenes)
    for i,scene in enumerate(project.scenes):
        if scene.narration_audio_path:
            narration[i]=next_input; args += ['-i',scene.narration_audio_path]; next_input+=1
    effects={}
    for i,scene in enumerate(project.scenes):
        if scene.sound_effect_path:
            effects[i]=next_input; args += ['-i',scene.sound_effect_path]; next_input+=1
    music=None
    if project.music_path:
        music=next_input; args += ['-stream_loop','-1','-i',project.music_path]
    filters=[]
    for i,scene in enumerate(project.scenes):
        video_chain=f'trim=start={scene.trim_start}:duration={scene.duration},setpts=PTS-STARTPTS,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={project.fps},setsar=1,format=yuv420p'
        if i > 0 and scene.transition_in == 'fade':
            video_chain += ',fade=t=in:st=0:d=0.35:color=black'
        filters.append(f'[{i}:v]{video_chain}[v{i}]')
        if i in narration:
            filters.append(f'[{narration[i]}:a]atrim=duration={scene.duration},asetpts=PTS-STARTPTS,apad,atrim=duration={scene.duration},aresample=48000[a{i}]')
        else:
            filters.append(f'anullsrc=channel_layout=stereo:sample_rate=48000,atrim=duration={scene.duration}[a{i}]')
    pairs=''.join(f'[v{i}][a{i}]' for i in range(len(project.scenes)))
    filters.append(f'{pairs}concat=n={len(project.scenes)}:v=1:a=1[vbase][voice]')
    audio_inputs=['[voice]']
    scene_offset=0.0
    for i,scene in enumerate(project.scenes):
        if i in effects:
            delay=round((scene_offset+scene.sound_effect_offset)*1000)
            effect_duration=max(0.01,scene.duration-scene.sound_effect_offset)
            filters.append(f'[{effects[i]}:a]aresample=48000,atrim=duration={effect_duration},asetpts=PTS-STARTPTS,volume={scene.sound_effect_volume},adelay={delay}|{delay},apad,atrim=duration={total}[fx{i}]')
            audio_inputs.append(f'[fx{i}]')
        scene_offset+=scene.duration
    audio_label='[voice]'
    if len(audio_inputs)>1:
        filters.append(''.join(audio_inputs)+f'amix=inputs={len(audio_inputs)}:duration=first:dropout_transition=0,alimiter=limit=0.95[voicefx]')
        audio_label='[voicefx]'
    if music is not None:
        fade_start=max(0,total-project.music_fade_out)
        filters.append(f'[{music}:a]aresample=48000,atrim=duration={total},asetpts=PTS-STARTPTS,volume={project.music_volume},afade=t=in:st=0:d={project.music_fade_in},afade=t=out:st={fade_start}:d={project.music_fade_out}[music]')
        if project.music_ducking:
            filters.append(f'[music]{audio_label}sidechaincompress=threshold=0.025:ratio=8:attack=25:release=350[ducked]')
            music_label='[ducked]'
        else:
            music_label='[music]'
        filters.append(f'{audio_label}{music_label}amix=inputs=2:duration=first:dropout_transition=2,alimiter=limit=0.95[aout]')
        audio_label='[aout]'
    caption_file=output.with_suffix('.captions.ass')
    caption_count=build_word_captions(project.scenes,caption_file)
    video_label='[vbase]'
    if caption_count:
        filters.append(f'[vbase]subtitles=filename={_filter_path(caption_file)}[vout]')
        video_label='[vout]'
    args+=['-filter_complex',';'.join(filters),'-map',video_label,'-map',audio_label,'-t',str(total),'-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-r',str(project.fps),'-progress','pipe:1','-nostats',str(output)]
    output.parent.mkdir(parents=True,exist_ok=True)
    if cancel_event is not None and cancel_event.is_set(): raise RenderError('Render cancelled')
    with tempfile.TemporaryFile(mode='w+t',encoding='utf-8') as error_log:
        import queue
        progress_lines=queue.Queue()
        proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=error_log,text=True,bufsize=1)
        def read_progress():
            try:
                for item in proc.stdout:
                    progress_lines.put(item)
            finally:
                progress_lines.put(None)
        reader=threading.Thread(target=read_progress,name='ffmpeg-progress-reader',daemon=True)
        reader.start()
        started=time.monotonic()
        finished=False
        try:
            while not finished:
                if cancel_event is not None and cancel_event.is_set():
                    proc.terminate()
                    try: proc.wait(timeout=8)
                    except subprocess.TimeoutExpired: proc.kill(); proc.wait()
                    raise RenderError('Render cancelled')
                if time.monotonic()-started > 1800:
                    proc.kill(); proc.wait()
                    raise RenderError('Render timed out after 30 minutes')
                try:
                    line=progress_lines.get(timeout=0.2)
                except queue.Empty:
                    if proc.poll() is not None:
                        finished=True
                    continue
                if line is None:
                    finished=True
                    continue
                if '=' in line:
                    key,value=line.strip().split('=',1)
                    if key in {'out_time_us','out_time_ms'}:
                        try:
                            seconds=int(value)/1_000_000
                            if progress_callback: progress_callback(min(0.95,max(0.0,seconds/total)),'rendering')
                        except (ValueError,ZeroDivisionError): pass
                    elif key=='progress' and value=='end' and progress_callback:
                        progress_callback(0.96,'validating')
            code=proc.wait(timeout=30)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            if proc.stdout:
                proc.stdout.close()
        if code:
            error_log.seek(0); raise RenderError(error_log.read()[-3000:])
    if not output.is_file() or output.stat().st_size < 1024: raise RenderError('Rendered file is missing or unexpectedly small')
    if cancel_event is not None and cancel_event.is_set(): output.unlink(missing_ok=True); raise RenderError('Render cancelled')
    verify=subprocess.run([ffmpeg_path(),'-v','error','-i',str(output),'-f','null','-'],capture_output=True,text=True,timeout=600)
    if verify.returncode: raise RenderError('Export decode validation failed: '+verify.stderr[-2000:])
    probe_result=subprocess.run([ffmpeg_path(),'-hide_banner','-i',str(output)],capture_output=True,text=True,timeout=30)
    metadata_text=probe_result.stderr
    video_line=next((line.strip() for line in metadata_text.splitlines() if 'Video:' in line),None)
    audio_line=next((line.strip() for line in metadata_text.splitlines() if 'Audio:' in line),None)
    if not video_line or 'h264' not in video_line.lower() or '1080x1920' not in video_line:
        raise RenderError('Export metadata validation failed: expected H.264 video at 1080x1920')
    if not audio_line or 'aac' not in audio_line.lower():
        raise RenderError('Export metadata validation failed: expected AAC audio')
    import re
    duration_match=re.search(r'Duration: (\d+):(\d+):(\d+(?:\.\d+)?)',metadata_text)
    if not duration_match:
        raise RenderError('Export metadata validation failed: duration is unavailable')
    actual_duration=int(duration_match.group(1))*3600+int(duration_match.group(2))*60+float(duration_match.group(3))
    if abs(actual_duration-total)>max(0.75,total*0.02):
        raise RenderError(f'Export duration mismatch: expected about {total:.2f}s, got {actual_duration:.2f}s')
    if progress_callback: progress_callback(0.99,'writing_manifest')
    manifest=output.with_suffix('.sources.json')
    manifest.write_text(json.dumps({'project_title':project.title,'output':output.name,'assets':[{'scene_id':scene.id,'title':scene.asset.title,'provider':scene.asset.provider,'provider_id':scene.asset.provider_id,'source_url':scene.asset.page_url,'creator':scene.asset.creator,'license_name':scene.asset.license_name,'license_url':scene.asset.license_url} for scene in project.scenes]},indent=2,ensure_ascii=False),encoding='utf-8')
    if progress_callback: progress_callback(1.0,'complete')
    return {'path':str(output),'width':1080,'height':1920,'fps':project.fps,'video_codec':'h264','audio':'narration, timed sound effects and optional ducked background music','duration':total,'word_caption_events':caption_count,'caption_file':str(caption_file),'source_manifest':str(manifest),'decode_validation':'passed','metadata_validation':'passed','actual_duration':actual_duration,'video_stream':video_line,'audio_stream':audio_line}
