import io
from pathlib import Path
from contextlib import redirect_stdout
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkinter.scrolledtext import ScrolledText

from logger import AuditLogger
from access_control import AccessControl
from session_manager import SessionManager
from memory_manager import SessionMemoryManager
from disk_scheduler import DiskQueueScheduler
from storage_manager import LinkedStorageManager


BASE_DIR = Path(__file__).resolve().parent


class PillButton(tk.Canvas):
    """
    Rounded pill-style button.
    This gives a different UI identity from the previous sidebar version.
    """

    def __init__(
        self,
        parent,
        text,
        command,
        bg="#0f766e",
        hover="#115e59",
        fg="white",
        width=145,
        height=38,
        radius=18,
        font=("Segoe UI", 10, "bold"),
    ):
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=parent.cget("bg"),
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.text = text
        self.command = command
        self.normal = bg
        self.hover = hover
        self.fg = fg
        self.width_value = width
        self.height_value = height
        self.radius = radius
        self.font = font

        self.draw(self.normal)

        self.bind("<Button-1>", lambda event: self.command())
        self.bind("<Enter>", lambda event: self.draw(self.hover))
        self.bind("<Leave>", lambda event: self.draw(self.normal))

    def rounded_rect(self, x1, y1, x2, y2, radius, **kwargs):
        points = [
            x1 + radius, y1,
            x2 - radius, y1,
            x2, y1,
            x2, y1 + radius,
            x2, y2 - radius,
            x2, y2,
            x2 - radius, y2,
            x1 + radius, y2,
            x1, y2,
            x1, y2 - radius,
            x1, y1 + radius,
            x1, y1,
        ]
        return self.create_polygon(points, smooth=True, **kwargs)

    def draw(self, color):
        self.delete("all")
        self.rounded_rect(
            2,
            2,
            self.width_value - 2,
            self.height_value - 2,
            self.radius,
            fill=color,
            outline=color,
        )
        self.create_text(
            self.width_value / 2,
            self.height_value / 2,
            text=self.text,
            fill=self.fg,
            font=self.font,
        )


class ScrollPage(tk.Frame):
    """
    Scrollable page wrapper.
    Every page remains usable on small screen sizes.
    """

    def __init__(self, parent, bg="#f8fafc"):
        super().__init__(parent, bg=bg)

        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)

        self.window_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.grid(row=0, column=1, sticky="ns")

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.inner.bind("<Configure>", self.update_scroll)
        self.canvas.bind("<Configure>", self.resize_width)

    def update_scroll(self, event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def resize_width(self, event):
        self.canvas.itemconfigure(self.window_id, width=event.width)


class ConsolePopup:
    """
    Separate output console.
    Styled differently from previous terminal: light header + dark output body.
    """

    def __init__(self, parent, colors):
        self.parent = parent
        self.colors = colors

        self.window = tk.Toplevel(parent)
        self.window.title("Simulation Output Console")
        self.window.geometry("940x540")
        self.window.minsize(700, 380)
        self.window.configure(bg="#f8fafc")
        self.window.withdraw()

        self.window.grid_rowconfigure(1, weight=1)
        self.window.grid_columnconfigure(0, weight=1)

        header = tk.Frame(self.window, bg="#ecfeff")
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        tk.Label(
            header,
            text="Simulation Output Console",
            bg="#ecfeff",
            fg="#134e4a",
            font=("Segoe UI", 15, "bold"),
        ).grid(row=0, column=0, sticky="w", padx=14, pady=12)

        actions = tk.Frame(header, bg="#ecfeff")
        actions.grid(row=0, column=1, sticky="e", padx=10)

        self.small_button(actions, "Clear", self.clear, "#475569", "#334155").grid(row=0, column=0, padx=4)
        self.small_button(actions, "Copy", self.copy, "#2563eb", "#1d4ed8").grid(row=0, column=1, padx=4)
        self.small_button(actions, "Save", self.save, "#0f766e", "#115e59").grid(row=0, column=2, padx=4)
        self.small_button(actions, "Hide", self.hide, "#dc2626", "#b91c1c").grid(row=0, column=3, padx=4)

        self.output = ScrolledText(
            self.window,
            bg="#0f172a",
            fg="#ccfbf1",
            insertbackground="white",
            relief="flat",
            font=("Consolas", 10),
            padx=14,
            pady=14,
        )
        self.output.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))

        self.window.protocol("WM_DELETE_WINDOW", self.hide)

    def small_button(self, parent, text, command, bg, hover):
        return PillButton(
            parent,
            text=text,
            command=command,
            bg=bg,
            hover=hover,
            width=82,
            height=32,
            radius=15,
            font=("Segoe UI", 9, "bold"),
        )

    def show(self):
        self.window.deiconify()
        self.window.lift()
        self.window.focus_force()

    def hide(self):
        self.window.withdraw()

    def write(self, text):
        self.show()
        self.output.insert("end", text + "\n")
        self.output.see("end")

    def clear(self):
        self.output.delete("1.0", "end")

    def copy(self):
        content = self.output.get("1.0", "end").strip()

        if not content:
            messagebox.showinfo("Copy Output", "Console is empty.")
            return

        self.parent.clipboard_clear()
        self.parent.clipboard_append(content)
        messagebox.showinfo("Copy Output", "Console output copied.")

    def save(self):
        content = self.output.get("1.0", "end").strip()

        if not content:
            messagebox.showinfo("Save Output", "Console is empty.")
            return

        path = filedialog.asksaveasfilename(
            title="Save Console Output",
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")]
        )

        if not path:
            return

        Path(path).write_text(content, encoding="utf-8")
        messagebox.showinfo("Save Output", f"Output saved:\n{path}")


class SessionBasedDigitalLabGUI:
    """
    Completely different UI theme for friend version.

    Design identity:
    - No sidebar
    - Top navigation bar
    - Light dashboard
    - Teal / indigo professional theme
    - Session-first workflow
    - Responsive 2-column to 1-column cards
    """

    COLORS = {
        "bg": "#f8fafc",
        "top": "#ffffff",
        "hero": "#0f766e",
        "hero_dark": "#134e4a",
        "card": "#ffffff",
        "line": "#dbeafe",
        "text": "#0f172a",
        "muted": "#64748b",
        "primary": "#0f766e",
        "primary_hover": "#115e59",
        "indigo": "#4f46e5",
        "indigo_hover": "#4338ca",
        "success": "#16a34a",
        "success_hover": "#15803d",
        "danger": "#dc2626",
        "danger_hover": "#b91c1c",
        "slate": "#475569",
        "slate_hover": "#334155",
        "input": "#f8fafc",
    }

    PAGE_SUBTITLES = {
        "Overview": "Session-based Digital Lab OS Simulator",
        "Session Lab": "Start an application session and simulate resource usage",
        "Memory Lab": "FIFO and Optimal page replacement",
        "Storage Lab": "Hierarchical file system with linked allocation",
        "Disk Lab": "SCAN, C-SCAN, and FCFS disk scheduling",
        "Security": "Admin, Student, Guest permission policy",
        "Audit Logs": "View audit and module logs",
    }

    def __init__(self, root):
        self.root = root
        self.root.title("Digital Lab OS Simulator - Session Based UI")
        self.root.geometry("1300x800")
        self.root.minsize(900, 620)
        self.root.configure(bg=self.COLORS["bg"])

        self.logger = AuditLogger(log_dir=BASE_DIR / "logs")
        self.access = AccessControl(self.logger)
        self.sessions = SessionManager(self.logger)
        self.memory = SessionMemoryManager(self.logger, simulation_frames=5)
        self.disk = DiskQueueScheduler(self.logger, disk_size=200)
        self.storage = LinkedStorageManager(self.logger, self.access, total_blocks=120)

        self.current_user = tk.StringVar(value="student1")
        self.current_role = tk.StringVar(value="student")

        self.pages = {}
        self.nav_buttons = {}
        self.layout_refs = {}
        self.active_page = "Overview"
        self.compact_nav = False
        self.single_column = False

        self.console = ConsolePopup(root, self.COLORS)

        self.setup_style()
        self.build_shell()

        self.root.bind("<Configure>", self.on_resize)

        self.show_page("Overview")
        self.refresh_status()

        self.logger.audit("Session-based UI started")
        self.write("Session-based Digital Lab OS Simulator loaded.")
        self.write("This version uses a completely different UI: top navigation + command-center dashboard.")

    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Clean.TCombobox",
            fieldbackground=self.COLORS["input"],
            background=self.COLORS["input"],
            foreground=self.COLORS["text"],
            padding=4,
        )

        style.configure("Treeview", rowheight=30, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

    def build_shell(self):
        self.root.grid_rowconfigure(2, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        self.build_header()
        self.build_navbar()
        self.build_content()
        self.build_console_bar()

    def build_header(self):
        header = tk.Frame(self.root, bg=self.COLORS["top"])
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        title_box = tk.Frame(header, bg=self.COLORS["top"])
        title_box.grid(row=0, column=0, sticky="w", padx=22, pady=16)

        tk.Label(
            title_box,
            text="Digital Lab Operating System Simulator",
            bg=self.COLORS["top"],
            fg=self.COLORS["text"],
            font=("Segoe UI", 22, "bold"),
        ).pack(anchor="w")

        self.subtitle_label = tk.Label(
            title_box,
            text=self.PAGE_SUBTITLES["Overview"],
            bg=self.COLORS["top"],
            fg=self.COLORS["muted"],
            font=("Segoe UI", 10),
        )
        self.subtitle_label.pack(anchor="w", pady=(2, 0))

        login = self.card(header)
        login.grid(row=0, column=1, sticky="e", padx=22, pady=12)

        tk.Label(
            login,
            text="User",
            bg=self.COLORS["card"],
            fg=self.COLORS["muted"],
            font=("Segoe UI", 9, "bold"),
        ).grid(row=0, column=0, sticky="w", padx=8, pady=(6, 0))

        self.username_entry = self.entry(login, 1, 0, "student1", width=14)

        tk.Label(
            login,
            text="Role",
            bg=self.COLORS["card"],
            fg=self.COLORS["muted"],
            font=("Segoe UI", 9, "bold"),
        ).grid(row=0, column=1, sticky="w", padx=8, pady=(6, 0))

        self.role_combo = ttk.Combobox(
            login,
            values=["admin", "student", "guest"],
            state="readonly",
            width=12,
            style="Clean.TCombobox",
        )
        self.role_combo.set("student")
        self.role_combo.grid(row=1, column=1, sticky="ew", padx=8, pady=(2, 8), ipady=4)

        self.button(login, "Switch", self.login, "primary", width=96).grid(
            row=1, column=2, padx=8, pady=(2, 8)
        )

    def build_navbar(self):
        self.navbar = tk.Frame(self.root, bg="#ecfeff")
        self.navbar.grid(row=1, column=0, sticky="ew")
        self.navbar.grid_columnconfigure(0, weight=1)

        self.nav_inner = tk.Frame(self.navbar, bg="#ecfeff")
        self.nav_inner.grid(row=0, column=0, sticky="w", padx=18, pady=10)

        items = [
            ("Overview", "OV"),
            ("Session Lab", "SE"),
            ("Memory Lab", "ME"),
            ("Storage Lab", "ST"),
            ("Disk Lab", "DI"),
            ("Security", "AC"),
            ("Audit Logs", "LG"),
        ]

        for index, (name, short) in enumerate(items):
            btn = PillButton(
                self.nav_inner,
                text=name,
                command=lambda page=name: self.show_page(page),
                bg="#ccfbf1",
                hover="#99f6e4",
                fg="#134e4a",
                width=132,
                height=36,
                radius=17,
                font=("Segoe UI", 9, "bold"),
            )
            btn.grid(row=0, column=index, padx=4, pady=2)

            self.nav_buttons[name] = {
                "button": btn,
                "full": name,
                "short": short,
            }

    def build_content(self):
        self.content = tk.Frame(self.root, bg=self.COLORS["bg"])
        self.content.grid(row=2, column=0, sticky="nsew", padx=20, pady=12)
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        self.create_overview()
        self.create_session_lab()
        self.create_memory_lab()
        self.create_storage_lab()
        self.create_disk_lab()
        self.create_security()
        self.create_logs()

    def build_console_bar(self):
        bar = tk.Frame(self.root, bg=self.COLORS["top"])
        bar.grid(row=3, column=0, sticky="ew")
        bar.grid_columnconfigure(0, weight=1)

        self.status_label = tk.Label(
            bar,
            text="Ready",
            bg=self.COLORS["top"],
            fg=self.COLORS["muted"],
            font=("Segoe UI", 10),
        )
        self.status_label.grid(row=0, column=0, sticky="w", padx=22, pady=10)

        actions = tk.Frame(bar, bg=self.COLORS["top"])
        actions.grid(row=0, column=1, sticky="e", padx=22, pady=8)

        self.button(actions, "Open Console", self.console.show, "primary", width=132).grid(row=0, column=0, padx=4)
        self.button(actions, "Clear", self.console.clear, "slate", width=82).grid(row=0, column=1, padx=4)
        self.button(actions, "Save", self.console.save, "success", width=82).grid(row=0, column=2, padx=4)

    def page(self, name):
        wrapper = ScrollPage(self.content, bg=self.COLORS["bg"])
        wrapper.grid(row=0, column=0, sticky="nsew")
        wrapper.inner.grid_columnconfigure(0, weight=1)
        wrapper.inner.grid_columnconfigure(1, weight=1)
        self.pages[name] = wrapper
        return wrapper.inner

    def card(self, parent, title=""):
        return tk.LabelFrame(
            parent,
            text=f"  {title}  " if title else "",
            bg=self.COLORS["card"],
            fg=self.COLORS["text"],
            font=("Segoe UI", 11, "bold"),
            padx=10,
            pady=10,
            bd=1,
            relief="solid",
            labelanchor="nw",
        )

    def button(self, parent, text, command, variant="primary", width=140):
        variants = {
            "primary": (self.COLORS["primary"], self.COLORS["primary_hover"]),
            "indigo": (self.COLORS["indigo"], self.COLORS["indigo_hover"]),
            "success": (self.COLORS["success"], self.COLORS["success_hover"]),
            "danger": (self.COLORS["danger"], self.COLORS["danger_hover"]),
            "slate": (self.COLORS["slate"], self.COLORS["slate_hover"]),
        }

        bg, hover = variants.get(variant, variants["primary"])

        return PillButton(
            parent,
            text=text,
            command=command,
            bg=bg,
            hover=hover,
            width=width,
            height=38,
            radius=18,
        )

    def label(self, parent, text, row, column, sticky="w"):
        tk.Label(
            parent,
            text=text,
            bg=self.COLORS["card"],
            fg=self.COLORS["muted"],
            font=("Segoe UI", 9, "bold"),
        ).grid(row=row, column=column, sticky=sticky, padx=6, pady=(8, 2))

    def entry(self, parent, row, column, default="", width=30):
        widget = tk.Entry(
            parent,
            width=width,
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            relief="flat",
            font=("Segoe UI", 10),
        )
        widget.insert(0, default)
        widget.grid(row=row, column=column, sticky="ew", padx=6, pady=(2, 8), ipady=7)
        return widget

    def create_overview(self):
        page = self.page("Overview")

        hero = tk.Frame(page, bg=self.COLORS["hero"])
        hero.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        hero.grid_columnconfigure(0, weight=1)

        tk.Label(
            hero,
            text="Session-Based Resource Management Simulation",
            bg=self.COLORS["hero"],
            fg="white",
            font=("Segoe UI", 20, "bold"),
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(18, 4))

        tk.Label(
            hero,
            text="A different implementation of the Digital Lab OS Simulator using sessions, applications, linked allocation, FIFO/Optimal, and SCAN/C-SCAN.",
            bg=self.COLORS["hero"],
            fg="#ccfbf1",
            font=("Segoe UI", 10),
            wraplength=850,
            justify="left",
        ).grid(row=1, column=0, sticky="w", padx=18, pady=(0, 18))

        stats = tk.Frame(page, bg=self.COLORS["bg"])
        stats.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        for index in range(4):
            stats.grid_columnconfigure(index, weight=1)

        self.stat_labels = {}

        data = [
            ("Current Role", "STUDENT", self.COLORS["primary"]),
            ("Page Faults", "0", self.COLORS["danger"]),
            ("Memory Usage", "0%", self.COLORS["indigo"]),
            ("Storage Usage", "0%", self.COLORS["success"]),
        ]

        for index, (title, value, color) in enumerate(data):
            box = self.card(stats)
            box.grid(row=0, column=index, sticky="ew", padx=(0 if index == 0 else 8, 0))

            tk.Label(
                box,
                text=title,
                bg=self.COLORS["card"],
                fg=self.COLORS["muted"],
                font=("Segoe UI", 9, "bold"),
            ).grid(row=0, column=0, sticky="w", padx=8)

            value_label = tk.Label(
                box,
                text=value,
                bg=self.COLORS["card"],
                fg=color,
                font=("Segoe UI", 18, "bold"),
            )
            value_label.grid(row=1, column=0, sticky="w", padx=8)
            self.stat_labels[title] = value_label

        concept = self.card(page, "Variant Design")
        demo = self.card(page, "Friend Demo Flow")
        self.layout_refs["Overview"] = (concept, demo)

        tk.Label(
            concept,
            text=(
                "This project still follows the professor's Digital Lab OS Simulator requirement.\n\n"
                "However, this variant is session-based:\n"
                "• User starts a lab session\n"
                "• Application generates page references and disk queue\n"
                "• Memory manager applies FIFO or Optimal\n"
                "• Storage uses linked allocation\n"
                "• Disk scheduler applies SCAN/C-SCAN\n"
                "• Access control logs unauthorized attempts"
            ),
            bg=self.COLORS["card"],
            fg=self.COLORS["text"],
            justify="left",
            wraplength=560,
            font=("Segoe UI", 10),
        ).grid(row=0, column=0, sticky="w", padx=8, pady=8)

        tk.Label(
            demo,
            text=(
                "1. Login as student1 / student\n"
                "2. Go to Session Lab and start Compiler session\n"
                "3. Show FIFO memory result\n"
                "4. Show SCAN disk result\n"
                "5. Create /lab and /lab/session_notes.txt\n"
                "6. Make the file private\n"
                "7. Switch to guest\n"
                "8. Try to read/delete private file\n"
                "9. Open Security Log"
            ),
            bg=self.COLORS["card"],
            fg=self.COLORS["text"],
            justify="left",
            wraplength=560,
            font=("Segoe UI", 10),
        ).grid(row=0, column=0, sticky="w", padx=8, pady=8)

    def create_session_lab(self):
        page = self.page("Session Lab")

        form = self.card(page, "Start Lab Session")
        explanation = self.card(page, "Session Workflow")
        self.layout_refs["Session Lab"] = (form, explanation)

        form.grid_columnconfigure(1, weight=1)

        self.label(form, "Application", 0, 0)
        self.application_combo = ttk.Combobox(
            form,
            values=self.sessions.list_applications(),
            state="readonly",
            style="Clean.TCombobox",
        )
        self.application_combo.set("Compiler")
        self.application_combo.grid(row=0, column=1, sticky="ew", padx=6, pady=(2, 8), ipady=4)

        self.label(form, "Memory Algorithm", 1, 0)
        self.session_memory_combo = ttk.Combobox(
            form,
            values=["FIFO", "OPTIMAL"],
            state="readonly",
            style="Clean.TCombobox",
        )
        self.session_memory_combo.set("FIFO")
        self.session_memory_combo.grid(row=1, column=1, sticky="ew", padx=6, pady=(2, 8), ipady=4)

        self.label(form, "Disk Algorithm", 2, 0)
        self.session_disk_combo = ttk.Combobox(
            form,
            values=["SCAN", "C-SCAN", "FCFS"],
            state="readonly",
            style="Clean.TCombobox",
        )
        self.session_disk_combo.set("SCAN")
        self.session_disk_combo.grid(row=2, column=1, sticky="ew", padx=6, pady=(2, 8), ipady=4)

        self.button(form, "Run Full Session", self.start_session, "indigo", width=170).grid(
            row=3, column=1, sticky="e", padx=6, pady=10
        )

        tk.Label(
            explanation,
            text=(
                "In this version, the user starts a lab session first.\n\n"
                "The selected application creates:\n"
                "• A page reference string for memory simulation\n"
                "• A disk request queue for disk scheduling\n\n"
                "This makes the simulator look different from a simple file-operation based system."
            ),
            bg=self.COLORS["card"],
            fg=self.COLORS["text"],
            justify="left",
            wraplength=560,
            font=("Segoe UI", 10),
        ).grid(row=0, column=0, sticky="w", padx=8, pady=8)

    def create_memory_lab(self):
        page = self.page("Memory Lab")

        form = self.card(page, "Manual Page Replacement")
        concept = self.card(page, "FIFO vs Optimal")
        stats = self.card(page, "Memory Stats")
        self.layout_refs["Memory Lab"] = (form, concept, stats)

        form.grid_columnconfigure(1, weight=1)

        self.label(form, "Page Reference String", 0, 0)
        self.page_refs_entry = self.entry(form, 0, 1, "7 0 1 2 0 3 0 4 2 3 0 3 2")

        self.label(form, "Algorithm", 1, 0)
        self.memory_algo_combo = ttk.Combobox(
            form,
            values=["FIFO", "OPTIMAL"],
            state="readonly",
            style="Clean.TCombobox",
        )
        self.memory_algo_combo.set("FIFO")
        self.memory_algo_combo.grid(row=1, column=1, sticky="ew", padx=6, pady=(2, 8), ipady=4)

        self.button(form, "Run Memory", self.run_memory, "primary", width=140).grid(
            row=2, column=1, sticky="e", padx=6, pady=10
        )

        tk.Label(
            concept,
            text=(
                "FIFO removes the oldest loaded page.\n\n"
                "Optimal removes the page whose next use is farthest in the future.\n\n"
                "Optimal is useful for comparison but not practical in real OS because future references are unknown."
            ),
            bg=self.COLORS["card"],
            fg=self.COLORS["text"],
            justify="left",
            wraplength=560,
            font=("Segoe UI", 10),
        ).grid(row=0, column=0, sticky="w", padx=8, pady=8)

        self.memory_stats_label = tk.Label(
            stats,
            text="",
            bg=self.COLORS["card"],
            fg=self.COLORS["text"],
            justify="left",
            font=("Consolas", 10),
        )
        self.memory_stats_label.grid(row=0, column=0, sticky="w", padx=8, pady=8)

    def create_storage_lab(self):
        page = self.page("Storage Lab")

        create = self.card(page, "Create Directory / File")
        ops = self.card(page, "File Operations")
        listing = self.card(page, "Directory Listing / Storage")
        self.layout_refs["Storage Lab"] = (create, ops, listing)

        create.grid_columnconfigure(1, weight=1)

        self.label(create, "Directory Path", 0, 0)
        self.dir_entry = self.entry(create, 0, 1, "/lab")
        self.button(create, "Create Directory", self.create_dir, "primary", width=155).grid(
            row=0, column=2, padx=6, pady=(18, 8)
        )

        self.label(create, "File Path", 1, 0)
        self.file_path_entry = self.entry(create, 1, 1, "/lab/session_notes.txt")
        self.button(create, "Create File", self.create_file, "success", width=130).grid(
            row=1, column=2, padx=6, pady=(18, 8)
        )

        self.label(create, "Visibility", 2, 0)
        self.visibility_combo = ttk.Combobox(
            create,
            values=["public", "private"],
            state="readonly",
            style="Clean.TCombobox",
        )
        self.visibility_combo.set("public")
        self.visibility_combo.grid(row=2, column=1, sticky="ew", padx=6, pady=(2, 8), ipady=4)

        self.label(create, "Permission", 3, 0)
        self.permission_combo = ttk.Combobox(
            create,
            values=["read-write", "read-only"],
            state="readonly",
            style="Clean.TCombobox",
        )
        self.permission_combo.set("read-write")
        self.permission_combo.grid(row=3, column=1, sticky="ew", padx=6, pady=(2, 8), ipady=4)

        self.label(create, "Content", 4, 0, "nw")
        self.file_content = ScrolledText(
            create,
            height=6,
            bg=self.COLORS["input"],
            relief="flat",
            font=("Segoe UI", 10),
            padx=8,
            pady=8,
        )
        self.file_content.insert("1.0", "Session file stored with linked list allocation.")
        self.file_content.grid(row=4, column=1, columnspan=2, sticky="nsew", padx=6, pady=(2, 8))

        ops.grid_columnconfigure(1, weight=1)

        self.label(ops, "Target Path", 0, 0)
        self.target_path_entry = self.entry(ops, 0, 1, "/lab/session_notes.txt")

        self.label(ops, "New Content", 1, 0, "nw")
        self.write_content = ScrolledText(
            ops,
            height=8,
            bg=self.COLORS["input"],
            relief="flat",
            font=("Segoe UI", 10),
            padx=8,
            pady=8,
        )
        self.write_content.insert("1.0", "Updated linked allocation file content.")
        self.write_content.grid(row=1, column=1, sticky="nsew", padx=6, pady=(2, 8))

        action_bar = tk.Frame(ops, bg=self.COLORS["card"])
        action_bar.grid(row=2, column=1, sticky="e", padx=6, pady=8)

        self.button(action_bar, "Read", self.read_file, "success", width=86).grid(row=0, column=0, padx=4)
        self.button(action_bar, "Write", self.write_file, "primary", width=86).grid(row=0, column=1, padx=4)
        self.button(action_bar, "Delete", self.delete_file, "danger", width=86).grid(row=0, column=2, padx=4)

        listing.grid_columnconfigure(1, weight=1)

        self.label(listing, "Directory Path", 0, 0)
        self.list_path_entry = self.entry(listing, 0, 1, "/")
        self.button(listing, "List Directory", self.list_dir, "primary", width=132).grid(
            row=0, column=2, padx=6, pady=(18, 8)
        )
        self.button(listing, "Storage Stats", self.storage_stats, "slate", width=132).grid(
            row=0, column=3, padx=6, pady=(18, 8)
        )

    def create_disk_lab(self):
        page = self.page("Disk Lab")

        form = self.card(page, "Disk Scheduling")
        concept = self.card(page, "SCAN / C-SCAN")
        self.layout_refs["Disk Lab"] = (form, concept)

        form.grid_columnconfigure(1, weight=1)

        self.label(form, "Requests", 0, 0)
        self.disk_requests_entry = self.entry(form, 0, 1, "82 170 43 140 24 16 190")

        self.label(form, "Initial Head", 1, 0)
        self.head_entry = self.entry(form, 1, 1, "50")

        self.label(form, "Algorithm", 2, 0)
        self.disk_algo_combo = ttk.Combobox(
            form,
            values=["SCAN", "C-SCAN", "FCFS"],
            state="readonly",
            style="Clean.TCombobox",
        )
        self.disk_algo_combo.set("SCAN")
        self.disk_algo_combo.grid(row=2, column=1, sticky="ew", padx=6, pady=(2, 8), ipady=4)

        self.label(form, "Direction", 3, 0)
        self.direction_combo = ttk.Combobox(
            form,
            values=["right", "left"],
            state="readonly",
            style="Clean.TCombobox",
        )
        self.direction_combo.set("right")
        self.direction_combo.grid(row=3, column=1, sticky="ew", padx=6, pady=(2, 8), ipady=4)

        self.button(form, "Run Disk", self.run_disk, "indigo", width=125).grid(
            row=4, column=1, sticky="e", padx=6, pady=10
        )

        tk.Label(
            concept,
            text=(
                "SCAN moves the disk head like an elevator.\n\n"
                "C-SCAN serves requests in one direction, then jumps back.\n\n"
                "The simulator calculates request order, total head movement, and average seek movement."
            ),
            bg=self.COLORS["card"],
            fg=self.COLORS["text"],
            justify="left",
            wraplength=560,
            font=("Segoe UI", 10),
        ).grid(row=0, column=0, sticky="w", padx=8, pady=8)

    def create_security(self):
        page = self.page("Security")

        table_card = self.card(page, "Access Control Policy")
        demo_card = self.card(page, "Security Violation Demo")
        self.layout_refs["Security"] = (table_card, demo_card)

        columns = ("Role", "Policy")
        tree = ttk.Treeview(table_card, columns=columns, show="headings", height=5)
        tree.heading("Role", text="Role")
        tree.heading("Policy", text="Policy")
        tree.column("Role", width=120, anchor="center")
        tree.column("Policy", width=650)

        for row in self.access.printable_role_table():
            tree.insert("", "end", values=row)

        tree.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        table_card.grid_rowconfigure(0, weight=1)
        table_card.grid_columnconfigure(0, weight=1)

        tk.Label(
            demo_card,
            text=(
                "Demo:\n\n"
                "1. Login as student1\n"
                "2. Create private file /lab/session_notes.txt\n"
                "3. Login as guest\n"
                "4. Try to read or delete file\n"
                "5. Access denied event is stored in security log"
            ),
            bg=self.COLORS["card"],
            fg=self.COLORS["text"],
            justify="left",
            wraplength=560,
            font=("Segoe UI", 10),
        ).grid(row=0, column=0, sticky="w", padx=8, pady=8)

    def create_logs(self):
        page = self.page("Audit Logs")

        controls = self.card(page, "View Logs")
        viewer = self.card(page, "Log Content")
        self.layout_refs["Audit Logs"] = (controls, viewer)

        controls.grid_columnconfigure(1, weight=1)

        self.label(controls, "Log Type", 0, 0)
        self.log_combo = ttk.Combobox(
            controls,
            values=["audit", "session", "memory", "storage", "disk", "security"],
            state="readonly",
            style="Clean.TCombobox",
        )
        self.log_combo.set("security")
        self.log_combo.grid(row=0, column=1, sticky="ew", padx=6, pady=(2, 8), ipady=4)

        self.button(controls, "Show Log", self.show_log, "primary", width=110).grid(
            row=0, column=2, padx=6, pady=(18, 8)
        )
        self.button(controls, "Security Log", lambda: self.show_named_log("security"), "danger", width=120).grid(
            row=0, column=3, padx=6, pady=(18, 8)
        )

        viewer.grid_rowconfigure(0, weight=1)
        viewer.grid_columnconfigure(0, weight=1)

        self.log_viewer = ScrolledText(
            viewer,
            height=18,
            bg=self.COLORS["input"],
            fg=self.COLORS["text"],
            relief="flat",
            font=("Consolas", 10),
            padx=10,
            pady=10,
        )
        self.log_viewer.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

    def on_resize(self, event):
        if event.widget != self.root:
            return

        width = self.root.winfo_width()

        compact = width < 1050
        single = width < 1080

        if compact != self.compact_nav:
            self.compact_nav = compact
            self.apply_nav_mode()

        if single != self.single_column:
            self.single_column = single
            self.apply_responsive_layout()

    def apply_nav_mode(self):
        for item in self.nav_buttons.values():
            button = item["button"]

            if self.compact_nav:
                button.text = item["short"]
                button.width_value = 54
                button.configure(width=54)
            else:
                button.text = item["full"]
                button.width_value = 132
                button.configure(width=132)

            button.draw(button.normal)

    def apply_responsive_layout(self):
        if "Overview" in self.layout_refs:
            self.place_pair(*self.layout_refs["Overview"], start_row=2)

        if "Session Lab" in self.layout_refs:
            self.place_pair(*self.layout_refs["Session Lab"], start_row=0)

        if "Memory Lab" in self.layout_refs:
            form, concept, stats = self.layout_refs["Memory Lab"]
            self.clear_grid(form, concept, stats)

            if self.single_column:
                form.grid(row=0, column=0, columnspan=2, sticky="nsew", pady=(0, 10))
                concept.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(0, 10))
                stats.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 10))
            else:
                form.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=(0, 10))
                concept.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=(0, 10))
                stats.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        if "Storage Lab" in self.layout_refs:
            create, ops, listing = self.layout_refs["Storage Lab"]
            self.clear_grid(create, ops, listing)

            if self.single_column:
                create.grid(row=0, column=0, columnspan=2, sticky="nsew", pady=(0, 10))
                ops.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(0, 10))
                listing.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 10))
            else:
                create.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=(0, 10))
                ops.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=(0, 10))
                listing.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        if "Disk Lab" in self.layout_refs:
            self.place_pair(*self.layout_refs["Disk Lab"], start_row=0)

        if "Security" in self.layout_refs:
            self.place_pair(*self.layout_refs["Security"], start_row=0)

        if "Audit Logs" in self.layout_refs:
            controls, viewer = self.layout_refs["Audit Logs"]
            self.clear_grid(controls, viewer)
            controls.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
            viewer.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(0, 10))

    def place_pair(self, left, right, start_row=0):
        self.clear_grid(left, right)

        if self.single_column:
            left.grid(row=start_row, column=0, columnspan=2, sticky="nsew", pady=(0, 10))
            right.grid(row=start_row + 1, column=0, columnspan=2, sticky="nsew", pady=(0, 10))
        else:
            left.grid(row=start_row, column=0, sticky="nsew", padx=(0, 8), pady=(0, 10))
            right.grid(row=start_row, column=1, sticky="nsew", padx=(8, 0), pady=(0, 10))

    def clear_grid(self, *widgets):
        for widget in widgets:
            widget.grid_forget()

    def show_page(self, page):
        self.active_page = page
        self.pages[page].tkraise()
        self.subtitle_label.configure(text=self.PAGE_SUBTITLES.get(page, ""))
        self.apply_responsive_layout()
        self.refresh_status()

        for name, item in self.nav_buttons.items():
            button = item["button"]

            if name == page:
                button.normal = self.COLORS["primary"]
                button.hover = self.COLORS["primary_hover"]
                button.fg = "white"
            else:
                button.normal = "#ccfbf1"
                button.hover = "#99f6e4"
                button.fg = "#134e4a"

            button.draw(button.normal)

    def write(self, text):
        self.console.write(text)

    def capture(self, action):
        buffer = io.StringIO()

        try:
            with redirect_stdout(buffer):
                result = action()

            output = buffer.getvalue().strip()

            if output:
                self.write(output)

            self.refresh_status()
            return result

        except Exception as error:
            messagebox.showerror("Error", str(error))
            self.write(f"ERROR: {error}")
            self.logger.audit(f"GUI error: {error}")
            self.refresh_status()
            return None

    def login(self):
        role = self.role_combo.get().strip().lower()
        username = self.username_entry.get().strip() or role

        if not self.access.is_valid_role(role):
            messagebox.showerror("Invalid Role", "Select admin, student, or guest.")
            return

        self.current_role.set(role)
        self.current_user.set(username)
        self.logger.session(f"User switched | user='{username}' role='{role}'")
        self.write(f"Logged in as {username} ({role.upper()}).")
        self.refresh_status()

    def start_session(self):
        user = self.current_user.get()
        role = self.current_role.get()

        if not self.access.allowed(role, "start_session", username=user):
            self.write("Access denied: cannot start session.")
            return

        application = self.application_combo.get()
        memory_algorithm = self.session_memory_combo.get()
        disk_algorithm = self.session_disk_combo.get()

        def action():
            session = self.sessions.start_session(user, role, application)

            print("\nLAB SESSION STARTED")
            print("-" * 75)
            print(f"Session ID: {session['session_id']}")
            print(f"User: {user}")
            print(f"Role: {role}")
            print(f"Application: {application}")
            print(f"Description: {session['description']}")
            print(f"Page references: {session['pages']}")
            print(f"Disk requests: {session['disk_requests']}")
            print("-" * 75)

            stats = self.memory.simulate(session["pages"], memory_algorithm)
            self.memory.print_stats(stats)

            result = self.disk.schedule(session["disk_requests"], 50, disk_algorithm, "right")
            self.disk.print_result(result)

        self.capture(action)

    def run_memory(self):
        raw = self.page_refs_entry.get().strip()
        algorithm = self.memory_algo_combo.get().strip()

        try:
            refs = [int(item) for item in raw.split()]
        except ValueError:
            messagebox.showerror("Invalid Input", "Page reference string must contain numbers only.")
            return

        def action():
            stats = self.memory.simulate(refs, algorithm)
            self.memory.print_stats(stats)

        self.capture(action)

    def run_disk(self):
        raw = self.disk_requests_entry.get().strip()
        algorithm = self.disk_algo_combo.get().strip()
        direction = self.direction_combo.get().strip()

        try:
            requests = [int(item) for item in raw.split()]
            head = int(self.head_entry.get().strip())
        except ValueError:
            messagebox.showerror("Invalid Input", "Disk requests and head must be numeric.")
            return

        def action():
            result = self.disk.schedule(requests, head, algorithm, direction)
            self.disk.print_result(result)

        self.capture(action)

    def create_dir(self):
        path = self.dir_entry.get().strip()
        self.capture(lambda: self.storage.create_directory(path, self.current_role.get(), self.current_user.get()))

    def create_file(self):
        path = self.file_path_entry.get().strip()
        content = self.file_content.get("1.0", "end").strip()
        visibility = self.visibility_combo.get()
        permission = self.permission_combo.get()

        self.capture(
            lambda: self.storage.create_file(
                path,
                content,
                self.current_role.get(),
                self.current_user.get(),
                visibility,
                permission,
            )
        )

    def read_file(self):
        path = self.target_path_entry.get().strip()

        def action():
            result = self.storage.read_file(path, self.current_role.get(), self.current_user.get())

            if result:
                print("\nIntegrated Disk + Memory Activity for File Read")
                print("-" * 75)

                disk_result = self.disk.schedule(result["blocks"], 50, "SCAN", "right")
                self.disk.print_result(disk_result)

                pages = [block % 32 for block in result["blocks"]]
                stats = self.memory.simulate(pages, "FIFO")
                self.memory.print_stats(stats)

        self.capture(action)

    def write_file(self):
        path = self.target_path_entry.get().strip()
        content = self.write_content.get("1.0", "end").strip()

        self.capture(lambda: self.storage.write_file(path, content, self.current_role.get(), self.current_user.get()))

    def delete_file(self):
        path = self.target_path_entry.get().strip()

        if not messagebox.askyesno("Confirm Delete", f"Delete file?\n{path}"):
            return

        self.capture(lambda: self.storage.delete_file(path, self.current_role.get(), self.current_user.get()))

    def list_dir(self):
        path = self.list_path_entry.get().strip() or "/"
        self.capture(lambda: self.storage.list_directory(path, self.current_role.get(), self.current_user.get()))

    def storage_stats(self):
        self.capture(lambda: self.storage.print_storage_stats())

    def show_named_log(self, name):
        self.log_combo.set(name)
        self.show_log()

    def show_log(self):
        mapping = {
            "audit": "audit_log.txt",
            "session": "session_log.txt",
            "memory": "memory_report.txt",
            "storage": "storage_report.txt",
            "disk": "disk_report.txt",
            "security": "security_report.txt",
        }

        name = self.log_combo.get()
        file_path = BASE_DIR / "logs" / mapping[name]

        try:
            content = file_path.read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            content = "Log file not found."

        if not content:
            content = "Log file is empty."

        self.log_viewer.delete("1.0", "end")
        self.log_viewer.insert("1.0", content)
        self.write(f"Displayed {name} log.")

    def refresh_status(self):
        role = self.current_role.get().upper()
        stats = self.memory.current_stats()
        storage = self.storage.storage_stats()

        self.status_label.configure(
            text=f"Current User: {self.current_user.get()} | Role: {role} | Page Faults: {stats['page_faults']} | Storage: {storage['storage_utilization']:.0f}%"
        )

        if hasattr(self, "stat_labels"):
            self.stat_labels["Current Role"].configure(text=role)
            self.stat_labels["Page Faults"].configure(text=str(stats["page_faults"]))
            self.stat_labels["Memory Usage"].configure(text=f"{stats['memory_utilization']:.0f}%")
            self.stat_labels["Storage Usage"].configure(text=f"{storage['storage_utilization']:.0f}%")

        if hasattr(self, "memory_stats_label"):
            self.memory_stats_label.configure(
                text=(
                    f"Algorithm: {stats['algorithm']}\n"
                    f"Theoretical Frames: {stats['theoretical_frames']}\n"
                    f"Total Accesses: {stats['total_accesses']}\n"
                    f"Page Hits: {stats['page_hits']}\n"
                    f"Page Faults: {stats['page_faults']}\n"
                    f"Page Fault Frequency: {stats['page_fault_frequency']:.2f}\n"
                    f"Memory Utilization: {stats['memory_utilization']:.2f}%\n"
                    f"Frames: {stats['frames']}"
                )
            )

    def on_close(self):
        self.logger.audit("Session-based UI closed")
        try:
            self.console.window.destroy()
        except tk.TclError:
            pass
        self.root.destroy()


def main():
    root = tk.Tk()
    app = SessionBasedDigitalLabGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
