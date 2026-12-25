import re, requests, subprocess, json
from pathlib import Path
from urllib.parse import urlparse
from .models import VideoAsset
ALLOWED={'pixabay.com','cdn.pixabay.com','upload.wikimedia.org','commons.wikimedia.org'}
def safe_name(s): return (re.sub(r'[^a-zA-Z0-9_-]+','_',s).strip('_') or 'asset')[:80]
def download_asset(asset:VideoAsset,dest:Path,max_bytes:int):
    host=urlparse(asset.download_url).hostname or ''
    if urlparse(asset.download_url).scheme!='https' or not any(host==h or host.endswith('.'+h) for h in ALLOWED): raise ValueError('Untrusted media download host')
    dest.parent.mkdir(parents=True,exist_ok=True); tmp=dest.with_suffix(dest.suffix+'.part'); size=0
    try:
        with requests.get(asset.download_url,stream=True,timeout=(10,45),headers={'User-Agent':'YT-Automator-Studio/0.2'}) as r:
            r.raise_for_status(); ctype=r.headers.get('Content-Type','').lower()
            if ctype and not (ctype.startswith('video/') or 'octet-stream' in ctype): raise ValueError('Provider returned non-video content')
            if int(r.headers.get('Content-Length') or 0)>max_bytes: raise ValueError('Asset exceeds size limit')
            with tmp.open('wb') as f:
                for chunk in r.iter_content(1024*1024):
                    if not chunk: continue
                    size+=len(chunk)
                    if size>max_bytes: raise ValueError('Asset exceeds size limit')
                    f.write(chunk)
        if size<1024: raise ValueError('Downloaded file is too small')
        tmp.replace(dest); return dest
    except Exception: tmp.unlink(missing_ok=True); raise
def probe(path:Path):
    proc=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_type,width,height','-of','json',str(path)],capture_output=True,text=True,timeout=30)
    if proc.returncode: raise RuntimeError('ffprobe could not validate this media file')
    return json.loads(proc.stdout)
