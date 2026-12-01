"""Floating transparent animated JARVIS orb for Windows (Tkinter, stdlib only)."""
import math
import queue
import threading
import tkinter as tk
from tkinter import scrolledtext

import jarvis_multi

KEY = "#010203"
W, H = 390, 500

def run():
    runtime = jarvis_multi.create_runtime()
    root = tk.Tk()
    root.title("JARVIS")
    root.geometry(f"{W}x{H}")
    root.resizable(False, False)
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.configure(bg=KEY)
    try:
        root.wm_attributes("-transparentcolor", KEY)
    except tk.TclError:
        try: root.attributes("-alpha", 0.94)
        except tk.TclError: pass

    canvas = tk.Canvas(root, width=W, height=H, bg=KEY, highlightthickness=0, bd=0)
    canvas.pack(fill="both", expand=True)
    events = queue.Queue()
    particles = []
    for i in range(360):
        y = 1 - 2 * (i + .5) / 360
        r = math.sqrt(max(0, 1-y*y))
        a = i * 2.399963229728653
        particles.append((math.cos(a)*r, y, math.sin(a)*r))
    state = {"phase":0.0, "busy":False, "open":False, "drag":(0,0)}

    panel = tk.Frame(root, bg="#08192a", highlightbackground="#28618c", highlightthickness=1)
    log = scrolledtext.ScrolledText(panel, height=7, wrap="word", bg="#071321",
        fg="#d7efff", insertbackground="white", relief="flat", font=("Segoe UI", 9))
    log.pack(fill="both", expand=True, padx=8, pady=(8,5))
    entry = tk.Entry(panel, bg="#102a40", fg="#eaf8ff", insertbackground="white",
        relief="flat", font=("Segoe UI", 10))
    entry.pack(fill="x", padx=8, pady=(0,8), ipady=7)
    entry.insert(0, "Message JARVIS…")

    def toggle(_=None):
        state["open"] = not state["open"]
        if state["open"]:
            panel.place(x=20, y=290, width=W-40, height=190)
            entry.focus_set()
        else:
            panel.place_forget()
            root.focus_set()

    def submit(_=None):
        text = entry.get().strip()
        if not text or text == "Message JARVIS…" or state["busy"]: return
        entry.delete(0, "end")
        log.insert("end", "YOU  > " + text + "\n")
        log.see("end")
        state["busy"] = True
        def work():
            try: answer = runtime.brain.ask(text)
            except Exception as exc: answer = "JARVIS error: " + str(exc)
            events.put(answer)
        threading.Thread(target=work, daemon=True).start()

    entry.bind("<Return>", submit)
    entry.bind("<FocusIn>", lambda e: entry.delete(0,"end") if entry.get()=="Message JARVIS…" else None)

    def drag_start(e):
        state["drag"] = (e.x_root-root.winfo_x(), e.y_root-root.winfo_y())
    def drag_move(e):
        dx,dy=state["drag"]
        root.geometry(f"+{e.x_root-dx}+{e.y_root-dy}")

    canvas.bind("<Button-1>", toggle)
    canvas.bind("<ButtonPress-3>", drag_start)
    canvas.bind("<B3-Motion>", drag_move)
    canvas.bind("<Double-Button-1>", toggle)
    root.bind("<Escape>", lambda e: toggle() if state["open"] else None)
    root.bind("<Control-q>", lambda e: close())

    def close():
        try: runtime.store.close()
        finally: root.destroy()

    def draw():
        canvas.delete("orb")
        phase = state["phase"] + (0.07 if state["busy"] else 0.027)
        state["phase"] = phase
        cx,cy=W/2,145
        r=78*(1+math.sin(phase*1.6)*.035)
        color="#a98cff" if state["busy"] else "#64c8ff"
        for scale,c in ((1.62,"#102a42"),(1.36,"#143c5c"),(1.12,"#1b5279")):
            rr=r*scale
            canvas.create_oval(cx-rr,cy-rr,cx+rr,cy+rr,outline=c,width=2,tags="orb")
        canvas.create_oval(cx-r*.72,cy-r*.72,cx+r*.72,cy+r*.72,
                           fill="#07192a",outline="#347da8",width=1,tags="orb")
        ca,sa=math.cos(phase),math.sin(phase)
        for x,y,z in particles:
            px=(x*ca-z*sa)*r
            depth=x*sa+z*ca
            py=y*r*(1+.025*math.sin(phase*2+x*4))
            c="#28618a" if depth<-.3 else color
            size=1+(depth+1)*.75
            canvas.create_oval(cx+px-size,cy+py-size,cx+px+size,cy+py+size,
                               fill=c,outline="",tags="orb")
        canvas.create_oval(cx-13,cy-13,cx+13,cy+13,fill="#164b70",
                           outline="#b4eaff",width=1,tags="orb")
        canvas.create_text(cx,250,text="J A R V I S",fill="#d2f0ff",
                           font=("Segoe UI",11,"bold"),tags="orb")
        status="PROCESSING" if state["busy"] else "CLICK TO CHAT  ·  RIGHT-DRAG TO MOVE"
        canvas.create_text(cx,270,text=status,fill="#82b4d5",
                           font=("Segoe UI",7),tags="orb")
        root.after(33,draw)

    def pump():
        try:
            while True:
                answer=events.get_nowait()
                state["busy"]=False
                log.insert("end","JARVIS > "+str(answer)+"\n\n")
                log.see("end")
                if not state["open"]: toggle()
        except queue.Empty: pass
        root.after(80,pump)

    draw()
    pump()
    root.mainloop()

if __name__=="__main__":
    run()
