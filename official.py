"""Follow public vacancy pages on known university portals. Never open a submission form."""
import json,time,re
from collections import defaultdict
from urllib.parse import urljoin,urlparse
from concurrent.futures import ThreadPoolExecutor
from sources import ROOT,get,txt,val,now
from audit import normalize
def read():
    p=ROOT/'data/official.json'
    return json.loads(p.read_text()) if p.exists() else {}
def check_links(checks,rows):
    old=read();targets=defaultdict(list)
    for row in rows:
        link=checks.get(row['id'],{}).get('apply')
        if not link:continue
        u=urlparse(link);host=u.hostname
        if host in ['kth.varbi.com','tue.varbi.com','kidoktorand.varbi.com','su.varbi.com','kau.varbi.com','oulunyliopisto.varbi.com'] and '/what:job/' in u.path or host in ['www.jobs.ethz.ch','utwentecareers.nl'] and ('/vacancies/' in u.path or '/job/' in u.path):
            targets[host].append((row,link))
    def process(items):
        for row,url in items:
            k=row['id']
            if k in old and old[k].get('via')==url and time.time()-old[k]['timestamp']<86400:continue
            try:
                d=get(url)
                t=normalize(row['title'])
                if t not in normalize(val(d,'//title')) and t not in normalize(val(d,'//h1')):continue
                for a in d.xpath('//a[@href]'):
                    href=urljoin(url,a.get('href'))
                    if re.fullmatch(r'apply (now|online now|for position)',txt(a),re.I) and href.startswith('https://') and urlparse(href).hostname in [urlparse(url).hostname,'emea2.softfactors.com','job.utwentecareers.nl']:
                        old[k]=dict(via=url,form=href,at=now(),timestamp=time.time());break
            except Exception:pass
            finally:time.sleep(.45)
    with ThreadPoolExecutor(4) as pool:list(pool.map(process,targets.values()))
    tmp=ROOT/'data/official.tmp'
    tmp.write_text(json.dumps(old,ensure_ascii=False))
    tmp.replace(ROOT/'data/official.json')
    return old
if __name__=='__main__':
    from sources import saved
    print(len(check_links(json.load(open('data/checks.json')),saved()['results'])))
