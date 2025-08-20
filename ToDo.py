import tkinter as tk
from tkinter import messagebox, ttk, simpledialog
import json
import os
import platform
from dataclasses import dataclass, asdict

# опциональный звук на Windows
if platform.system() == "Windows":
    try:
        import winsound
    except Exception:
        winsound = None
else:
    winsound = None

TASKS_FILE = "tasks.json"


# ---------- Data models ----------
@dataclass
class Settings:
    focus_minutes: int = 25
    short_break_minutes: int = 5
    long_break_minutes: int = 15
    sessions_before_long_break: int = 4
    sound: bool = True
    auto_continue: bool = False
    dark_theme: bool = False


# ---------- Settings dialog ----------
class SettingsDialog(tk.Toplevel):
    def __init__(self, parent, settings: Settings):
        super().__init__(parent)
        self.title("Settings")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        # bind vars
        self.var_focus = tk.IntVar(value=settings.focus_minutes)
        self.var_short = tk.IntVar(value=settings.short_break_minutes)
        self.var_long = tk.IntVar(value=settings.long_break_minutes)
        self.var_ses = tk.IntVar(value=settings.sessions_before_long_break)
        self.var_sound = tk.BooleanVar(value=settings.sound)
        self.var_auto = tk.BooleanVar(value=settings.auto_continue)
        self.var_dark = tk.BooleanVar(value=settings.dark_theme)

        pad = {"padx": 14, "pady": 8}
        frm = ttk.Frame(self)
        frm.grid(row=0, column=0, sticky="nsew")
        self.columnconfigure(0, weight=1)

        title = ttk.Label(frm, text="ToDo + Timer — Settings", style="Title.TLabel")
        title.grid(row=0, column=0, columnspan=4, sticky="w", padx=14, pady=(14, 6))

        sub = ttk.Label(frm, text="Durations (minutes)", style="Subtle.TLabel")
        sub.grid(row=1, column=0, columnspan=4, sticky="w", padx=14)

        ttk.Label(frm, text="Focus").grid(row=2, column=0, sticky="w", **pad)
        self.sp_focus = ttk.Spinbox(frm, from_=1, to=180, textvariable=self.var_focus, width=6, justify="center")
        self.sp_focus.grid(row=2, column=1, sticky="w", **pad)

        ttk.Label(frm, text="Short break").grid(row=2, column=2, sticky="w", **pad)
        self.sp_short = ttk.Spinbox(frm, from_=1, to=60, textvariable=self.var_short, width=6, justify="center")
        self.sp_short.grid(row=2, column=3, sticky="w", **pad)

        ttk.Label(frm, text="Long break").grid(row=3, column=0, sticky="w", **pad)
        self.sp_long = ttk.Spinbox(frm, from_=1, to=120, textvariable=self.var_long, width=6, justify="center")
        self.sp_long.grid(row=3, column=1, sticky="w", **pad)

        ttk.Label(frm, text="Sessions before long break").grid(row=3, column=2, sticky="w", **pad)
        self.sp_ses = ttk.Spinbox(frm, from_=1, to=10, textvariable=self.var_ses, width=6, justify="center")
        self.sp_ses.grid(row=3, column=3, sticky="w", **pad)

        ttk.Separator(frm).grid(row=4, column=0, columnspan=4, sticky="ew", padx=14, pady=(4, 4))

        self.chk_sound = ttk.Checkbutton(frm, text="Play sound on finish", variable=self.var_sound)
        self.chk_sound.grid(row=5, column=0, columnspan=2, sticky="w", padx=14, pady=4)

        self.chk_auto = ttk.Checkbutton(frm, text="Auto-continue to next phase", variable=self.var_auto)
        self.chk_auto.grid(row=6, column=0, columnspan=2, sticky="w", padx=14, pady=4)

        self.chk_dark = ttk.Checkbutton(frm, text="Enable dark theme", variable=self.var_dark, command=self._preview_theme)
        self.chk_dark.grid(row=7, column=0, columnspan=2, sticky="w", padx=14, pady=(4, 12))

        # buttons
        btns = ttk.Frame(frm)
        btns.grid(row=8, column=0, columnspan=4, sticky="e", padx=14, pady=(6, 14))
        ttk.Button(btns, text="Defaults", command=self._defaults).grid(row=0, column=0, padx=6)
        ttk.Button(btns, text="Cancel", command=self._cancel).grid(row=0, column=1, padx=6)
        ttk.Button(btns, text="Save", style="Primary.TButton", command=self._save).grid(row=0, column=2, padx=6)

        self.result = None
        self._apply_dialog_style()
        self._preview_theme()
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self.bind("<Return>", lambda e: self._save())
        self.bind("<Escape>", lambda e: self._cancel())
        self.wait_visibility()
        self.sp_focus.focus_set()

    def _apply_dialog_style(self):
        style = ttk.Style(self)
        style.configure("Title.TLabel", font=("Segoe UI", 12, "bold"))
        style.configure("Subtle.TLabel", foreground="#6b7280")

    def _preview_theme(self):
        dark = self.var_dark.get()
        bg = "#111213" if dark else "#FFFFFF"
        self.configure(bg=bg)

    def _defaults(self):
        self.var_focus.set(25)
        self.var_short.set(5)
        self.var_long.set(15)
        self.var_ses.set(4)
        self.var_sound.set(True)
        self.var_auto.set(False)
        self.var_dark.set(False)
        self._preview_theme()

    def _save(self):
        try:
            f = max(1, int(self.var_focus.get()))
            s = max(1, int(self.var_short.get()))
            l = max(1, int(self.var_long.get()))
            ses = max(1, int(self.var_ses.get()))
        except ValueError:
            messagebox.showerror("Error", "Please enter valid numbers.")
            return
        self.result = Settings(
            focus_minutes=f,
            short_break_minutes=s,
            long_break_minutes=l,
            sessions_before_long_break=ses,
            sound=bool(self.var_sound.get()),
            auto_continue=bool(self.var_auto.get()),
            dark_theme=bool(self.var_dark.get()),
        )
        self.destroy()

    def _cancel(self):
        self.result = None
        self.destroy()


# ---------- Main app ----------
class ToDoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ToDo + Timer App")

        # state
        self.tasks = []
        self.settings = Settings()
        self.timer_running = False
        self.timer_paused = False
        self.in_break = False
        self.in_long_break = False
        self.remaining_seconds = self.settings.focus_minutes * 60
        self.phase_total_seconds = self.remaining_seconds
        self.completed_focus_sessions = 0
        self.current_task_index = None

        self._init_style()
        self.load_data()
        # ВАЖНО: тему применим ПОСЛЕ создания всех виджетов

        # --- MENUBAR ---
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="New task (Ctrl+N)", command=self.add_task)
        file_menu.add_separator()
        file_menu.add_command(label="Settings (Ctrl+,)", command=self.open_settings)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.destroy)
        menubar.add_cascade(label="File", menu=file_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

        # --- LAYOUT ---
        root_frame = ttk.Frame(self.root, padding=12)
        root_frame.pack(fill="both", expand=True)

        header = ttk.Label(root_frame, text="ToDo + Pomodoro", style="Header.TLabel")
        header.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))

        # tasks card
        task_card = ttk.Labelframe(root_frame, text="Tasks", padding=10)
        task_card.grid(row=1, column=0, columnspan=3, sticky="nsew")
        root_frame.columnconfigure(0, weight=1)
        root_frame.columnconfigure(1, weight=1)
        root_frame.columnconfigure(2, weight=1)
        root_frame.rowconfigure(3, weight=1)

        self.task_frame = ttk.Frame(task_card)
        self.task_frame.grid(row=0, column=0, sticky="nsew")
        task_card.columnconfigure(0, weight=1)
        task_card.rowconfigure(0, weight=1)

        self.task_listbox = tk.Listbox(self.task_frame, height=9, activestyle="none", borderwidth=0, highlightthickness=1)
        self.task_listbox.grid(row=0, column=0, sticky="nsew")
        self.task_frame.columnconfigure(0, weight=1)
        self.task_frame.rowconfigure(0, weight=1)

        self.scrollbar = ttk.Scrollbar(self.task_frame, orient="vertical", command=self.task_listbox.yview)
        self.scrollbar.grid(row=0, column=1, sticky="nsw")
        self.task_listbox.config(yscrollcommand=self.scrollbar.set)

        # context menu + dblclick for current task
        self.ctx_menu = tk.Menu(self.root, tearoff=0)
        self.ctx_menu.add_command(label="Edit (F2)", command=self.edit_task)
        self.ctx_menu.add_command(label="Toggle done (Ctrl+D)", command=self.complete_task)
        self.ctx_menu.add_command(label="Delete (Del)", command=self.delete_task)
        self.task_listbox.bind("<Button-3>", self._show_context)               # Windows/Linux
        self.task_listbox.bind("<Button-2>", self._show_context)               # иногда macOS
        self.task_listbox.bind("<Control-Button-1>", self._show_context)       # macOS ctrl+click
        self.task_listbox.bind("<Double-Button-1>", self.set_current_task)

        # task buttons
        tbtns = ttk.Frame(task_card)
        tbtns.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        for i in range(4):
            tbtns.columnconfigure(i, weight=1)
        ttk.Button(tbtns, text="Add", command=self.add_task).grid(row=0, column=0, padx=4)
        ttk.Button(tbtns, text="Edit", command=self.edit_task).grid(row=0, column=1, padx=4)
        ttk.Button(tbtns, text="Toggle done", command=self.complete_task).grid(row=0, column=2, padx=4)
        ttk.Button(tbtns, text="Delete", command=self.delete_task).grid(row=0, column=3, padx=4)

        # current task label
        self.current_task_label = ttk.Label(root_frame, text="Current: —", style="Subtle.TLabel")
        self.current_task_label.grid(row=2, column=0, columnspan=3, sticky="w", pady=(8, 4))

        # timer card
        timer_card = ttk.Labelframe(root_frame, text="Timer", padding=12)
        timer_card.grid(row=3, column=0, columnspan=3, sticky="nsew", pady=(4, 0))
        root_frame.rowconfigure(3, weight=1)

        self.timer_label = ttk.Label(timer_card, text=self._fmt(self.remaining_seconds), style="Timer.TLabel")
        self.timer_label.grid(row=0, column=0, sticky="w")

        self.status_label = ttk.Label(timer_card, text="Focus", style="Subtle.TLabel")
        self.status_label.grid(row=0, column=1, sticky="e")
        timer_card.columnconfigure(0, weight=1)
        timer_card.columnconfigure(1, weight=1)

        self.progress = ttk.Progressbar(timer_card, orient="horizontal", mode="determinate")
        self.progress.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.progress["maximum"] = max(1, self.phase_total_seconds)
        self.progress["value"] = 0

        controls = ttk.Frame(timer_card)
        controls.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        for i in range(4):
            controls.columnconfigure(i, weight=1)

        self.start_pause_button = ttk.Button(controls, text="Start (Space)", style="Primary.TButton", command=self.start_pause_timer)
        self.start_pause_button.grid(row=0, column=0, padx=4)
        ttk.Button(controls, text="Reset (Ctrl+R)", command=self.reset_timer).grid(row=0, column=1, padx=4)
        ttk.Button(controls, text="Skip", command=self.skip_phase).grid(row=0, column=2, padx=4)
        ttk.Button(controls, text="Settings", command=self.open_settings).grid(row=0, column=3, padx=4)

        # hotkeys
        self.root.bind("<Control-n>", lambda e: self.add_task())
        self.root.bind("<Control-N>", lambda e: self.add_task())
        self.root.bind("<F2>", lambda e: self.edit_task())
        self.root.bind("<Delete>", lambda e: self.delete_task())
        self.root.bind("<Control-d>", lambda e: self.complete_task())
        self.root.bind("<space>", lambda e: self.start_pause_timer())
        self.root.bind("<Control-r>", lambda e: self.reset_timer())
        self.root.bind("<Control-=>", lambda e: self.open_settings())
        self.root.bind("<Control-comma>", lambda e: self.open_settings())

        # ТОЛЬКО ТЕПЕРЬ применяем тему и цвета
        self._apply_theme_colors()
        self._apply_listbox_colors()
        self.update_tasks()
        self._apply_mode_labels()
        self._update_current_task_label()

    # ---------- Style/Theming ----------
    def _init_style(self):
        self.style = ttk.Style(self.root)
        try:
            # Всегда clam — предсказуемо красится на Windows
            self.style.theme_use("clam")
        except Exception:
            pass
        # именованные стили
        self.style.configure("Header.TLabel", font=("Segoe UI", 14, "bold"))
        self.style.configure("Timer.TLabel", font=("Segoe UI", 28))
        self.style.configure("Primary.TButton", padding=(10, 6))

    def _apply_theme_colors(self):
        dark = self.settings.dark_theme
        bg = "#0f1115" if dark else "#FFFFFF"
        fg = "#e5e7eb" if dark else "#202124"
        subtle = "#9aa0a6" if dark else "#5f6368"
        card = "#171a20" if dark else "#FFFFFF"
        line = "#2a2f3a" if dark else "#e5e7eb"
        sel = "#2f6fed"

        # окно
        self.root.configure(bg=bg)

        # контейнеры/заголовки
        for sty in ("TFrame", "TLabelframe", "TLabelframe.Label"):
            self.style.configure(sty, background=bg, foreground=subtle)

        self.style.configure("TLabel", background=bg, foreground=fg)
        self.style.configure("Header.TLabel", background=bg, foreground=fg)
        self.style.configure("Subtle.TLabel", background=bg, foreground=subtle)
        self.style.configure("Timer.TLabel", background=bg, foreground=fg)

        # кнопки
        self.style.configure("TButton", background=card, foreground=fg, bordercolor=line, focusthickness=1, focuscolor=line)
        self.style.configure("Primary.TButton", background=sel, foreground="#ffffff", bordercolor=sel)
        self.style.map("TButton",
                       foreground=[("disabled", subtle)],
                       background=[("active", sel if not dark else "#355fff")])

        # прогрессбар
        self.style.configure("TProgressbar", troughcolor=card, background=sel, bordercolor=card, lightcolor=sel, darkcolor=sel)

        # поля ввода/спинбоксы
        self.style.configure("TEntry", fieldbackground=card, foreground=fg, insertcolor=fg, bordercolor=line, lightcolor=line, darkcolor=line)
        self.style.configure("TSpinbox", fieldbackground=card, foreground=fg, arrowsize=14, bordercolor=line, lightcolor=line, darkcolor=line)

        # рамки
        self.style.configure("TLabelframe", bordercolor=line)

        # ВАЖНО: НЕ вызываем тут _apply_listbox_colors() — он зовётся после создания виджетов в __init__

    def _apply_listbox_colors(self):
        dark = self.settings.dark_theme
        fg = "#e5e7eb" if dark else "#202124"
        subtle = "#9aa0a6" if dark else "#5f6368"
        card = "#171a20" if dark else "#FFFFFF"
        sel = "#2f6fed" if dark else "#cde1ff"
        self.task_listbox.configure(bg=card, fg=fg, highlightbackground=subtle, selectbackground=sel, selectforeground=fg)

    # ---------- Tasks ----------
    def add_task(self):
        text = simpledialog.askstring("New task", "Enter task:")
        if text:
            self.tasks.append({"text": text.strip(), "done": False})
            self.update_tasks()
            self.save_data()

    def edit_task(self):
        idx = self._selected_index()
        if idx is None:
            return
        curr = self.tasks[idx]["text"]
        new_text = simpledialog.askstring("Edit task", "Update task:", initialvalue=curr)
        if new_text is not None and new_text.strip():
            self.tasks[idx]["text"] = new_text.strip()
            self.update_tasks()
            self.save_data()
            self._update_current_task_label()

    def delete_task(self):
        idx = self._selected_index()
        if idx is None:
            return
        if messagebox.askyesno("Delete task", "Delete selected task?"):
            del self.tasks[idx]
            if self.current_task_index == idx:
                self.current_task_index = None
            self.update_tasks()
            self.save_data()
            self._update_current_task_label()

    def complete_task(self):
        idx = self._selected_index()
        if idx is None:
            return
        self.tasks[idx]["done"] = not self.tasks[idx]["done"]
        self.update_tasks()
        self.save_data()

    def set_current_task(self, event=None):
        idx = self._selected_index(mouse_event=event)
        if idx is None:
            return
        self.current_task_index = idx
        self._update_current_task_label()
        self.save_data()

    def _update_current_task_label(self):
        if self.current_task_index is not None and 0 <= self.current_task_index < len(self.tasks):
            text = self.tasks[self.current_task_index]["text"]
            self.current_task_label.configure(text=f"Current: {text}")
        else:
            self.current_task_label.configure(text="Current: —")

    def _selected_index(self, mouse_event=None):
        try:
            if mouse_event is not None:
                idx = self.task_listbox.nearest(mouse_event.y)
                self.task_listbox.selection_clear(0, tk.END)
                self.task_listbox.selection_set(idx)
                return idx
            return self.task_listbox.curselection()[0]
        except IndexError:
            messagebox.showwarning("No selection", "Select a task first.")
            return None

    def update_tasks(self):
        self.task_listbox.delete(0, tk.END)
        for task in self.tasks:
            display_text = f"✓ {task['text']}" if task["done"] else task["text"]
            self.task_listbox.insert(tk.END, display_text)

    # ---------- Persistence ----------
    def save_data(self):
        data = {
            "tasks": self.tasks,
            "settings": asdict(self.settings),
            "state": {
                "in_break": self.in_break,
                "in_long_break": self.in_long_break,
                "completed_focus_sessions": self.completed_focus_sessions,
                "current_task_index": self.current_task_index,
            },
        }
        with open(TASKS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load_data(self):
        if os.path.exists(TASKS_FILE):
            try:
                with open(TASKS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                # поддержка старого формата: просто список строк
                if isinstance(data, list):
                    self.tasks = [{"text": t, "done": False} for t in data]
                else:
                    self.tasks = data.get("tasks", [])
                    s = data.get("settings", {})
                    self.settings = Settings(**{**asdict(Settings()), **s})
                    st = data.get("state", {})
                    self.in_break = st.get("in_break", False)
                    self.in_long_break = st.get("in_long_break", False)
                    self.completed_focus_sessions = st.get("completed_focus_sessions", 0)
                    self.current_task_index = st.get("current_task_index", None)
            except Exception:
                self.tasks = []
                self.settings = Settings()

    # ---------- Timer ----------
    def start_pause_timer(self):
        if not self.timer_running:
            if self.in_break:
                duration = (self.settings.long_break_minutes if self.in_long_break
                            else self.settings.short_break_minutes) * 60
            else:
                duration = self.settings.focus_minutes * 60

            if self.remaining_seconds <= 0 or self.remaining_seconds > duration:
                self.remaining_seconds = duration

            self.phase_total_seconds = duration
            self.progress["maximum"] = max(1, self.phase_total_seconds)
            self.progress["value"] = self.phase_total_seconds - self.remaining_seconds

            self.timer_running = True
            self.timer_paused = False
            self.start_pause_button.config(text="Pause (Space)")
            self._tick()
        else:
            self.timer_paused = not self.timer_paused
            self.start_pause_button.config(text="Resume (Space)" if self.timer_paused else "Pause (Space)")

    def reset_timer(self):
        self.timer_running = False
        self.timer_paused = False
        self.in_break = False
        self.in_long_break = False
        self.remaining_seconds = self.settings.focus_minutes * 60
        self.phase_total_seconds = self.remaining_seconds
        self.timer_label.config(text=self._fmt(self.remaining_seconds))
        self.progress["maximum"] = max(1, self.phase_total_seconds)
        self.progress["value"] = 0
        self.start_pause_button.config(text="Start (Space)")
        self._apply_mode_labels()
        self.save_data()

    def skip_phase(self):
        self.remaining_seconds = 0
        self.timer_paused = False
        self._on_timer_finished()

    def _tick(self):
        if not self.timer_running:
            return
        if not self.timer_paused:
            self.remaining_seconds -= 1
            if self.remaining_seconds < 0:
                self.remaining_seconds = 0
            self.timer_label.config(text=self._fmt(self.remaining_seconds))
            self.progress["value"] = self.phase_total_seconds - self.remaining_seconds

        if self.remaining_seconds <= 0 and not self.timer_paused:
            self._on_timer_finished()
            return

        self.root.after(1000, self._tick)

    def _on_timer_finished(self):
        self._notify()

        if not self.in_break:
            self.completed_focus_sessions += 1
            if self.completed_focus_sessions % self.settings.sessions_before_long_break == 0:
                self.in_long_break = True
            self.in_break = True
            duration = (self.settings.long_break_minutes if self.in_long_break
                        else self.settings.short_break_minutes) * 60
            self.status_label.config(text="Break" + (" (long)" if self.in_long_break else ""))
        else:
            self.in_break = False
            self.in_long_break = False
            self.status_label.config(text="Focus")
            duration = self.settings.focus_minutes * 60

        self.remaining_seconds = duration
        self.phase_total_seconds = duration
        self.timer_label.config(text=self._fmt(self.remaining_seconds))
        self.progress["maximum"] = max(1, self.phase_total_seconds)
        self.progress["value"] = 0

        if self.settings.auto_continue:
            self.timer_running = True
            self.timer_paused = False
            self.start_pause_button.config(text="Pause (Space)")
            self._apply_mode_labels()
            self.save_data()
            self._tick()
        else:
            self.timer_running = False
            self.timer_paused = False
            self.start_pause_button.config(text="Start (Space)")
            self._apply_mode_labels()
            self.save_data()

    def _notify(self):
        if self.settings.sound:
            if platform.system() == "Windows" and winsound:
                try:
                    winsound.Beep(1000, 180); winsound.Beep(1400, 180)
                except Exception:
                    self.root.bell()
            else:
                self.root.bell()
        if not self.settings.auto_continue:
            phase = "Break" if not self.in_break else "Focus"
            tip = "Time for a break!" if phase == "Break" else "Back to work!"
            messagebox.showinfo("Timer finished", tip)

    # ---------- Settings ----------
    def open_settings(self, *_):
        dlg = SettingsDialog(self.root, self.settings)
        self.root.wait_window(dlg)
        if dlg.result is None:
            return
        self.settings = dlg.result

        # пересчитать текущую фазу
        if self.in_break:
            self.remaining_seconds = (self.settings.long_break_minutes if self.in_long_break
                                      else self.settings.short_break_minutes) * 60
            self.status_label.config(text="Break" + (" (long)" if self.in_long_break else ""))
        else:
            self.remaining_seconds = self.settings.focus_minutes * 60
            self.status_label.config(text="Focus")
        self.phase_total_seconds = self.remaining_seconds
        self.timer_label.config(text=self._fmt(self.remaining_seconds))
        self.progress["maximum"] = max(1, self.phase_total_seconds)
        self.progress["value"] = 0

        self._apply_theme_colors()
        self._apply_listbox_colors()
        self.save_data()

    # ---------- Misc ----------
    def show_about(self):
        messagebox.showinfo(
            "About",
            "ToDo + Timer App\nPomodoro-style focus with tasks.\nHotkeys: Ctrl+N, F2, Del, Ctrl+D, Space, Ctrl+R, Ctrl+,"
        )

    def _apply_mode_labels(self):
        if self.in_break:
            self.status_label.config(text="Break" + (" (long)" if self.in_long_break else ""))
        else:
            self.status_label.config(text="Focus")

    @staticmethod
    def _fmt(secs: int) -> str:
        m, s = divmod(max(0, int(secs)), 60)
        return f"{m:02d}:{s:02d}"

    # ---------- Context menu handler ----------
    def _show_context(self, event):
        """Right-click context menu for the tasks list."""
        try:
            idx = self.task_listbox.nearest(event.y)
            self.task_listbox.selection_clear(0, tk.END)
            self.task_listbox.selection_set(idx)
            self.ctx_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.ctx_menu.grab_release()


# ---------- Run ----------
if __name__ == "__main__":
    root = tk.Tk()
    # шрифт с пробелом — экранируем
    try:
        root.option_add("*Font", "{Segoe UI} 10")
    except Exception:
        pass
    app = ToDoApp(root)
    root.mainloop()
