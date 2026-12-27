"""Image ASCII Studio. Requires Python 3.9+, Tkinter and Pillow.

Run this file with Python. Completed previews are saved in the local app library.
Use Save as to export a PNG, JPEG, plain-text or ANSI file to any folder.
"""

import json
import math
import os
from pathlib import Path
import queue
import shutil
import sys
import tempfile
import threading
from datetime import datetime, timezone
from uuid import uuid4
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageTk

ASCII_CHARS = "$@B%8WM#*oakbd+~-:. "
RESET = "\033[0m"
DEFAULT_SETTINGS = {
    "new_width": 120,
    "use_color": True,
    "invert": False,
    "use_bold": True,
    "use_italic": False,
    "use_underline": False,
    "use_strike": False,
    "auto_shade_styles": False,
    "background": "Dark",
}
MAX_CELLS = 70000
APP_VERSION = "0.3.0-alpha.1"
MAX_EXPORT_PIXELS = 40_000_000


def export_image_size(size, scale_percent=100):
    """Scale raster output independently of the number of ASCII characters."""
    try:
        percent = float(scale_percent)
    except (TypeError, ValueError):
        raise ValueError("Enter an image scale between 10 and 400 percent.") from None
    if not math.isfinite(percent) or not 10 <= percent <= 400:
        raise ValueError("Enter an image scale between 10 and 400 percent.")
    width, height = (max(1, round(value * percent / 100)) for value in size)
    if width * height > MAX_EXPORT_PIXELS or max(width, height) > 16384:
        raise ValueError("This export is too large. Choose a smaller image scale (maximum 40 megapixels).")
    return width, height


def build_ansi_prefix(use_bold, use_italic, use_underline, use_strike):
    codes = []
    for enabled, code in zip(
        (use_bold, use_italic, use_underline, use_strike), ("1", "3", "4", "9")
    ):
        if enabled:
            codes.append(code)
    return f"\033[{';'.join(codes)}m" if codes else ""


def load_source(path):
    """Load a detached, correctly oriented RGB image, flattening transparency."""
    with Image.open(path) as opened:
        oriented = ImageOps.exif_transpose(opened)
        rgba = oriented.convert("RGBA")
        background = Image.new("RGBA", rgba.size, "white")
        return Image.alpha_composite(background, rgba).convert("RGB")


def ascii_data(image, settings):
    width = int(settings["new_width"])
    if not 1 <= width <= 500:
        raise ValueError("Choose an output width between 1 and 500 characters.")
    height = max(1, int(width * image.height / image.width * 0.55))
    if width * height > MAX_CELLS:
        raise ValueError("This image is very tall. Lower the output width and try again.")
    small = image.resize((width, height), Image.Resampling.LANCZOS)
    rgb_pixels = list(small.getdata())
    gray_pixels = list(small.convert("L").getdata())
    ramp = ASCII_CHARS[::-1] if settings["invert"] else ASCII_CHARS
    style_prefix = build_ansi_prefix(
        settings["use_bold"], settings["use_italic"],
        settings["use_underline"], settings["use_strike"],
    )
    plain_lines, ansi_lines = [], []
    for row in range(height):
        plain_row, ansi_row = [], []
        for column in range(width):
            index = row * width + column
            brightness = gray_pixels[index]
            character = ramp[brightness * len(ramp) // 256]
            plain_row.append(character)
            dynamic_style = ""
            if settings["auto_shade_styles"]:
                dynamic_style = ("\033[1m", "\033[4m", "\033[3m", "\033[9m")[brightness // 64]
            red, green, blue = rgb_pixels[index]
            color = f"\033[38;2;{red};{green};{blue}m" if settings["use_color"] else ""
            prefix = style_prefix + dynamic_style + color
            ansi_row.append(prefix + character + RESET if prefix else character)
        plain_lines.append("".join(plain_row))
        ansi_lines.append("".join(ansi_row))
    return "\n".join(ansi_lines), "\n".join(plain_lines), small, gray_pixels


def image_to_ascii(
    image_path, new_width=120, use_color=True, invert=False,
    use_bold=False, use_italic=False, use_underline=False,
    use_strike=False, auto_shade_styles=False,
):
    """Retain the original callable API and return (ANSI text, plain text)."""
    settings = dict(DEFAULT_SETTINGS)
    settings.update(
        new_width=new_width, use_color=use_color, invert=invert,
        use_bold=use_bold, use_italic=use_italic,
        use_underline=use_underline, use_strike=use_strike,
        auto_shade_styles=auto_shade_styles,
    )
    ansi, plain, _, _ = ascii_data(load_source(image_path), settings)
    return ansi, plain


def preview_font():
    candidates = [
        "/System/Library/Fonts/Menlo.ttc",
        str(Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "consola.ttf"),
        "DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, 14)
        except OSError:
            continue
    return ImageFont.load_default()


def render_ascii(plain, small, gray_pixels, settings):
    """Rasterise the exact text and colours used for terminal output."""
    font = preview_font()
    cell_width = max(11, math.ceil(font.getlength("M")) + 2)
    cell_height = round(cell_width / 0.55)
    dark = settings.get("background", "Dark") == "Dark"
    background = (17, 24, 39) if dark else (250, 250, 250)
    foreground = (232, 238, 248) if dark else (25, 32, 44)
    result = Image.new("RGB", (small.width * cell_width, small.height * cell_height), background)
    masks = {}
    pixels = list(small.getdata())
    for row, text in enumerate(plain.splitlines()):
        for column, character in enumerate(text):
            index = row * small.width + column
            bold, italic, underline, strike = (
                settings["use_bold"], settings["use_italic"],
                settings["use_underline"], settings["use_strike"],
            )
            if settings["auto_shade_styles"]:
                band = gray_pixels[index] // 64
                bold = bold or band == 0
                underline = underline or band == 1
                italic = italic or band == 2
                strike = strike or band == 3
            key = (character, bold, italic, underline, strike)
            if key not in masks:
                mask = Image.new("L", (cell_width, cell_height))
                draw = ImageDraw.Draw(mask)
                draw.text((1, 0), character, font=font, fill=255, stroke_width=int(bold))
                if italic:
                    mask = mask.transform(
                        mask.size, Image.Transform.AFFINE,
                        (1, 0.18, -cell_height * 0.12, 0, 1, 0),
                        resample=Image.Resampling.BICUBIC,
                    )
                draw = ImageDraw.Draw(mask)
                if underline:
                    draw.line((0, cell_height - 3, cell_width, cell_height - 3), fill=255)
                if strike:
                    draw.line((0, cell_height // 2, cell_width, cell_height // 2), fill=255)
                masks[key] = mask
            color = pixels[index] if settings["use_color"] else foreground
            result.paste(color, (column * cell_width, row * cell_height), masks[key])
    return result


def default_library_directory():
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    elif os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "ImageASCIIStudio" / "conversions"


class ConversionLibrary:
    """Each entry is an independent atomic snapshot. No shared index can be lost."""

    def __init__(self, directory=None):
        self.directory = Path(directory) if directory else default_library_directory()
        self.directory.mkdir(parents=True, exist_ok=True)

    def save(self, source, artwork, ansi, plain, name, settings):
        entry_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + "-" + uuid4().hex
        metadata = {
            "version": 1, "id": entry_id, "name": name,
            "created": datetime.now(timezone.utc).isoformat(), "settings": settings,
            "source_size": list(source.size), "output_size": list(artwork.size),
        }
        temporary = Path(tempfile.mkdtemp(prefix=".pending-", dir=self.directory))
        try:
            source.save(temporary / "original.png")
            artwork.save(temporary / "ascii.png")
            (temporary / "ascii.txt").write_text(plain, encoding="utf-8")
            (temporary / "ascii.ans").write_text(ansi, encoding="utf-8")
            (temporary / "entry.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
            temporary.rename(self.directory / entry_id)
        finally:
            if temporary.exists():
                shutil.rmtree(temporary)
        return metadata

    def entries(self):
        result, unreadable = [], 0
        for directory in self.directory.iterdir():
            if not directory.is_dir() or directory.name.startswith("."):
                continue
            try:
                metadata = json.loads((directory / "entry.json").read_text(encoding="utf-8"))
                if not isinstance(metadata, dict) or not isinstance(metadata.get("name"), str):
                    raise ValueError("Invalid entry metadata")
                if not all((directory / filename).is_file() for filename in
                           ("original.png", "ascii.png", "ascii.txt", "ascii.ans")):
                    raise ValueError("Incomplete conversion")
                metadata["id"] = directory.name
                result.append(metadata)
            except (OSError, ValueError, TypeError):
                unreadable += 1
        return sorted(result, key=lambda entry: str(entry.get("created", "")), reverse=True), unreadable

    def load(self, entry_id):
        # Only directory names returned by entries() may be loaded.
        if Path(entry_id).name != entry_id or entry_id.startswith("."):
            raise ValueError("Invalid conversion identifier")
        directory = self.directory / entry_id
        metadata = json.loads((directory / "entry.json").read_text(encoding="utf-8"))
        if not isinstance(metadata, dict) or not isinstance(metadata.get("name"), str):
            raise ValueError("This saved conversion has damaged metadata.")
        stored_settings = metadata.get("settings", {})
        if not isinstance(stored_settings, dict):
            raise ValueError("This saved conversion has damaged settings.")
        settings = dict(DEFAULT_SETTINGS)
        settings.update({key: value for key, value in stored_settings.items() if key in settings})
        if type(settings["new_width"]) is not int or not 1 <= settings["new_width"] <= 500:
            raise ValueError("This saved conversion has an invalid output width.")
        if settings["background"] not in ("Dark", "Light"):
            raise ValueError("This saved conversion has an invalid background setting.")
        for key in DEFAULT_SETTINGS:
            if key not in ("new_width", "background") and type(settings[key]) is not bool:
                raise ValueError("This saved conversion has an invalid text-style setting.")
        metadata["settings"] = settings
        with Image.open(directory / "original.png") as image:
            original = image.convert("RGB")
        with Image.open(directory / "ascii.png") as image:
            artwork = image.convert("RGB")
        return {
            "original": original, "artwork": artwork,
            "plain": (directory / "ascii.txt").read_text(encoding="utf-8"),
            "ansi": (directory / "ascii.ans").read_text(encoding="utf-8"),
            "metadata": metadata,
        }


def export_conversion(result, destination, scale_percent=100):
    """Replace the destination only after the complete export has been written."""
    path = Path(destination)
    extension = path.suffix.lower()
    if extension not in (".png", ".jpg", ".jpeg", ".txt", ".ans"):
        raise ValueError("Choose PNG, JPEG, TXT or ANSI as the file format.")
    artwork = result["artwork"]
    if extension in (".png", ".jpg", ".jpeg"):
        size = export_image_size(artwork.size, scale_percent)
        if size != artwork.size:
            artwork = artwork.resize(size, Image.Resampling.LANCZOS)
    descriptor, temporary_name = tempfile.mkstemp(prefix=".ascii-export-", dir=path.parent)
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        if extension == ".png":
            artwork.save(temporary, format="PNG")
        elif extension in (".jpg", ".jpeg"):
            artwork.convert("RGB").save(temporary, format="JPEG", quality=95)
        else:
            text = result["plain"] if extension == ".txt" else result["ansi"]
            temporary.write_text(text, encoding="utf-8")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class ComparisonCanvas(tk.Canvas):
    def __init__(self, parent, on_choose):
        super().__init__(parent, bg="#e8edf4", highlightthickness=0, cursor="hand2")
        self.original = None
        self.artwork = None
        self.display_original = None
        self.display_artwork = None
        self.photo = None
        self.fraction = 0.5
        self.font_family = tkfont.nametofont("TkDefaultFont").actual("family")
        self.on_choose = on_choose
        self.on_slide = None
        self.resize_job = None
        self.bounds = None
        self.bind("<Configure>", self.schedule_resize)
        self.bind("<Button-1>", self.drag_divider)
        self.bind("<B1-Motion>", self.drag_divider)

    def schedule_resize(self, _event=None):
        if self.resize_job:
            self.after_cancel(self.resize_job)
        self.resize_job = self.after(75, self.fit_images)

    def set_images(self, original, artwork=None):
        self.original, self.artwork = original, artwork
        self.fit_images()

    def fit_images(self):
        self.resize_job = None
        if self.original is None:
            self.draw()
            return
        width, height = max(10, self.winfo_width() - 48), max(10, self.winfo_height() - 48)
        reference = self.artwork if self.artwork is not None else self.original
        scale = min(width / reference.width, height / reference.height)
        size = (max(1, round(reference.width * scale)), max(1, round(reference.height * scale)))
        self.display_original = self.original.resize(size, Image.Resampling.LANCZOS)
        self.display_artwork = None
        if self.artwork is not None:
            self.display_artwork = self.artwork.resize(size, Image.Resampling.LANCZOS)
        self.draw()

    def set_fraction(self, value):
        self.fraction = max(0.0, min(1.0, float(value) / 100))
        self.draw()

    def drag_divider(self, event):
        if self.original is None:
            self.on_choose()
            return
        if self.display_artwork is None or self.bounds is None:
            return
        left, top, width, height = self.bounds
        if top <= event.y <= top + height:
            value = max(0.0, min(100.0, (event.x - left) / width * 100))
            if self.on_slide:
                self.on_slide(value)

    def draw(self):
        self.delete("all")
        width, height = self.winfo_width(), self.winfo_height()
        if self.original is None or self.display_original is None:
            self.create_text(width / 2, height / 2 - 22, text="Choose an image to begin",
                             font=(self.font_family, 20, "bold"), fill="#34445b")
            self.create_text(width / 2, height / 2 + 20, text="Click here or use Choose image",
                             font=(self.font_family, 12), fill="#64748b")
            return
        frame = self.display_original.copy()
        cut = round(frame.width * self.fraction)
        if self.display_artwork is not None:
            frame.paste(self.display_artwork.crop((cut, 0, frame.width, frame.height)), (cut, 0))
        left, top = (width - frame.width) // 2, (height - frame.height) // 2
        self.bounds = (left, top, frame.width, frame.height)
        self.photo = ImageTk.PhotoImage(frame, master=self)
        self.create_image(left, top, anchor="nw", image=self.photo)
        if self.display_artwork is not None:
            x = left + cut
            self.create_line(x, top, x, top + frame.height, fill="white", width=3)
            y = top + frame.height / 2
            self.create_oval(x - 15, y - 15, x + 15, y + 15, fill="white", outline="#2563eb", width=2)
            self.create_text(x, y, text="↔", fill="#2563eb", font=(self.font_family, 12, "bold"))


class AsciiConverterApp:
    def __init__(self, root, library_directory=None):
        self.root = root
        self.root.title("Image ASCII Studio")
        self.root.geometry("1280x850")
        self.root.minsize(1000, 700)
        self.root.configure(bg="#f5f6f8")
        self.result = None
        self.source = None
        self.selected_file = None
        self.source_name = "Untitled"
        self.last_directory = str(Path.home() / "Pictures" if (Path.home() / "Pictures").is_dir() else Path.home())
        self.busy = False
        self.closed = False
        self.messages = queue.Queue()
        self.entries_by_id = {}
        self.library = None
        self.vars = {}
        self.controls = []
        self.poll_job = None
        self.configure_style()
        try:
            self.library = ConversionLibrary(library_directory)
        except OSError:
            pass
        self.build_ui()
        self.refresh_library()
        modifier = "Command" if sys.platform == "darwin" else "Control"
        self.root.bind(f"<{modifier}-o>", lambda _event: self.pick_image())
        self.root.bind(f"<{modifier}-s>", lambda _event: self.save_output())
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.poll_job = self.root.after(100, self.poll_messages)

    def configure_style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        family = "Helvetica Neue" if sys.platform == "darwin" else "Segoe UI" if os.name == "nt" else "DejaVu Sans"
        self.font_family = family
        for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont"):
            tkfont.nametofont(name).configure(family=family, size=11)
        style.configure("TFrame", background="#f5f6f8")
        style.configure("Card.TFrame", background="white")
        style.configure("TLabel", background="#f5f6f8", foreground="#1d2d44")
        style.configure("Muted.TLabel", foreground="#64748b")
        style.configure("Title.TLabel", font=(family, 23, "bold"))
        style.configure("TButton", padding=(16, 11), background="#e8ecf2", foreground="#183049", borderwidth=0, focusthickness=2, focuscolor="#94b8f5")
        style.map("TButton", background=[("active", "#d6e3f4")])
        style.configure("Primary.TButton", background="#2563eb", foreground="white", font=(family, 11, "bold"))
        style.map("Primary.TButton", background=[("disabled", "#bdcbea"), ("active", "#1d4ed8")])
        style.configure("TCheckbutton", background="#f5f6f8", padding=(0, 5))
        style.configure("TEntry", padding=8, borderwidth=1, relief="flat")
        style.configure("TSpinbox", padding=6, fieldbackground="white", borderwidth=1)
        style.configure("TCombobox", fieldbackground="white", foreground="#183049", padding=5)
        style.map("TCombobox", fieldbackground=[("readonly", "white")])
        style.configure("Horizontal.TScale", troughcolor="#dce5f0", background="#2563eb", borderwidth=0)
        style.configure("Treeview", rowheight=58, fieldbackground="white", background="white", borderwidth=0)
        style.configure("Treeview.Heading", background="#e8eef6", padding=8)
        style.map("Treeview", background=[("selected", "#dbeafe")], foreground=[("selected", "#142840")])

    def build_ui(self):
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(0, weight=1)
        sidebar = ttk.Frame(self.root, padding=20)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.columnconfigure(0, weight=1)
        sidebar.rowconfigure(4, weight=1)
        ttk.Label(sidebar, text="Image ASCII", font=(self.font_family, 18, "bold")).grid(sticky="w", pady=(0, 18))
        self.choose_button = ttk.Button(sidebar, text="＋  Choose image", command=self.pick_image, style="Primary.TButton")
        self.choose_button.grid(sticky="ew", pady=(0, 28))
        ttk.Label(sidebar, text="YOUR CONVERSIONS", style="Muted.TLabel").grid(sticky="w", pady=(0, 10))
        self.search = tk.StringVar()
        entry = ttk.Entry(sidebar, textvariable=self.search, width=25)
        entry.grid(sticky="ew", pady=(0, 12))
        self.search.trace_add("write", lambda *_args: self.filter_library())
        tree_frame = ttk.Frame(sidebar)
        tree_frame.grid(sticky="nsew")
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(tree_frame, show="tree", selectmode="browse", height=8)
        self.tree.column("#0", width=220, minwidth=140)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.bind("<<TreeviewSelect>>", self.open_library_entry)
        self.library_status = ttk.Label(sidebar, text="No conversions yet", style="Muted.TLabel", wraplength=235)
        self.library_status.grid(sticky="w", pady=(14, 0))
        self.storage_label = ttk.Label(sidebar, text="Completed previews are kept\non this computer.", style="Muted.TLabel")
        self.storage_label.grid(sticky="w", pady=(8, 0))

        main = ttk.Frame(self.root, padding=(12, 24, 26, 18))
        main.grid(row=0, column=1, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(4, weight=1)
        ttk.Label(main, text="Create ASCII art", style="Title.TLabel").grid(sticky="w")
        self.file_label = ttk.Label(main, text="Choose a photo, adjust the settings, then generate a preview.", style="Muted.TLabel")
        self.file_label.grid(sticky="ew", pady=(8, 16))
        self.file_label.bind("<Configure>", lambda event: self.file_label.configure(wraplength=max(100, event.width)))
        settings = ttk.Frame(main)
        settings.grid(sticky="ew", pady=(0, 10))
        settings.columnconfigure(1, weight=1)
        ttk.Label(settings, text="Detail").grid(row=0, column=0, sticky="w", padx=(0, 14))
        self.vars["new_width"] = tk.IntVar(value=120)
        self.width_label = ttk.Label(settings, text="120 characters", width=17)
        self.width_label.grid(row=0, column=2, padx=14)
        self.width_scale = ttk.Scale(settings, from_=40, to=240, variable=self.vars["new_width"],
                                     command=self.width_changed)
        self.width_scale.grid(row=0, column=1, sticky="ew")
        self.controls.append(self.width_scale)
        ttk.Label(settings, text="Background").grid(row=0, column=3, padx=(0, 10))
        self.vars["background"] = tk.StringVar(value="Dark")
        background = ttk.Combobox(settings, textvariable=self.vars["background"], values=("Dark", "Light"), width=7, state="readonly")
        background.grid(row=0, column=4)
        background.bind("<<ComboboxSelected>>", self.mark_changed)
        self.controls.append(background)
        toggles = ttk.Frame(main)
        toggles.grid(sticky="ew", pady=(0, 12))
        options = [
            ("use_color", "RGB colour"), ("invert", "Invert brightness"),
            ("auto_shade_styles", "Style by brightness"), ("use_bold", "Bold"),
            ("use_italic", "Italic"), ("use_underline", "Underline"), ("use_strike", "Strikethrough"),
        ]
        for index, (key, title) in enumerate(options):
            self.vars[key] = tk.BooleanVar(value=DEFAULT_SETTINGS[key])
            control = ttk.Checkbutton(toggles, text=title, variable=self.vars[key], command=self.mark_changed)
            control.grid(row=index // 4, column=index % 4, sticky="w", padx=(0, 18))
            self.controls.append(control)
        self.preview = ComparisonCanvas(main, self.pick_image)
        self.preview.grid(sticky="nsew")
        comparison = ttk.Frame(main)
        comparison.grid(sticky="ew", pady=(12, 16))
        comparison.columnconfigure(1, weight=1)
        ttk.Label(comparison, text="ASCII result", style="Muted.TLabel").grid(row=0, column=0)
        self.compare_var = tk.DoubleVar(value=50)
        self.compare_scale = ttk.Scale(comparison, from_=0, to=100, variable=self.compare_var,
                                       command=self.preview.set_fraction, state="disabled")
        self.compare_scale.grid(row=0, column=1, sticky="ew", padx=18)
        ttk.Label(comparison, text="Original", style="Muted.TLabel").grid(row=0, column=2)
        self.preview.on_slide = self.move_slider
        action_row = ttk.Frame(main)
        action_row.grid(sticky="ew")
        action_row.columnconfigure(1, weight=1)
        self.convert_button = ttk.Button(action_row, text="Generate preview", command=self.run_conversion,
                                         style="Primary.TButton", state="disabled")
        self.convert_button.grid(row=0, column=0, sticky="w")
        self.progress = ttk.Progressbar(action_row, mode="indeterminate", length=100)
        self.progress.grid(row=0, column=1, sticky="w", padx=16)
        self.progress.grid_remove()
        self.export_format = tk.StringVar(value="PNG image")
        self.format_box = ttk.Combobox(action_row, textvariable=self.export_format, state="disabled", width=15,
                                       values=("PNG image", "JPEG image", "Plain text", "ANSI terminal"))
        self.format_box.grid(row=0, column=2, padx=(8, 10))
        self.format_box.bind("<<ComboboxSelected>>", lambda _event: self.update_export_size())
        self.save_button = ttk.Button(action_row, text="Save as…", command=self.save_output, state="disabled")
        self.save_button.grid(row=0, column=3)
        export_row = ttk.Frame(main)
        export_row.grid(sticky="ew", pady=(14, 0))
        export_row.columnconfigure(3, weight=1)
        ttk.Label(export_row, text="Image size", style="Muted.TLabel").grid(row=0, column=0, padx=(0, 10))
        self.export_scale = tk.StringVar(value="100")
        self.scale_box = ttk.Spinbox(export_row, from_=10, to=400, increment=25,
                                     textvariable=self.export_scale, width=6, state="disabled")
        self.scale_box.grid(row=0, column=1)
        ttk.Label(export_row, text="%", style="Muted.TLabel").grid(row=0, column=2, padx=(5, 16))
        self.size_label = ttk.Label(export_row, text="Generate a preview to choose an export size.", style="Muted.TLabel")
        self.size_label.grid(row=0, column=3, sticky="w")
        self.export_scale.trace_add("write", lambda *_args: self.update_export_size())
        bottom = ttk.Frame(main)
        bottom.grid(sticky="ew", pady=(12, 0))
        bottom.columnconfigure(0, weight=1)
        self.status_label = ttk.Label(bottom, text="Ready to choose an image.", style="Muted.TLabel", wraplength=650)
        self.status_label.grid(row=0, column=0, sticky="w")
        self.print_button = ttk.Button(bottom, text="Print to terminal", command=self.print_output, state="disabled")
        self.print_button.grid(row=0, column=1, padx=(10, 0))

    def move_slider(self, value):
        self.compare_var.set(value)
        self.preview.set_fraction(value)

    def width_changed(self, _value):
        self.width_label.configure(text=f"{self.vars['new_width'].get()} characters")
        self.mark_changed()

    def mark_changed(self, _event=None):
        if self.result is not None:
            self.set_export_enabled(False)
            self.status_label.configure(text="Settings changed. Generate a new preview to apply them.")

    def set_export_enabled(self, enabled):
        state = "normal" if enabled else "disabled"
        self.save_button.configure(state=state)
        self.print_button.configure(state=state)
        self.format_box.configure(state="readonly" if enabled else "disabled")
        self.update_export_size()

    def update_export_size(self):
        image_format = self.export_format.get() in ("PNG image", "JPEG image")
        enabled = self.result is not None and not self.busy and self.result_is_current()
        self.scale_box.configure(state="normal" if enabled and image_format else "disabled")
        if not image_format:
            self.size_label.configure(text="Text exports keep the original character count.")
        elif self.result is None:
            self.size_label.configure(text="Generate a preview to choose an export size.")
        else:
            try:
                width, height = export_image_size(self.result["artwork"].size, self.export_scale.get())
                self.size_label.configure(text=f"{width:,} × {height:,} pixels · aspect ratio locked")
            except ValueError as error:
                self.size_label.configure(text=str(error))

    def pick_image(self):
        if self.busy:
            return
        path = filedialog.askopenfilename(
            parent=self.root, title="Choose an image", initialdir=self.last_directory,
            filetypes=[("Images", "*.jpg *.jpeg *.png *.bmp *.gif *.webp *.tif *.tiff"), ("All files", "*")],
        )
        if path:
            self.set_busy(True, "Opening image…")
            self.start_worker("source", lambda: (load_source(path), path))

    def source_ready(self, payload):
        image, path = payload
        self.source = image
        self.selected_file = path
        self.source_name = Path(path).stem
        self.last_directory = str(Path(path).parent)
        self.result = None
        self.set_export_enabled(False)
        self.compare_scale.configure(state="disabled")
        self.preview.set_images(image)
        self.file_label.configure(text=f"{Path(path).name}  ·  {image.width:,} × {image.height:,} pixels")
        self.convert_button.configure(state="normal")
        self.status_label.configure(text="Adjust your settings, then generate a preview.")
        self.tree.selection_remove(self.tree.selection())

    def set_busy(self, busy, text=""):
        self.busy = busy
        self.tree.state(["disabled"] if busy else ["!disabled"])
        self.choose_button.configure(state="disabled" if busy else "normal")
        self.convert_button.configure(state="disabled" if busy or self.source is None else "normal")
        for control in self.controls:
            if isinstance(control, ttk.Combobox):
                control.configure(state="disabled" if busy else "readonly")
            else:
                control.configure(state="disabled" if busy else "normal")
        if busy:
            self.progress.grid()
            self.progress.start(12)
            self.set_export_enabled(False)
        else:
            self.progress.stop()
            self.progress.grid_remove()
        if text:
            self.status_label.configure(text=text)

    def start_worker(self, kind, function):
        def work():
            try:
                self.messages.put((kind, function(), None))
            except Exception as error:
                self.messages.put((kind, None, str(error)))
        threading.Thread(target=work, daemon=True).start()

    def poll_messages(self):
        try:
            while True:
                kind, value, error = self.messages.get_nowait()
                self.set_busy(False)
                if error is not None:
                    self.status_label.configure(text="The operation could not be completed.")
                    self.set_export_enabled(self.result is not None and self.result_is_current())
                    messagebox.showerror("Image ASCII Studio", error, parent=self.root)
                elif kind == "source":
                    self.source_ready(value)
                elif kind == "conversion":
                    self.conversion_ready(value)
                elif kind == "library":
                    self.library_entry_ready(value)
                elif kind == "export":
                    self.status_label.configure(text=f"Saved to {value}")
                    self.set_export_enabled(self.result is not None and self.result_is_current())
        except queue.Empty:
            pass
        if not self.closed:
            self.poll_job = self.root.after(100, self.poll_messages)

    def settings(self):
        return {key: variable.get() for key, variable in self.vars.items()}

    def result_is_current(self):
        return self.result is not None and self.result["metadata"]["settings"] == self.settings()

    def run_conversion(self):
        if self.busy or self.source is None:
            return
        source = self.source
        settings = self.settings()
        name = self.source_name
        self.set_busy(True, "Generating your comparison preview…")

        def convert():
            ansi, plain, small, gray = ascii_data(source, settings)
            artwork = render_ascii(plain, small, gray, settings)
            metadata = {"name": name, "settings": settings}
            warning = ""
            try:
                if self.library is None:
                    self.library = ConversionLibrary()
                metadata = self.library.save(source, artwork, ansi, plain, name, settings)
            except OSError as error:
                warning = f"Preview ready. Library save failed: {error}. Use Save as to export it."
            return {"original": source, "artwork": artwork, "ansi": ansi,
                    "plain": plain, "metadata": metadata, "warning": warning}

        self.start_worker("conversion", convert)

    def conversion_ready(self, result):
        self.result = result
        self.preview.set_images(result["original"], result["artwork"])
        self.compare_scale.configure(state="normal")
        self.move_slider(50)
        self.set_export_enabled(True)
        self.refresh_library()
        self.status_label.configure(text=result["warning"] or "Preview saved to your library. Drag the divider, then choose Save as to export.")

    def refresh_library(self):
        if self.library is None:
            self.library_status.configure(text="Library unavailable. You can still export your previews.")
            return
        try:
            entries, unreadable = self.library.entries()
            self.entries_by_id = {entry["id"]: entry for entry in entries}
            self.filter_library()
            text = f"{len(entries)} saved conversion{'s' if len(entries) != 1 else ''}"
            if unreadable:
                text += f" · {unreadable} unreadable"
            self.library_status.configure(text=text)
        except OSError as error:
            self.library_status.configure(text=f"Cannot read library: {error}")

    def filter_library(self):
        self.tree.delete(*self.tree.get_children())
        search = self.search.get().casefold().strip()
        for entry_id, entry in self.entries_by_id.items():
            if search in entry["name"].casefold():
                try:
                    created = datetime.fromisoformat(entry["created"]).astimezone().strftime("%d %b · %H:%M:%S")
                except (KeyError, TypeError, ValueError):
                    created = "Saved conversion"
                self.tree.insert("", "end", iid=entry_id, text=f"{entry['name']}\n{created}")
        # Rebuilding the list deliberately does not select or load a conversion.
        self.tree.selection_remove(self.tree.selection())

    def open_library_entry(self, _event=None):
        selected = self.tree.selection()
        if self.busy or not selected or self.library is None:
            return
        self.set_busy(True, "Opening saved conversion…")
        entry_id = selected[0]
        self.start_worker("library", lambda: self.library.load(entry_id))

    def library_entry_ready(self, result):
        settings = dict(DEFAULT_SETTINGS)
        settings.update({key: value for key, value in result["metadata"].get("settings", {}).items()
                         if key in DEFAULT_SETTINGS})
        result["metadata"]["settings"] = settings
        self.source, self.source_name = result["original"], result["metadata"]["name"]
        self.selected_file = None
        for key, value in settings.items():
            self.vars[key].set(value)
        self.width_label.configure(text=f"{settings['new_width']} characters")
        self.result = result
        self.preview.set_images(result["original"], result["artwork"])
        self.compare_scale.configure(state="normal")
        self.move_slider(50)
        self.file_label.configure(text=f"{self.source_name}  ·  From your saved library")
        self.convert_button.configure(state="normal")
        self.set_export_enabled(True)
        self.status_label.configure(text="Saved conversion opened. Compare it or export another copy.")

    def save_output(self):
        if self.busy or self.result is None or not self.result_is_current():
            return
        formats = {"PNG image": ".png", "JPEG image": ".jpg", "Plain text": ".txt", "ANSI terminal": ".ans"}
        extension = formats[self.export_format.get()]
        scale = 100
        if extension in (".png", ".jpg"):
            try:
                scale = float(self.export_scale.get())
                export_image_size(self.result["artwork"].size, scale)
            except ValueError as error:
                messagebox.showerror("Image size", str(error), parent=self.root)
                return
        path = filedialog.asksaveasfilename(
            parent=self.root, title="Save your ASCII conversion", initialdir=self.last_directory,
            initialfile=self.source_name + "-ascii" + extension, defaultextension=extension,
            filetypes=[(self.export_format.get(), "*" + extension)],
        )
        if not path:
            return
        self.last_directory = str(Path(path).parent)
        result = self.result
        self.set_busy(True, "Saving your export…")

        def save():
            export_conversion(result, path, scale)
            return path

        self.start_worker("export", save)

    def print_output(self):
        if not self.busy and self.result_is_current():
            if sys.stdout is None:
                messagebox.showinfo("Terminal output", "This app was opened without a terminal. Save an ANSI file to use terminal colours.", parent=self.root)
                return
            try:
                print("\n" + self.result["ansi"] + "\n")
                self.status_label.configure(text="Printed to the terminal used to launch this app.")
            except (OSError, UnicodeError) as error:
                messagebox.showerror("Terminal output", str(error), parent=self.root)

    def close(self):
        if self.busy and not messagebox.askokcancel(
            "Operation in progress", "An operation is still running. Close the app?", parent=self.root
        ):
            return
        self.closed = True
        if self.poll_job:
            self.root.after_cancel(self.poll_job)
        self.root.destroy()


def self_test(report_path, gui=False):
    """Exercise the installed bundle without touching the user's conversion library."""
    report = {"version": APP_VERSION, "platform": sys.platform, "gui": gui, "passed": False}
    root = None
    try:
        with tempfile.TemporaryDirectory(prefix="image-ascii-check-") as directory:
            folder = Path(directory)
            source = Image.new("RGB", (120, 80), (40, 130, 220))
            ImageDraw.Draw(source).rectangle((25, 20, 85, 65), fill=(240, 90, 70))
            settings = dict(DEFAULT_SETTINGS, new_width=40)
            ansi, plain, small, gray = ascii_data(source, settings)
            artwork = render_ascii(plain, small, gray, settings)
            library = ConversionLibrary(folder / "library")
            metadata = library.save(source, artwork, ansi, plain, "Bundle check", settings)
            result = library.load(metadata["id"])
            result["warning"] = ""
            assert result["plain"] == plain and result["artwork"].size == artwork.size
            for percent in (50, 100, 200):
                for extension in ("png", "jpg"):
                    destination = folder / f"output-{percent}.{extension}"
                    export_conversion(result, destination, percent)
                    with Image.open(destination) as image:
                        assert image.size == export_image_size(artwork.size, percent)
            for extension, text in (("txt", plain), ("ans", ansi)):
                destination = folder / ("output." + extension)
                export_conversion(result, destination, 200)
                assert destination.read_text(encoding="utf-8") == text
            if gui:
                root = tk.Tk()
                app = AsciiConverterApp(root, folder / "gui-library")
                app.source = source
                for key, value in settings.items():
                    app.vars[key].set(value)
                app.conversion_ready(result)
                root.update()
                for value in (0, 50, 100):
                    app.move_slider(value)
                    root.update()
                    assert app.preview.fraction == value / 100
                app.export_scale.set("200")
                root.update()
                assert "pixels" in app.size_label.cget("text")
                app.export_format.set("Plain text")
                app.update_export_size()
                assert str(app.scale_box.cget("state")) == "disabled"
                app.close()
                root = None
            report["passed"] = True
            report["checks"] = ["conversion", "library round trip", "scaled PNG/JPEG", "TXT/ANSI"]
            if gui:
                report["checks"].append("Tk interface and comparison slider")
    except Exception:
        import traceback
        report["error"] = traceback.format_exc()
    finally:
        if root is not None:
            root.destroy()
        Path(report_path).write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0 if report["passed"] else 1


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Image ASCII Studio")
    parser.add_argument("--version", action="version", version=APP_VERSION)
    parser.add_argument("--self-test", metavar="REPORT", help="Check conversion and exports in a temporary folder")
    parser.add_argument("--smoke-test", metavar="REPORT", help="Also check the Tk interface (requires a display)")
    args = parser.parse_args()
    if args.self_test or args.smoke_test:
        return self_test(args.self_test or args.smoke_test, gui=bool(args.smoke_test))
    root = tk.Tk()
    AsciiConverterApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

