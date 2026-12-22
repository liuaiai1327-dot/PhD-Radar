"""Render a public university page only when its static response is an app shell."""
import os,sys,re,shutil,threading,time
from urllib.parse import urlsplit
from lxml import html
import httpx
from sources import txt

slots=threading.BoundedSemaphore(2)
def shell(doc):
 return bool(doc.xpath('//script[@src or @type="module"]') and not doc.xpath('//h1[normalize-space()]') and
             (len(txt(doc))<750 or re.search('enable javascript|requires javascript',txt(doc),re.I)))

def render(doc,url):
 # The caller checked the institution and final redirect. Chromium is offline. Only the
 # original document and bounded, read-only same-origin subrequests can be fulfilled.
 from playwright.sync_api import sync_playwright
 origin=urlsplit(url)
 if origin.scheme!='https' or origin.port not in (443,None) or origin.username is not None:raise ValueError('未确认动态页面来源')
 with slots,sync_playwright() as pw:
  choices=[shutil.which('chromium'),shutil.which('google-chrome'),'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']
  if sys.platform=='win32':
   choices.extend(os.path.join(os.environ[v],path) for v in ('PROGRAMFILES(X86)','PROGRAMFILES','LOCALAPPDATA') if v in os.environ for path in ('Microsoft/Edge/Application/msedge.exe','Google/Chrome/Application/chrome.exe'))
  browser=next((c for c in choices if c and os.path.isfile(c)),None)
  b=pw.chromium.launch(executable_path=browser,headless=True)
  try:
   ctx=b.new_context(offline=True,service_workers='block',accept_downloads=False)
   ctx.route_web_socket('**/*',lambda socket:socket.close())
   page=ctx.new_page()
   raw=html.tostring(doc,encoding='utf-8')
   deadline=time.monotonic()+9
   remaining=16
   def intercept(route):
    nonlocal remaining
    req=route.request
    try:
     if req.method!='GET':return route.abort()
     if req.resource_type=='document' and req.url==url and req.frame==page.main_frame:
      return route.fulfill(body=raw,content_type='text/html; charset=utf-8')
     p=urlsplit(req.url)
     if remaining<=0 or time.monotonic()>=deadline or req.resource_type not in ('script','xhr','fetch') or p.scheme!='https' or p.netloc!=origin.netloc or re.search(r'login|logout|subscribe|checkout|submit|/apply/',p.path,re.I):return route.abort()
     remaining-=1
     res=httpx.get(req.url,timeout=3,follow_redirects=False,headers={'User-Agent':'PhDRadar/1.2 (academic vacancies)'})
     if res.status_code!=200 or len(res.content)>3500000:return route.abort()
     return route.fulfill(body=res.content,content_type=res.headers.get('content-type','application/octet-stream'))
    except Exception:return route.abort()
   ctx.route('**/*',intercept)
   page.goto(url,timeout=11000,wait_until='domcontentloaded')
   page.wait_for_timeout(1400)
   if page.url.split('#')[0]!=url.split('#')[0]:raise ValueError('动态页面跳转待复核')
   return html.fromstring(page.content())
  finally:b.close()
