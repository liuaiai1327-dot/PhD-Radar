"""Build a read-only publication. Only the allowlisted static files leave the build."""
import argparse,json,re,shutil
from publish import published, snapshot, ROOT
from app import work, state

def public_data():
    data=published()
    for row in data.get('pending',[]):
        if row.get('kind')!='check' or row['check'].get('confirmed') or not row['url'].startswith('https://'):
            raise ValueError('Unsafe candidate')
        row.pop('logo',None)
        for field in ('pay','method','proof','flag','degreeProof'):
            if row['check'].get(field):
                row['check'][field]=re.sub(r'[^\s@]+@[^\s@]+','[详见官网]',row['check'][field])
        for field in ('desc','evidence'):
            row[field]=re.sub(r'[^\s@]+@[^\s@]+','[详见官网]',row.get(field,''))
    for row in data['results']:
        row.pop('logo',None)
        row.pop('age',None)
        for name in ('desc','evidence'):
            row[name]=re.sub(r'[^\s@]+@[^\s@]+','[详见官网]',row.get(name,''))
        check=row['check']
        for field in ('pay','method','proof','flag','degreeProof'):
            if check.get(field):
                check[field]=re.sub(r'[^\s@]+@[^\s@]+','[详见官网]',check[field])
        if not all(check.get(k) for k in ('at','proof','official','pay','fundingUrl','confirmed')):
            raise ValueError('Incomplete official evidence')
        for url in [row['url'],check['official'],check['fundingUrl'],check.get('form'),check.get('apply')]:
            if url and not url.startswith('https://'):raise ValueError('Invalid link')
    return data

def build(scan=False,update=False):
    output=ROOT/'_site'
    if scan:
        previous=snapshot().get('time')
        work()
        if state['error'] or previous==snapshot().get('time'):raise RuntimeError('Scan failed')
    if scan or update:
        data=public_data()
        if not any(r['window']=='open' for r in data['results']):raise RuntimeError('No confirmed open calls')
        if scan and len(data['results'])<25:raise RuntimeError('Unexpectedly low coverage. Check university access before publishing.')
        path=ROOT/'public.json'
        path.with_suffix('.tmp').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
        path.with_suffix('.tmp').replace(path)
    data=json.loads((ROOT/'public.json').read_text(encoding='utf-8'))
    print('Publication',data['time'],len(data['results']),'verified records')
    if output.exists():shutil.rmtree(output)
    output.mkdir()
    for file in ['index.html','.nojekyll','public.json']:shutil.copyfile(ROOT/file,output/file)
    shutil.copytree(ROOT/'static',output/'static',ignore=shutil.ignore_patterns('logos','*.tmp','*.map','.DS_Store'))

if __name__=='__main__':
    args=argparse.ArgumentParser()
    mode=args.add_mutually_exclusive_group()
    mode.add_argument('--scan',action='store_true',help='Rescan and verify before publishing')
    mode.add_argument('--snapshot',action='store_true',help='Use the local verified data file')
    opt=args.parse_args()
    build(opt.scan,opt.snapshot)
