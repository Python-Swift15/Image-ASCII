# 🖼️ Python Image → ASCII

**Turn your images into coloured text art.** 🎨🐍

A Duke of Edinburgh Bronze Skills project that converts user-selected images into coloured 2D ASCII art.

🚧 **Work in progress.** The current Python version is an early working prototype.

## ✨ Features

- Choose a JPG, PNG, BMP, GIF or WebP through a file picker.
- Set the output width from 40 to 240 characters.
- Map greyscale brightness values from 0–255 to a ramp of 20 ASCII characters.
- Preserve image colours with TrueColor RGB terminal output.
- Toggle bold, italic, underline and strikethrough.
- Invert the brightness mapping or apply text styles by brightness.
- See the selected filename and image dimensions.
- Automatically save plain text and ANSI output after conversion.

The current version uses Pillow for image processing and Tkinter for its interface. Earlier experiments used OpenCV.

## 📦 Development prerelease

Working snapshots are published as **prereleases** while the project is being developed.

[View prereleases and download the working code](https://github.com/Python-Swift15/Image-ASCII/releases)

The first preview includes `PY3imageascii.py`, `requirements.txt` and a ZIP containing the source and instructions. Run it with Python and Pillow using the steps below. A standalone executable is a planned milestone.

## ⚙️ Run

Requires Python 3.9+ with Tkinter and Pillow, plus a desktop session.

```bash
python3 -m pip install -r requirements.txt
python3 "PY3imageascii.py"
```

Run the program from a terminal so you can see its output. Select an image, adjust the controls and click **Convert & Print**. Colour and text styles depend on terminal support.

On Windows, use `py` in place of `python3` if needed. Tkinter is included with many Python installations. Linux systems may require the `python3-tk` system package.

## 💾 Output

Each conversion writes these files in the current working directory, replacing the previous results.

| File | Contents |
| --- | --- |
| `ascii_plain.txt` | Plain ASCII art |
| `ascii_color.ans` | ASCII art with ANSI colour and styling sequences |

The ANSI file is intended for a compatible terminal. A regular text editor may display its escape sequences.

## 📝 Progress

| Session | Work completed |
| --- | --- |
| 15 November 2026 | Chose the project and defined the goal of creating 2D ASCII art. |
| Following session | Used OpenCV to explore greyscale pixels and brightness-to-character mapping. Tested different character ramps and researched text encodings, including Unicode and Chinese characters. Built a separate encoding showroom and chose ASCII for the converter. |
| 29 November 2026 | Built the working converter with RGB terminal colours, text styling toggles, output width controls and file selection. Tested a coloured image and generated terminal output. |
| 6 December 2026 | Researched executable packaging with PyInstaller, separate Windows/macOS/Linux builds, a save-location dialog and a before-and-after slider preview. Planned the tools and implementation approach. |

## 🔬 Research — 6 December 2026

**Research and planning session.** The following approaches are planned for the next implementation stage.

### 📦 Packaging and operating-system compatibility

I checked whether one Windows `.exe` would work across Windows, macOS and Linux. I learnt that PyInstaller bundles the Python interpreter, program and dependencies into a distribution for the system on which it is built. I plan to prepare separate builds for each operating system.

| Target system | Planned package | Build environment |
| --- | --- | --- |
| Windows | `.exe` executable | Windows with Python, Pillow, Tkinter and PyInstaller |
| macOS | Mac executable or `.app` bundle | macOS with Python, Pillow, Tkinter and PyInstaller |
| Linux | Linux executable | Linux with Python, Pillow, Tkinter and PyInstaller |

Each build will need testing on its target system. Processor architecture and operating-system versions also need to be considered.

### 💾 Choosing where to save

I plan to use Tkinter's `filedialog.asksaveasfilename()` to let the user choose an output filename and folder. Python's file-writing functions will save the existing plain-text or ANSI output to the selected path. Cancelling the dialog should return to the app without writing a file.

### 🖼️ Before-and-after slider preview

I plan to use Pillow's image and text-drawing tools to render the ASCII result as an image. The original and rendered result will use matching display dimensions and alignment. Pillow's `ImageTk` will provide images for a Tkinter `Canvas`, with a `Scale` slider controlling the comparison boundary. A callback will update the visible portions as the slider moves.

### 📚 Documentation consulted

- [PyInstaller packaging and platform-specific builds](https://pyinstaller.org/en/stable/operating-mode.html)
- [Tkinter file dialogs](https://docs.python.org/3/library/dialog.html)
- [Pillow ImageDraw for rendering text](https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html)
- [Pillow ImageTk for Tkinter image display](https://pillow.readthedocs.io/en/stable/reference/ImageTk.html)

## 🌟 Next steps

- Use PyInstaller to package and test separate Windows, macOS and Linux builds.
- Add a save dialog for choosing the output destination.
- Add a conversion preview before printing.
- Add a before-and-after comparison slider.
- Test with at least three different images and record improvements.

## 🔗 Related experiments

| Project | What I explored |
| --- | --- |
| [Encoding-Formats](https://github.com/Python-Swift15/Encoding-Formats) | Unicode, ASCII, Chinese characters and how text encodings represent characters as bytes. We chose ASCII for this converter after these experiments. |
| [OpenCV-Photos](https://github.com/Python-Swift15/OpenCV-Photos) | Pixels, BGR colour channels, greyscale conversion, edge detection and image processing. These experiments helped build the image-processing foundations. |

The current converter uses Pillow and Tkinter. The related projects document the experiments that informed it.

## 📜 License

Open source - Feel free to take inspiration!
