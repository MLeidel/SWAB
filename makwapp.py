'''
code file: makwapp.py
date: Aug 2026 (ml)
comments:

'''
import os, sys
import subprocess
from ttkbootstrap import *
from ttkbootstrap.constants import *
from tkinter import filedialog
from tkinter import messagebox
# from tkinter import simpledialog
from ttkbootstrap.widgets import ToolTip

class Application(Frame):
    ''' main class docstring '''
    def __init__(self, parent):
        Frame.__init__(self, parent)
        self.pack(fill=BOTH, expand=True, padx=4, pady=4)
        self.create_widgets()

    def create_widgets(self):
        ''' creates GUI for app '''

        lbl = Label(self, text='App Name')
        lbl.grid(row=1, column=1, sticky='E', padx=4, pady=4)

        lbl = Label(self, text='App URL')
        lbl.grid(row=2, column=1, sticky='E', padx=4, pady=4)

        lbl = Label(self, text='App Icon')
        lbl.grid(row=3, column=1, sticky='E', padx=4, pady=4)

        self.cent_name = StringVar()
        # self.cent_name.trace("w", self.eventHandler)
        ent_name = Entry(self, textvariable=self.cent_name, width=40)
        ent_name.grid(row=1, column=2, sticky='W', padx=4, pady=4)

        self.cent_url = StringVar()
        # self.cent_url.trace("w", self.eventHandler)
        ent_url = Entry(self, textvariable=self.cent_url, width=40)
        ent_url.grid(row=2, column=2, sticky='W', padx=4, pady=4)

        self.cent_icon = StringVar()
        # self.cent_icon.trace("w", self.eventHandler)
        ent_icon = Entry(self, textvariable=self.cent_icon, width=40)
        ent_icon.grid(row=3, column=2, sticky='W', padx=4, pady=4)

        btn_icon = Button(self, text='File', command=self.get_icon_file, bootstyle="outline")
        btn_icon.grid(row=3, column=3, sticky='W', padx=4, pady=4)

        bframe = Frame(self)
        bframe.grid(row=4, column=2)

        btn_ok = Button(bframe, text='Ok', command=self.process_launcher, width=10, bootstyle="outline")
        btn_ok.grid(row=1, column=1, sticky='W', padx=4, pady=4)
        ToolTip(btn_ok,
                text="Create Launcher",
                bootstyle=(INVERSE)
        )
        btn_close = Button(bframe, text='Close', command=self.end_program, width=10, bootstyle="outline")
        btn_close.grid(row=1, column=2, sticky='W', padx=4, pady=4)

    def get_icon_file(self):
        ''' retrieve graphic file for app icon to use in launcher '''

    def process_launcher(self):
        ''' create launcher, run launcher to open new webapp '''
        l_name = self.cent_name.get()
        l_exec_dir = l_name.replace(" ", "_")
        l_exec_url = self.cent_url.get()
        l_icon = self.cent_icon.get()
        l_path = appath
        lancher_data = f'''
[Desktop Entry]
Version=1.0
Type=Application
Name={l_name}
Exec=./swab.pyc {l_exec_dir} {l_exec_url}
Icon={l_icon}
Path={l_path}
Terminal=false
'''
        # print(lancher_data)
        # write launcher to .desktop
        desktop_filename = os.path.expanduser(f"~/Desktop/{l_exec_dir}.desktop")
        with open(desktop_filename, "w", encoding="utf-8") as fout:
            fout.write(lancher_data)
        # execute swab.py .............
        subprocess.Popen(["python3", "swab.py", l_exec_dir, l_exec_url])


    def end_program(self):
        ''' exit app '''
        save_location()


    def get_icon_file(self):
        filename = filedialog.askopenfilename(initialdir="/usr/share/icons",
                                                   title="Select File",
                                                   filetypes=(("All files", "*"),
                                                             ("PNG files", "*.png"),
                                                             ("JPG files", "*.jpg")))
        if filename:
            self.cent_icon.set(filename)


# change working directory to path for this file
p = os.path.realpath(__file__)
appath = os.path.dirname(p)
os.chdir(appath)

# THEMES
# 'cosmo', 'flatly', 'litera', 'minty', 'lumen',
# 'sandstone', 'yeti', 'pulse', 'united', 'morph',
# 'journal', 'darkly', 'superhero', 'solar', 'cyborg',
# 'vapor', 'simplex', 'cerculean'
root = Window("Swab - Make Web App Launcher", "solar")

def save_location(e=None):
    ''' executes at WM_DELETE_WINDOW event - see below '''
    with open("winfo", "w") as fout:
        fout.write(root.geometry())
    root.destroy()

if os.path.isfile("winfo"):
    with open("winfo") as f:
        lcoor = f.read()
    root.geometry(lcoor.strip())
else:
    root.geometry("490x185") # WxH+left+top


# root.protocol("WM_DELETE_WINDOW", save_location)  # UNCOMMENT TO SAVE GEOMETRY INFO
# Sizegrip(root).place(rely=1.0, relx=1.0, x=0, y=0, anchor='se')
# root.resizable(0, 0) # no resize & removes maximize button
# root.minsize(w, h)  # width, height
# root.maxsize(w, h)
# root.overrideredirect(True) # removed window decorations
# root.attributes('-type', 'splash')  # don't show in taskbar
# root.iconphoto(False, PhotoImage(file='icon.png'))
root.attributes("-topmost", True)  # Keep on top of other windows

Application(root)

root.mainloop()
