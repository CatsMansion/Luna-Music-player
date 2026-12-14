import tkinter as tk
from tkinter import ttk
import json, webbrowser
from pathlib import Path

groups=['0–6 月 · 听声音','约 6–12 月 · 等回应','约 1–2 岁 · 做动作','约 2 岁起 · 接唱数数','全部']
online=[
('012','童声反复，跟唱开头，再停一下。'),
('0123','唱到 pío pío 时学小鸡叫，留个空等宝宝回应。'),
('012','轻哼旋律，手掌模仿小鸭游水。'),
('0123','面对宝宝唱第一句，停一下，再重复同一句。'),
('012','放慢唱，用手指慢慢画圈。'),
('123','先玩小鸭消失再回来，大一点再一起倒数。'),
('012','唱到鼻子和脚趾时指一指，观察宝宝反应。'),
('12','伴奏版，家长可以自己加上青蛙叫声。'),
('12','用两只手指扮兔子，跟节奏跳一跳。'),
('123','先做小鸭动作，再试着接唱。'),
('3','一起拍节奏，熟悉后再轮流接数字。')]
local={
'01 Peekaboo Boat':('01','器乐，配合旋律轻轻点头，停下来等宝宝看你。'),
'02 Bubble Parade':('12','器乐，用手指模仿泡泡升起。'),
'03 Little Bear Waves':('01','器乐，跟着慢慢挥手或轻哼。'),
"Dream English - It's a Dog":('012','家长轻声学小狗叫，停一拍等回应。'),
'Dream English - What Can You Do':('23','先示范一个动作，再邀请孩子模仿。'),
'Raffi - Bananaphone':('123','假装接电话，轮流回应。'),
'Caspar Babypants - Stompy the Bear':('23','模仿小熊走路。'),
'The Wiggles - Rock-a-Bye Your Bear':('012','抱着玩具熊轻轻摇。')}
catalog=json.loads(Path(__file__).with_name('world.json').read_text(encoding='utf-8-sig'))
local.update({name:meta for (name,url),meta in zip(catalog,online)})
local['Dream English - Counting Animals']=('123','先模仿动物叫声，以后再跟唱数字。')
local[catalog[2][0]]=('012','旋律版，家长可跟着哼唱，手掌模仿小鸭游水。')
local[catalog[5][0]]=('123','Nancy Stewart 版，先玩小鸭躲猫猫，再一起倒数。')
def label(f):
    tags=local.get(Path(f).stem,('',))[0]
    return ('[小月龄可试] ' if '0' in tags else '[约 6 月起] ' if '1' in tags else '[约 1 岁起] ' if '2' in tags else '[约 2 岁起] ' if '3' in tags else '[未分类] ')+Path(f).name
def show(root,base,files,listing):
    win=tk.Toplevel(root);win.title('Luna  /  按月龄选歌')
    p=ttk.Frame(win,padding=18);p.pack(fill='both',expand=True)
    ttk.Label(p,text='亲子听歌',font=('Microsoft YaHei',17,'bold')).pack(anchor='w')
    ttk.Label(p,text='按互动方式粗分，可跨阶段。外部网页可能有广告，请家长先试听。').pack(anchor='w',pady=8)
    choice=ttk.Combobox(p,values=groups,state='readonly',width=35);choice.current(0);choice.pack(anchor='w')
    box=tk.Listbox(p,width=66,height=13,font=('Microsoft YaHei',11),exportselection=False)
    box.pack(fill='both',expand=True,pady=10)
    note=tk.StringVar();ttk.Label(p,textvariable=note,wraplength=580,foreground='#255970').pack(anchor='w')
    rows=[]
    def info(*_):
        if box.curselection():
            _,tip,url=rows[box.curselection()[0]]
            note.set(tip);action.config(text='打开外部来源页' if url else '在主列表中选中此曲')
    def refresh(*_):
        rows.clear();box.delete(0,'end')
        def put(name,tags,tip,url):
            if choice.current()==4 or str(choice.current()) in tags:
                rows.append((name,tip,url));box.insert('end',('在线　' if url else '本地　')+(str(name) if url else name.name))
        for f in files:put(f,*local.get(f.stem,('','新文件尚未分龄，请先试听。')),None)
        tracks=json.loads((base/'world.json').read_text(encoding='utf-8-sig'))
        for (name,url),(tags,tip) in zip(tracks,online):
            if not any(f.stem==name for f in files):put(name,tags,tip,url)
        box.selection_set(0);info()
    def visit(*_):
        if not box.curselection():return
        name,_,url=rows[box.curselection()[0]]
        if url:webbrowser.open(url)
        else:
            i=files.index(name)
            listing.selection_clear(0,'end');listing.selection_set(i);listing.see(i);win.destroy()
    action=ttk.Button(p,command=visit);action.pack(anchor='w',pady=10)
    ttk.Label(p,text='这里只筛选试听推荐，不改变导出列表。宝宝转头或烦躁时，先暂停。').pack(anchor='w')
    choice.bind('<<ComboboxSelected>>',refresh);box.bind('<<ListboxSelect>>',info);box.bind('<Double-1>',visit)
    refresh();win.transient(root);win.grab_set();return win
