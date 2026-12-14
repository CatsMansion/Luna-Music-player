import age
import os, socket, secrets, threading, subprocess, tempfile, re, webbrowser, shutil, html
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from urllib.parse import urlsplit
base=Path(__file__).resolve().parent
out=base/'Ready'
out.mkdir(exist_ok=True)
key='/'+secrets.token_urlsafe(12)+'/'
def run(*args):
    p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
    if p.returncode: raise ValueError(p.stderr.decode('utf8','replace')[-500:])
    return p.stdout.decode('utf8','replace').strip()
def convert(src,dst,video=False):
    enc=['-map','0:v:0','-c:v','libx264','-pix_fmt','yuv420p','-vf','scale=trunc(iw/2)*2:trunc(ih/2)*2','-preset','veryfast','-movflags','+faststart','-c:a','aac'] if video else ['-vn','-c:a','libmp3lame']
    run('ffmpeg','-v','error','-nostdin','-y','-i',src,'-map','0:a:0',*enc,'-map_metadata','-1','-af','loudnorm=I=-24:TP=-5:LRA=7,afade=t=in:d=1','-ar','44100','-ac','2','-b:a','128k',dst)
def build(files,seconds):
    with tempfile.TemporaryDirectory(dir=base) as d:
        d=Path(d)
        for i,f in enumerate(files): convert(f,d/f'{i}.mp3')
        seq=d/'list.txt'
        seq.write_text(''.join(f'file {i}.mp3\n' for i in range(len(files))))
        run('ffmpeg','-v','error','-nostdin','-f','concat','-safe','1','-i',seq,'-c:a','flac',d/'all.flac')
        run('ffmpeg','-v','error','-nostdin','-stream_loop','-1','-i',d/'all.flac','-t',str(seconds),'-af',f'asetpts=N/SR/TB,afade=t=out:st={seconds-4}:d=4','-b:a','128k',d/'mix.mp3')
        (d/'mix.mp3').replace(out/f'Luna-{seconds//60}min-{secrets.token_hex(2)}.mp3')
def download(url,video):
    u=urlsplit(url)
    if u.scheme!='https' or not any(u.hostname==s or (u.hostname or '').endswith('.'+s) for s in ['youtube.com','youtu.be','bilibili.com','b23.tv','soundcloud.com']): raise ValueError('请输入支持的平台 HTTPS 链接')
    with tempfile.TemporaryDirectory(dir=base) as d:
        fmt='bv*[height<=720]+ba/b[height<=720]' if video else 'ba/b'
        run('yt-dlp','--ignore-config','--no-playlist','--match-filters','!is_live','--max-filesize','600M','-f',fmt,'-o',str(Path(d)/'source.%(ext)s'),'--',url)
        f=next(x for x in Path(d).glob('source.*') if x.suffix not in ['.part','.ytdl'])
        folder=base/'Review'
        folder.mkdir(exist_ok=True)
        dest=folder/(secrets.token_hex(4)+f.suffix)
        f.replace(dest)
        return dest
class Player(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_HEAD(self): self.do_GET()
    def do_GET(self):
        path=self.path.split('?')[0]
        if not path.startswith(key): return self.send_error(404)
        name=path[len(key):]
        if not name:
            body="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>Luna · 月光</title><style>body{background:#101b30;color:#fff5db;font:17px system-ui;margin:9% auto;padding:0 6%;max-width:580px}section{background:#20324c;padding:20px;border-radius:20px;margin:22px 0}audio,video{width:100%;margin:18px 0}a{color:#9ce4cd}p{color:#bfd2ec;line-height:1.7}</style><small>☾　L U N A　 /　家庭播放器</small><h1>今晚听什么？</h1><p>先调低设备音量。出门前请下载到「我的 iPhone」，并用飞行模式试播。</p>"""
            for f in sorted(out.glob('Luna-*'),key=lambda x:x.stat().st_mtime,reverse=True):
                if not re.fullmatch(r'Luna-[\w-]+\.(mp3|mp4)',f.name) or f.is_symlink(): continue
                tag='audio' if f.suffix=='.mp3' else 'video'
                body+=f'<section>{f.stem}<{tag} controls playsinline preload="none" src="{f.name}"></{tag}><a href="{f.name}?save" download>↓ 保存到手机</a></section>'
            if '<section>' not in body: body+='<p>等待电脑生成歌单，完成后刷新此页。</p>'
            body+='<script>document.addEventListener("play",e=>document.querySelectorAll("audio,video").forEach(x=>{if(x!==e.target)x.pause()}),true)</script>'
            b=body.encode()
            self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.end_headers()
            if self.command!='HEAD': self.wfile.write(b)
            return
        f=out/name
        if not re.fullmatch(r'Luna-[\w-]+\.(mp3|mp4)',name) or not f.is_file() or f.is_symlink(): return self.send_error(404)
        n=f.stat().st_size
        a,z=0,n-1
        r=self.headers.get('Range')
        if r:
            m=re.fullmatch(r'bytes=(\d*)-(\d*)',r)
            if not m or not any(m.groups()): return self.send_error(416)
            a=max(0,n-int(m[2])) if not m[1] else int(m[1])
            if m[1] and m[2]: z=min(z,int(m[2]))
            if a>z: return self.send_error(416)
        self.send_response(206 if r else 200)
        if r: self.send_header('Content-Range',f'bytes {a}-{z}/{n}')
        self.send_header('Accept-Ranges','bytes')
        self.send_header('Content-Type','audio/mpeg' if name.endswith('mp3') else 'video/mp4')
        if self.path.endswith('?save'): self.send_header('Content-Disposition','attachment; filename="'+name+'"')
        self.send_header('Content-Length',str(z-a+1)); self.end_headers()
        if self.command=='HEAD': return
        with f.open('rb') as stream:
            stream.seek(a)
            while a<=z:
                chunk=stream.read(min(65536,z-a+1))
                if not chunk: break
                self.wfile.write(chunk); a+=len(chunk)
def main():
    root=tk.Tk(); root.title('Luna | 多语儿歌曲库'); root.geometry('775x620')
    panel=ttk.Frame(root,padding=22); panel.pack(fill='both',expand=True)
    ttk.Label(panel,text='☾   Luna     家庭音乐库',font=('Microsoft YaHei',19)).pack(anchor='w')
    ttk.Label(panel,text='YouTube  ·  B站  ·  SoundCloud     /     仅导入有权保存的内容').pack(anchor='w',pady=8)
    row=ttk.Frame(panel); row.pack(fill='x')
    url=ttk.Entry(row); url.pack(side='left',fill='x',expand=True)
    status=tk.StringVar(value='先试听，确认没有口播、广告或突响。勾选后才能导出。')
    busy=False
    def task(action):
        nonlocal busy
        if busy: return
        busy=True; status.set('正在处理，请稍候…')
        def work():
            try:
                result=action()
                if isinstance(result,Path): root.after(0,add,result)
                msg='已导入，请先试听。' if isinstance(result,Path) else '已生成。手机刷新页面即可播放或下载。'
            except Exception as e: msg='处理失败 '+str(e)
            root.after(0,finish,msg)
        def finish(msg):
            nonlocal busy
            busy=False; status.set(msg)
        threading.Thread(target=work,daemon=True).start()
    approved=tk.BooleanVar(); files=[]
    def add(f):
        files.append(Path(f)); listing.insert('end',age.label(f)+('（旋律版）' if Path(f).stem==age.catalog[2][0] else '')); approved.set(False)
    for title,v in [('提取音频',False),('导入视频',True)]:
        ttk.Button(row,text=title,command=lambda v=v:task(lambda u=url.get():download(u,v))).pack(side='left')
    listing=tk.Listbox(panel,height=7,font=('Segoe UI',11)); listing.pack(fill='x',pady=10)
    review=base/'Review'
    for track in sorted(review.glob('*.mp3')): add(track)
    def retry():
        def fetch():
            errors=[]
            for n,code in enumerate(['PIeuyY_CRMw','S9fOBU1qDG0','YnR1XSuK9RY'],8):
                title=age.catalog[n][0]
                target=review/(title+'.mp3')
                if target.exists(): continue
                try:
                    source=download('https://www.youtube.com/watch?v='+code,False)
                    with tempfile.TemporaryDirectory(dir=base) as d:
                        temp=Path(d)/'audio.mp3'
                        convert(source,temp)
                        temp.replace(target)
                    root.after(0,add,target)
                except Exception: errors.append(title.split(' · ')[0])
            if errors: raise ValueError('未能导入 '+', '.join(errors)+'，请检查网络或平台限制')
            root.after(0,lambda:status.set('儿歌已导入，请先试听。'))
        task(fetch)
    bar=ttk.Frame(panel); bar.pack(fill='x')
    def remove():
        if listing.curselection():
            i=listing.curselection()[0]; files.pop(i); listing.delete(i); approved.set(False)
    def button(parent,label,cmd): ttk.Button(parent,text=label,command=cmd).pack(side='left',padx=2)
    button(bar,'重试韩语/葡语/粤语',retry)
    button(bar,'添加本地文件',lambda:[add(f) for f in filedialog.askopenfilenames()])
    button(bar,'试听选中项',lambda:listing.curselection() and os.startfile(str(files[listing.curselection()[0]])) if listing.curselection() and files[listing.curselection()[0]].suffix.lower() in ['.mp3','.m4a','.mp4','.webm','.wav','.ogg','.opus','.flac','.mkv','.mov','.aac'] else status.set('请选择可试听的媒体文件'))
    button(bar,'移除',remove); button(bar,'打开成品目录',lambda:os.startfile(str(out)))

    ttk.Checkbutton(panel,text='我已检查全部素材，确认可以播放并在家庭网络共享',variable=approved).pack(anchor='w',pady=12)
    line=ttk.Frame(panel); line.pack(fill='x')
    duration=ttk.Combobox(line,values=[15,30,60,120],state='readonly',width=5); duration.current(1); duration.pack(side='left')
    def export(video):
        if not approved.get() or not files: return status.set('请先添加并确认素材。')
        if video:
            if not listing.curselection(): return status.set('请选中一个视频。')
            src=files[listing.curselection()[0]]
            def render():
                with tempfile.TemporaryDirectory(dir=base) as d:
                    f=Path(d)/'video.mp4'; convert(src,f,True); f.replace(out/('Luna-video-'+secrets.token_hex(3)+'.mp4'))
            task(render)
        else:
            batch=files.copy(); sec=int(duration.get())*60
            task(lambda:build(batch,sec))
    button(line,'分钟 · 生成循环音频',lambda:export(False)); button(line,'导出选中视频',lambda:export(True))
    def world():return age.show(root,base,files,listing)
    button(line,'按月龄选歌',world)
    ttk.Label(panel,textvariable=status,wraplength=610,foreground='#295e75').pack(anchor='w',pady=10)
    server=ThreadingHTTPServer(('',0),Player)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    port=server.server_port
    ips=socket.gethostbyname_ex(socket.gethostname())[2]
    link=ttk.Entry(panel)
    link.insert(0,'   '.join(f'http://{ip}:{port}{key}' for ip in ips)); link.pack(fill='x',side='bottom')
    ttk.Button(panel,text='电脑播放   /   同 Wi-Fi 手机用 Safari 打开下方地址',command=lambda:webbrowser.open(f'http://127.0.0.1:{port}{key}')).pack(side='bottom')
    root.mainloop()
if __name__=='__main__': main()
