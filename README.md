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

## 🌟 Next steps

- Package a Windows executable so users can run it without installing Python separately.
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
