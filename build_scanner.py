"""Create a source-based scanner plus an embedded x64 Windows distribution."""
from pathlib import Path
import hashlib,os,zipfile,sys,subprocess
import httpx

ROOT=Path(__file__).resolve().parent
WIN=ROOT/'_runtime'
PYTHON='https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip'
SHA='4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3'
FILES='app.py audit.py campus.py coverage_sources.py discovery.py fetchdetails.py leads.py official.py publish.py records.py rendering.py schedules.py sources.py start_scanner.py requirements.txt index.html registry.json public.json Start-Windows.cmd Start-Mac-Linux.command data/institutions.json data/guides.json data/discovered.json'.split()
HELP="""PhD Radar · 本机扫描版

完整解压到可写文件夹，不能直接在 ZIP 内启动。请从本项目 GitHub Releases 下载正式文件。
Windows 10/11 x64：双击 Start-Windows.cmd，内附 Python 运行环境，不用另行安装。
macOS / Linux：需要 Python 3.10+ 和 venv。在解压目录的终端执行 sh Start-Mac-Linux.command，首次启动联网安装依赖。
程序会打开 http://127.0.0.1:8765/ 。如没有自动打开，在同一电脑的浏览器输入此地址。
点击“本机扫描”即可从本机获取公开信息。海外网站、动态页面和访问限制可能影响覆盖范围。
扫描时请保持终端运行。需要定时扫描，可在数据源页面启用。Ctrl+C 退出后不再扫描。
动态网页需本机安装 Edge、Chrome 或 Chromium。请遵守各网站的访问要求，勿绕过访问限制。
个人收藏、分区和申请备注保存在浏览器对应站点下，与旧 HTML 版分开。请固定使用同一个浏览器并定期导出。
扫描结果和缓存保存在解压目录 data 和 cache 中，请勿公开分享个人工作目录。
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
def build():
    archive,lib=windows()
    with zipfile.ZipFile(ROOT/'PhD-Radar-Scanner.zip','w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        z.writestr('使用说明.txt','\ufeff'+HELP)
        for name in FILES:
            if name.endswith('.cmd'):z.writestr(name,(ROOT/name).read_text().replace('\n','\r\n'))
            else:z.write(ROOT/name,name)
        for p in sorted((ROOT/'static').rglob('*')):
            if p.is_file() and not p.is_symlink() and 'logos' not in p.parts:z.write(p,p.relative_to(ROOT))
        with zipfile.ZipFile(archive) as win:
            for name in win.namelist():
                if name.endswith('._pth'):continue
                z.writestr('runtime/'+name,win.read(name))
        z.writestr('runtime/python312._pth','python312.zip\n.\nlib\n..\nimport site\n')
        for p in sorted(lib.rglob('*')):
            if p.is_file() and not p.is_symlink() and '__pycache__' not in p.parts and 'bin'!=p.relative_to(lib).parts[0]:
                z.write(p,'runtime/lib/'+p.relative_to(lib).as_posix())
if __name__=='__main__':build()
