import os
import tkinter as tk
from tkinter import filedialog
from PIL import Image

# 20 unique printable ASCII characters ordered from darkest (0) to lightest (255)
ASCII_CHARS = "$@B%8WM#*oakbd+~-:. "
RESET = "\033[0m"


def build_ansi_prefix(use_bold: bool, use_italic: bool, use_underline: bool, use_strike: bool) -> str:
    codes = []
    if use_bold:
        codes.append("1")
    if use_italic:
        codes.append("3")
    if use_underline:
        codes.append("4")
    if use_strike:
        codes.append("9")
    return f"\033[{';'.join(codes)}m" if codes else ""


def image_to_ascii(
    image_path: str,
    new_width: int = 120,
    use_color: bool = True,
    invert: bool = False,
    use_bold: bool = False,
    use_italic: bool = False,
    use_underline: bool = False,
    use_strike: bool = False,
    auto_shade_styles: bool = False,
) -> tuple[str, str]:
    ramp = ASCII_CHARS[::-1] if invert else ASCII_CHARS
    style_prefix = build_ansi_prefix(use_bold, use_italic, use_underline, use_strike)

    with Image.open(image_path).convert("RGB") as img:
        width, height = img.size
        aspect_ratio = height / width
        new_height = max(1, int(new_width * aspect_ratio * 0.55))
        img = img.resize((new_width, new_height))

        rgb_pixels = list(img.getdata())
        gray_pixels = list(img.convert("L").getdata())

        ansi_lines = []
        plain_lines = []

        for row in range(new_height):
            ansi_row = []
            plain_row = []
            for col in range(new_width):
                idx = row * new_width + col
                r, g, b = rgb_pixels[idx]
                brightness = gray_pixels[idx]

                char = ramp[brightness * len(ramp) // 256]
                plain_row.append(char)

                # Optional dynamic style shading based on brightness
                dynamic_style = ""
                if auto_shade_styles:
                    if brightness < 64:
                        dynamic_style = "\033[1m"   # Bold for deep shadows
                    elif brightness < 128:
                        dynamic_style = "\033[4m"   # Underline for mid-darks
                    elif brightness < 192:
                        dynamic_style = "\033[3m"   # Italic for mid-lights
                    else:
                        dynamic_style = "\033[9m"   # Strikethrough for highlights

                color_code = f"\033[38;2;{r};{g};{b}m" if use_color else ""
                prefix = f"{style_prefix}{dynamic_style}{color_code}"

                if prefix:
                    ansi_row.append(f"{prefix}{char}{RESET}")
                else:
                    ansi_row.append(char)

            ansi_lines.append("".join(ansi_row))
            plain_lines.append("".join(plain_row))

        return "\n".join(ansi_lines), "\n".join(plain_lines)


class AsciiConverterApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("2D Image to ASCII Studio")
        self.root.geometry("420x430")
        self.root.configure(padx=20, pady=15)

        self.selected_file = None

        # Header
        tk.Label(
            root,
            text="2D Image to ASCII Converter",
            font=("TkDefaultFont", 14, "bold"),
        ).pack(pady=(0, 10))

        # File Info Box
        self.file_label = tk.Label(
            root,
            text="Selected file: None",
            fg="#555555",
            wraplength=370,
        )
        self.file_label.pack(pady=(0, 10))

        # Width Slider
        width_frame = tk.Frame(root)
        width_frame.pack(fill="x", pady=5)
        tk.Label(width_frame, text="Output Width (chars):").pack(side="left")
        self.width_var = tk.IntVar(value=120)
        tk.Scale(
            width_frame,
            from_=40,
            to=240,
            orient="horizontal",
            variable=self.width_var,
            length=200,
        ).pack(side="right")

        # Color & Shading Options
        options_frame = tk.LabelFrame(root, text="Color & Text Styles", padx=12, pady=8)
        options_frame.pack(fill="x", pady=10)

        self.color_var = tk.BooleanVar(value=True)
        self.invert_var = tk.BooleanVar(value=False)
        self.auto_shade_var = tk.BooleanVar(value=False)
        self.bold_var = tk.BooleanVar(value=True)
        self.italic_var = tk.BooleanVar(value=False)
        self.underline_var = tk.BooleanVar(value=False)
        self.strike_var = tk.BooleanVar(value=False)

        tk.Checkbutton(options_frame, text="Enable TrueColor (RGB)", variable=self.color_var).grid(row=0, column=0, sticky="w")
        tk.Checkbutton(options_frame, text="Invert Brightness (Dark Mode)", variable=self.invert_var).grid(row=0, column=1, sticky="w")
        tk.Checkbutton(options_frame, text="Auto-Shade by Brightness", variable=self.auto_shade_var).grid(row=1, column=0, columnspan=2, sticky="w")

        tk.Checkbutton(options_frame, text="Bold", variable=self.bold_var).grid(row=2, column=0, sticky="w")
        tk.Checkbutton(options_frame, text="Italic", variable=self.italic_var).grid(row=2, column=1, sticky="w")
        tk.Checkbutton(options_frame, text="Underline", variable=self.underline_var).grid(row=3, column=0, sticky="w")
        tk.Checkbutton(options_frame, text="Strikethrough", variable=self.strike_var).grid(row=3, column=1, sticky="w")

        # Action Buttons
        btn_frame = tk.Frame(root)
        btn_frame.pack(pady=15)

        tk.Button(
            btn_frame,
            text="1. Select Image",
            command=self.pick_image,
            padx=12,
            pady=6,
        ).grid(row=0, column=0, padx=6)

        self.convert_btn = tk.Button(
            btn_frame,
            text="2. Convert & Print",
            command=self.run_conversion,
            state="disabled",
            padx=12,
            pady=6,
        )
        self.convert_btn.grid(row=0, column=1, padx=6)

        # Status Bar
        self.status_label = tk.Label(root, text="Choose an image to begin.", fg="#2b5b84")
        self.status_label.pack(pady=(5, 0))

    def pick_image(self):
        file_path = filedialog.askopenfilename(
            title="Select an image",
            filetypes=[
                ("Image files", "*.jpg *.jpeg *.png *.bmp *.gif *.webp"),
                ("All files", "*.*"),
            ],
        )
        if file_path:
            self.selected_file = file_path
            filename = os.path.basename(file_path)
            with Image.open(file_path) as img:
                w, h = img.size
            self.file_label.config(text=f"Selected: {filename} ({w}x{h}px)", fg="#000000")
            self.convert_btn.config(state="normal")
            self.status_label.config(text="Ready! Adjust settings or click Convert & Print.")

    def run_conversion(self):
        if not self.selected_file:
            return

        ansi_art, plain_art = image_to_ascii(
            image_path=self.selected_file,
            new_width=self.width_var.get(),
            use_color=self.color_var.get(),
            invert=self.invert_var.get(),
            use_bold=self.bold_var.get(),
            use_italic=self.italic_var.get(),
            use_underline=self.underline_var.get(),
            use_strike=self.strike_var.get(),
            auto_shade_styles=self.auto_shade_var.get(),
        )

        # Print colored & styled ASCII directly to terminal
        print("\n" + ansi_art + "\n")

        # Save both plain text and ANSI colored versions
        with open("ascii_plain.txt", "w", encoding="utf-8") as f:
            f.write(plain_art)
        with open("ascii_color.ans", "w", encoding="utf-8") as f:
            f.write(ansi_art)

        self.status_label.config(
            text="Printed to terminal! Saved ascii_plain.txt & ascii_color.ans"
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = AsciiConverterApp(root)
    root.mainloop()
