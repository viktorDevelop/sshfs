from tkinter import *
from tkinter import ttk
import tkinter as tk
import json
import os
import sys
import subprocess
import base64
import hashlib
from cryptography.fernet import Fernet, InvalidToken

# Ключ шифрования паролей (локальное приложение)
_PASS_SECRET = b"sshfs-site-connect-secret-v1"
_fernet = Fernet(base64.urlsafe_b64encode(hashlib.sha256(_PASS_SECRET).digest()))

def encrypt_password(plain):
    return _fernet.encrypt(plain.encode("utf-8")).decode("ascii")

def decrypt_password(stored):
    """Расшифровывает пароль; для старых незашифрованных значений возвращает как есть."""
    if not stored:
        return ""
    try:
        return _fernet.decrypt(stored.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError, TypeError):
        return stored

win = Tk()
win.title("site connect  sshfs")
win.geometry("250x200") 

win.title('создание расшариной папки ssh sf')
win.geometry('800x600+300+100')
win.resizable(True, True)

photo = tk.PhotoImage(file='fun.png')
win.iconphoto(False, photo)

dataServer = []
passwords = {}  # name -> encrypted/plain pass from config
selected_site = None  # (name, user, url, mount, server_path)

with open('sites.json') as f:
    tmp = json.load(f)

for item in tmp:
    dataServer.append((item['name'], item['user'], item['url'], item['mount'], item['server_path']))
    if item.get('pass'):
        passwords[item['name']] = item['pass']

# Создаем фрейм для поиска
search_frame = ttk.Frame(win)
search_frame.pack(fill=X, padx=5, pady=5)

# Поле для ввода поискового запроса
search_label = ttk.Label(search_frame, text="Поиск:")
search_label.pack(side=LEFT)

search_var = StringVar()
search_entry = ttk.Entry(search_frame, textvariable=search_var)
search_entry.pack(side=LEFT, fill=X, expand=True, padx=5)

# Кнопка очистки поиска
clear_btn = ttk.Button(search_frame, text="Очистить")
clear_btn.pack(side=RIGHT)

label = ttk.Label()
label.pack(anchor=N, fill=X)

labelLink = ttk.Label()
labelLink['text'] = '<a href="site.com">test </a>'
labelLink.pack(anchor=N, fill=X)

# определяем столбцы
columns = ("name", "user", "url", "mount", "server_path")

tree = ttk.Treeview(columns=columns, show="headings")
tree.pack(fill=BOTH, expand=1)

# определяем заголовки
tree.heading("name", text="проект")
tree.heading("user", text="пользователь")
tree.heading("url", text="адрес сайта")
tree.heading("mount", text="путь на пк")
tree.heading("server_path", text="путь на сервере")

# Функция для фильтрации данных
def filter_data():
    search_term = search_var.get().lower()
    # Очищаем дерево
    for item in tree.get_children():
        tree.delete(item)
    
    # Добавляем отфильтрованные данные
    for person in dataServer:
        if search_term in person[0].lower():  # Поиск по названию проекта (первый элемент)
            tree.insert("", END, values=person)

# Функция для очистки поиска
def clear_search():
    search_var.set("")
    # Очищаем дерево
    for item in tree.get_children():
        tree.delete(item)
    
    # Добавляем все данные
    for person in dataServer:
        tree.insert("", END, values=person)

# Привязываем события
search_var.trace("w", lambda name, index, mode: filter_data())
clear_btn.config(command=clear_search)

# Изначально заполняем дерево всеми данными
for person in dataServer:
    tree.insert("", END, values=person)

btn = ttk.Button(text="Монтировать")
btn.pack(anchor='sw')

btn_sshConnect = ttk.Button(text="ssh")
btn_sshConnect.pack(anchor='sw')

btn_config = ttk.Button(text="config")
btn_config.pack(anchor='sw')

btn_add = ttk.Button(text="Добавить сайт")
btn_add.pack(anchor='sw')

btn_copy_pass = ttk.Button(text="Скопировать пароль")
btn_copy_pass.pack(anchor='sw')

def refresh_tree():
    for item in tree.get_children():
        tree.delete(item)
    search_term = search_var.get().lower()
    for person in dataServer:
        if not search_term or search_term in person[0].lower():
            tree.insert("", END, values=person)

def add_site_to_config(site):
    with open('sites.json', encoding='utf-8') as f:
        sites = json.load(f)
    sites.append(site)
    with open('sites.json', 'w', encoding='utf-8') as f:
        json.dump(sites, f, ensure_ascii=False, indent=4)

def addSite():
    dialog = Toplevel(win)
    dialog.title("Добавить сайт")
    dialog.geometry("450x320+400+200")
    dialog.transient(win)
    dialog.wait_visibility()
    dialog.grab_set()

    fields = [
        ("name", "проект"),
        ("user", "пользователь"),
        ("url", "адрес сайта"),
        ("mount", "путь на пк"),
        ("server_path", "путь на сервере"),
        ("pass", "пароль (необязательно)"),
    ]
    entries = {}

    defaults = {
        "mount": "/home/kuzmenkov/PhpstormProjects",
    }

    for i, (key, title) in enumerate(fields):
        ttk.Label(dialog, text=title + ":").grid(row=i, column=0, sticky=W, padx=10, pady=5)
        show = "*" if key == "pass" else None
        entry = ttk.Entry(dialog, width=40, show=show)
        entry.grid(row=i, column=1, sticky=EW, padx=10, pady=5)
        if key in defaults:
            entry.insert(0, defaults[key])
        entries[key] = entry

    dialog.columnconfigure(1, weight=1)
    entries["name"].focus()

    error_label = ttk.Label(dialog, foreground="red")
    error_label.grid(row=len(fields), column=0, columnspan=2, pady=5)

    def save():
        required = ("name", "user", "url", "mount", "server_path")
        values = {key: entries[key].get().strip() for key, _ in fields}
        if not all(values[key] for key in required):
            error_label['text'] = "Заполните обязательные поля"
            return
        site = {key: values[key] for key in required}
        plain_pass = values.get("pass", "")
        if plain_pass:
            site["pass"] = encrypt_password(plain_pass)
            passwords[site["name"]] = site["pass"]
        person = (
            site["name"],
            site["user"],
            site["url"],
            site["mount"],
            site["server_path"],
        )
        dataServer.append(person)
        add_site_to_config(site)
        refresh_tree()
        dialog.destroy()

    btn_frame = ttk.Frame(dialog)
    btn_frame.grid(row=len(fields) + 1, column=0, columnspan=2, pady=10)
    ttk.Button(btn_frame, text="Сохранить", command=save).pack(side=LEFT, padx=5)
    ttk.Button(btn_frame, text="Отмена", command=dialog.destroy).pack(side=LEFT, padx=5)

    dialog.bind("<Return>", lambda e: save())
    dialog.bind("<Escape>", lambda e: dialog.destroy())

def copyPassword():
    if not selected_site:
        labelLink['text'] = 'выберите сайт'
        return
    name = selected_site[0]
    stored = passwords.get(name)
    if not stored:
        labelLink['text'] = 'пароль не задан'
        return
    plain = decrypt_password(stored)
    win.clipboard_clear()
    win.clipboard_append(plain)
    labelLink['text'] = f'пароль скопирован: {name}'

def close_app():
    """Закрыть окно и гарантированно завершить процесс."""
    win.quit()
    try:
        win.destroy()
    except tk.TclError:
        pass

def is_sshfs_mounted(path):
    path = os.path.abspath(path)
    try:
        with open('/proc/mounts', encoding='utf-8') as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 3 and parts[1] == path and 'fuse.sshfs' in parts[2]:
                    return True
    except OSError:
        pass
    return False

def unmount_if_needed(path):
    """Снимает старый sshfs-mount, иначе повторный mount даёт Permission denied."""
    if not is_sshfs_mounted(path):
        return
    print('уже примонтировано, размонтирую: ' + path)
    for cmd in (
        ['fusermount3', '-u', path],
        ['fusermount', '-u', path],
        ['umount', path],
    ):
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0 or not is_sshfs_mounted(path):
            print('размонтировано')
            return
    print('не удалось размонтировать: ' + path)

def mounted():
    if not selected_site:
        label['text'] = 'error: выберите сайт'
        return
    name, user, url, mount, server_path = selected_site
    homeDir = mount + '/' + name
    if os.path.isdir(homeDir):
        print("Directory exists " + homeDir)
    else:
        os.makedirs(homeDir)
        print("директория создана")

    remote = user + '@' + url + ':' + server_path
    stored = passwords.get(name)
    plain = decrypt_password(stored) if stored else ''

    unmount_if_needed(homeDir)
    close_app()

    if plain:
        # пароль из конфига — без интерактивного ввода (иначе процесс зависает)
        print('sshfs', remote, homeDir, '(password_stdin)')
        proc = subprocess.run(
            ['sshfs', remote, homeDir, '-o', 'password_stdin'],
            input=plain + '\n',
            text=True,
        )
        sys.exit(proc.returncode)

    comand = 'sshfs ' + remote + ' ' + homeDir
    print(comand)
    os.system(comand)
    sys.exit(0)

def sshConnect():
    if not selected_site:
        label['text'] = 'error: выберите сайт'
        return
    name, user, url, mount, server_path = selected_site
    target = user + '@' + url

    close_app()

    comand = 'ssh ' + target
    print(comand)
    os.system(comand)
    sys.exit(0)

def openConfig():
    os.system('subl sites.json')

btn.config(command=mounted)
btn_sshConnect.config(command=sshConnect)
btn_config.config(command=openConfig)
btn_add.config(command=addSite)
btn_copy_pass.config(command=copyPassword)

def item_selected(event):
    global selected_site
    selection = tree.selection()
    if not selection:
        return
    person = tree.item(selection[0])["values"]
    if not person or len(person) < 5:
        return
    # Treeview отдаёт строки — нормализуем в кортеж
    selected_site = tuple(str(v) for v in person[:5])
    label["text"] = " | ".join(selected_site)

tree.bind("<<TreeviewSelect>>", item_selected)

win.mainloop()
