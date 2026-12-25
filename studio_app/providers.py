import requests
from .models import VideoAsset

class ProviderError(RuntimeError): pass

class PixabayVideos:
    endpoint='https://pixabay.com/api/videos/'
    def __init__(self,key): self.key=key
    def search(self,query,limit=12):
        if not self.key: raise ProviderError('Pixabay needs PIXABAY_API_KEY in .env')
        r=requests.get(self.endpoint,params={'key':self.key,'q':query,'safesearch':'true','per_page':min(max(limit,3),200)},timeout=(5,25)); r.raise_for_status()
        out=[]
        for hit in r.json().get('hits',[]):
            variants=hit.get('videos') or {}; v=variants.get('medium') or variants.get('small') or variants.get('large') or {}
            if not v.get('url'): continue
            out.append(VideoAsset(provider='pixabay',provider_id=str(hit.get('id')),title=hit.get('tags') or 'Pixabay video',page_url=hit.get('pageURL') or 'https://pixabay.com/videos/',download_url=v['url'],duration=hit.get('duration'),creator=hit.get('user'),license_name='Pixabay Content License',license_url='https://pixabay.com/service/license-summary/',preview_url=v.get('thumbnail')))
        return out

class CommonsVideos:
    endpoint='https://commons.wikimedia.org/w/api.php'
    def search(self,query,limit=12):
        r=requests.get(self.endpoint,params={'action':'query','format':'json','formatversion':'2','generator':'search','gsrsearch':f'filetype:video {query}','gsrnamespace':6,'gsrlimit':min(max(limit,1),50),'prop':'imageinfo','iiprop':'url|extmetadata|mime'},headers={'User-Agent':'YT-Automator-Studio/0.2'},timeout=(5,25)); r.raise_for_status()
        out=[]
        for page in r.json().get('query',{}).get('pages',[]):
            info=(page.get('imageinfo') or [{}])[0]
            if not info.get('mime','').startswith('video/') or not info.get('url'): continue
            meta=info.get('extmetadata') or {}
            def val(k): return ((meta.get(k) or {}).get('value') or '').strip()
            title=page.get('title','Commons video')
            out.append(VideoAsset(provider='wikimedia-commons',provider_id=str(page.get('pageid')),title=title,page_url='https://commons.wikimedia.org/wiki/'+title.replace(' ','_'),download_url=info['url'],creator=val('Artist') or None,license_name=val('LicenseShortName') or None,license_url=val('LicenseUrl') or None,preview_url=info.get('thumburl')))
        return out
