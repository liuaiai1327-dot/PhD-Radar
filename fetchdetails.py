import hashlib,json,time, httpx, gzip, logging
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
from sources import ROOT
from datetime import datetime, timezone

hosts={'Academic Positions':'academicpositions.com','ETH Zürich':'jobs.ethz.ch','FindAPhD':'www.findaphd.com','AcademicTransfer':'www.academictransfer.com','FAPESP':'oportunidades.fapesp.br'}
def read_detail(row):
    path=ROOT/'cache'/(row['id']+'.gz')
    return gzip.decompress(path.read_bytes()),datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat(timespec='seconds')
def retrieve(group):
    good=0
    with httpx.Client(timeout=12,follow_redirects=True,headers={'User-Agent':'PhDRadar/1.0 (personal academic vacancy tracker)'}) as client:
        for row in group:
            path=ROOT/'cache'/(row['id']+'.gz')
            signature=hashlib.sha256(json.dumps({k:v for k,v in row.items() if k not in ('first','last','seen')},sort_keys=True).encode()).hexdigest()
            marker=path.with_suffix('.input')
            changed=marker.exists() and marker.read_text()!=signature
            if path.exists() and not changed and time.time()-path.stat().st_mtime < 12*3600:
                if not marker.exists():marker.write_text(signature)
                continue
            if urlparse(row['url']).hostname!=hosts.get(row['source']):continue
            try:
                res=client.get(row['url'])
                if res.status_code in (403,429):break
                res.raise_for_status()
                if len(res.content)<2000:continue
                tmp=path.with_suffix('.part')
                tmp.write_bytes(gzip.compress(res.content,compresslevel=3))
                tmp.replace(path)
                marker.write_text(signature)
                good+=1
            except httpx.HTTPError as e:logging.info('%s: %s',row['id'],type(e).__name__)
            time.sleep(.45)
    return good
def fetch(rows):
    (ROOT/'cache').mkdir(exist_ok=True)
    groups=[[r for r in rows if r['source']==src and not r.get('stale')] for src in hosts]
    for group in groups:group.sort(key=lambda r:(r['kind']=='check',not r['deadline']))
    # Limit concurrent requests to two per site and use separate connections for different sites.
    with ThreadPoolExecutor(6) as pool:
        return sum(pool.map(retrieve,[*groups[1:],groups[0][::2],groups[0][1::2]]))
if __name__=='__main__':
    from sources import saved
    print(fetch(saved()['results']))
