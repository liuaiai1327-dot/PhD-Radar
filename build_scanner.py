"""Create a source-based scanner plus an embedded x64 Windows distribution."""
from pathlib import Path
import hashlib,os,zipfile,sys,subprocess,stat
import httpx
from build_portable import standalone_reader

ROOT=Path(__file__).resolve().parent
WIN=ROOT/'_runtime'
PYTHON='https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip'
SHA='4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3'
FILES='app.py audit.py campus.py coverage_sources.py discovery.py fetchdetails.py leads.py official.py publish.py records.py rendering.py schedules.py sources.py start_scanner.py requirements.txt index.html registry.json public.json Start-Windows.cmd Start-Mac-Linux.command data/institutions.json data/guides.json data/discovered.json'.split()
HELP="""PhD Radar · 本机扫描版

完整解压到可写文件夹。请保留 app 文件夹，里面是运行必需文件。
双击 index.html 可随时查看随包清单。需要自己联网扫描时，请按下方步骤启动。
Windows 10/11 x64：双击 Start-Windows.cmd，内附 Python 运行环境，不用另行安装。
macOS / Linux：需要 Python 3.10+ 和 venv。在解压目录的终端执行 sh Start-Mac-Linux.command，首次启动联网安装依赖。
程序会打开 http://127.0.0.1:8765/ 。如没有自动打开，在同一电脑的浏览器输入此地址。
点击“本机扫描”即可从本机获取公开信息。海外网站、动态页面和访问限制可能影响覆盖范围。
扫描时请保持终端运行。需要定时扫描，可在数据源页面启用。Ctrl+C 退出后不再扫描。
动态网页需本机安装 Edge、Chrome 或 Chromium。请遵守各网站的访问要求，勿绕过访问限制。
个人收藏、分区和申请备注保存在浏览器对应站点下，与直接打开的 HTML 分开。请固定使用同一个浏览器并定期导出。
扫描结果和缓存保存在解压目录 app/data 和 app/cache 中，请勿公开分享个人工作目录。
本工具不代投申请。待核查仅为线索，必须回到学校官网确认资助、申请资格和截止时刻。
"""
def windows():
    WIN.mkdir(exist_ok=True)
    archive=WIN/'runtime.zip'
    if not archive.exists():
        r=httpx.get(PYTHON,timeout=90)
        r.raise_for_status()
        archive.write_bytes(r.content)
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=SHA:raise ValueError('Unexpected CPython runtime')
    lib=WIN/'lib'
    if not (lib/'uvicorn').is_dir():
        subprocess.run([sys.executable,'-m','pip','install','--target',str(lib),'--platform','win_amd64',
            '--python-version','3.12','--implementation','cp','--abi','cp312','--only-binary=:all:',
            '--no-compile','-r',str(ROOT/'requirements.txt'),'colorama'],check=True)
    return archive,lib
def preview():
    notice="""<section id="local-guide" style="margin:16px 0;padding:14px 20px;background:#edf4ff;border:1px solid #cddffd;border-radius:14px;color:#1e4488;font-size:14px;line-height:1.85;overflow-wrap:anywhere">
    <strong>当前为清单版</strong>　可直接浏览和收藏。需要从本机扫描官网，请双击同目录的 <b>Start-Windows.cmd</b>，在自动打开的页面点击「本机扫描」。<br>
    macOS / Linux 请在终端运行 <b>sh Start-Mac-Linux.command</b>。启动后可<a href="http://127.0.0.1:8765/" style="color:#174bc3;text-decoration:underline">进入本机工作台</a>。两个入口的收藏分开保存。</section>"""
    marker='<div id="freshness"'
    result=standalone_reader().replace(marker,notice+marker,1)
    if 'id="local-guide"' not in result or 'id="package-data"' not in result:raise ValueError('Incomplete offline preview')
    return result

LAUNCHER='Start-Mac-Linux.command'
LAUNCHER_MODE=stat.S_IFREG | 0o744

def write_launcher(z):
    # Explicit Unix metadata even on a Windows checkout or a non-executable source.
    path=ROOT/LAUNCHER
    info=zipfile.ZipInfo.from_file(path,LAUNCHER)
    info.create_system=3
    info.external_attr=LAUNCHER_MODE << 16
    z.writestr(info,path.read_bytes().replace(b'\r\n',b'\n'),compress_type=zipfile.ZIP_DEFLATED)

def verify_launcher(archive):
    with zipfile.ZipFile(archive) as z:
        info=z.getinfo(LAUNCHER)
        if info.create_system!=3 or info.external_attr>>16!=LAUNCHER_MODE:
            raise ValueError('Mac launcher must be an executable Unix file (0744)')
        if not z.read(info).startswith(b'#!/bin/sh\n'):
            raise ValueError('Mac launcher needs a valid shell header with LF endings')

def build():
    archive,lib=windows()
    with zipfile.ZipFile(ROOT/'PhD-Radar-Scanner.zip','w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        z.writestr('使用说明.txt','\ufeff'+HELP)
        z.writestr('index.html',preview())
        for name in FILES:
            if name.endswith('.cmd'):z.writestr(name,(ROOT/name).read_text().replace('\n','\r\n'))
            elif name==LAUNCHER:write_launcher(z)
            elif name=='index.html':z.write(ROOT/name,'app/ui.template')
            else:z.write(ROOT/name,'app/'+name)
        for p in sorted((ROOT/'static').rglob('*')):
            if p.is_file() and not p.is_symlink() and 'logos' not in p.parts and p.name not in {'portable.css','portable.js'}:z.write(p,'app/'+p.relative_to(ROOT).as_posix())
        with zipfile.ZipFile(archive) as win:
            for name in win.namelist():
                if name.endswith('._pth'):continue
                z.writestr('app/runtime/'+name,win.read(name))
        z.writestr('app/runtime/python312._pth','python312.zip\n.\nlib\n..\nimport site\n')
        for p in sorted(lib.rglob('*')):
            if p.is_file() and not p.is_symlink() and '__pycache__' not in p.parts and 'bin'!=p.relative_to(lib).parts[0]:
                z.write(p,'app/runtime/lib/'+p.relative_to(lib).as_posix())
    verify_launcher(ROOT/'PhD-Radar-Scanner.zip')

if __name__=='__main__':build()
