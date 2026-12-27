# 🖼️ Python Image → ASCII

**Turn your images into coloured text art.** 🎨🐍

A Duke of Edinburgh Bronze Skills project that converts user-selected images into coloured 2D ASCII art.

🚧 **Work in progress.** The current Python version is an early working prototype.

## ✨ Features

- 📂 Choose images with the native file picker, with JPG, PNG, BMP, GIF, WebP and TIFF support.
- 🎛️ Adjust detail from 40 to 240 characters across.
- 🔤 Map greyscale brightness values from 0–255 to a ramp of 20 ASCII characters.
- 🎨 Preserve image colours in previews, exports and TrueColor RGB terminal output.
- ✍️ Toggle bold, italic, underline and strikethrough, or apply styles by brightness.
- 🌗 Choose a light or dark background and invert the brightness mapping.
- ↔️ Compare the original and ASCII result with a draggable divider or slider before exporting.
- 💾 Choose a filename and folder when exporting PNG, JPEG, plain text or ANSI files.
- 📐 Scale PNG and JPEG exports from 10% to 400%, with exact pixel dimensions and a locked aspect ratio.
- 🗂️ Automatically keep completed previews in a searchable conversion library across restarts.
- 🧵 Generate previews and write files in the background while the interface remains responsive.

The current version uses Pillow for image processing and Tkinter for its interface. Earlier experiments used OpenCV.

## 📦 Development prerelease

Working snapshots are published as **prereleases** while the project is being developed.

[View prereleases and download the working code](https://github.com/Python-Swift15/Image-ASCII/releases/tag/v0.3.0-alpha.1)

Native app packages are built with PyInstaller on separate GitHub Actions runners. The release is published only after all target builds and automated smoke tests pass.

| Computer | Download |
| --- | --- |
| Apple Silicon Mac (M-series) | `macos-arm64.dmg` |
| Intel Mac | `macos-x86_64.dmg` |
| Windows x64 | `windows-x86_64.exe` |
| Linux x64 | `linux-x86_64.tar.gz` |

For a Mac, open the disk image and drag **ImageASCIIStudio** to **Applications**. On Windows, open the executable. On Linux, extract the archive and run the executable in a desktop session. These packages include Python and the required modules.

These are development packages. Mac apps are ad-hoc signed and are not Apple Developer ID signed or notarized. Windows builds are unsigned, so security prompts may appear. Keep system-wide security protections enabled. Linux packages target glibc-based systems compatible with Ubuntu 22.04 or newer; they are not universal Linux binaries.

The release also includes the Python source, a source ZIP, build validation reports and SHA-256 checksums. To run the source yourself, follow the steps below.

## ⚙️ Run

The Python source requires Python 3.9+, Tkinter and Pillow 9.2–13.x, plus a desktop session. Packaged apps do not require a separate Python installation.

```bash
python3 -m pip install -r requirements.txt
python3 "PY3imageascii.py"
```

Choose an image, adjust the controls and click **Generate preview**. Drag the comparison divider or move the slider to compare the original with the ASCII result. Choose an output format and click **Save as** to select a filename and folder.

To use **Print to terminal**, launch the app from a terminal. Terminal colour and text styling depend on terminal support.

On Windows, use `py` in place of `python3` if needed. Tkinter is included with many Python installations. Linux systems may require the `python3-tk` system package.

## 💾 Saving and your conversion library

Every successful conversion is automatically saved to the app's local library. Search and reopen previous conversions with their original image, ASCII artwork and settings, even if the source image has moved or been deleted.

Use **Save as** to export a separate copy to a folder of your choice.

| Format | Contents |
| --- | --- |
| PNG | Lossless image of the ASCII artwork |
| JPEG | Image of the ASCII artwork |
| Plain text (`.txt`) | ASCII characters saved as UTF-8 text |
| ANSI (`.ans`) | Text with RGB colour and styling escape sequences for compatible terminals |

Image exports contain the full ASCII artwork. The comparison divider is part of the preview. If conversion settings change, generate a fresh preview before exporting.

Use **Image size** to enter a scale from **10% to 400%**. The pixel dimensions update beside the control. This resizes the rendered image while preserving its aspect ratio and character count; use **Detail** to change the number of characters. Image sizing does not affect TXT or ANSI output. The app limits exports to 40 megapixels and a maximum edge of 16,384 pixels to avoid excessive memory use.

If the chosen filename exists, the native save dialog may ask whether to replace it. Choose a different filename to keep both versions. Automatic variant naming is planned for a future lesson.

### 🗂️ Where the app library lives

| System | Default location |
| --- | --- |
| macOS | `~/Library/Application Support/ImageASCIIStudio/conversions` |
| Windows | `%LOCALAPPDATA%\ImageASCIIStudio\conversions` |
| Linux | `~/.local/share/ImageASCIIStudio/conversions`, or the configured `XDG_DATA_HOME` |

Each local snapshot stores the original image, rendered artwork, text output and settings.

## 📝 Progress

| Session | Work completed |
| --- | --- |
| 15 November 2026 | Chose the project and defined the goal of creating 2D ASCII art. |
| Following session | Used OpenCV to explore greyscale pixels and brightness-to-character mapping. Tested different character ramps and researched text encodings, including Unicode and Chinese characters. Built a separate encoding showroom and chose ASCII for the converter. |
| 29 November 2026 | Built the working converter with RGB terminal colours, text styling toggles, output width controls and file selection. Tested a coloured image and generated terminal output. |
| 6 December 2026 | Researched executable packaging with PyInstaller, separate Windows/macOS/Linux builds, a save-location dialog and a before-and-after slider preview. Planned the tools and implementation approach. |
| 13 December 2026 | Added the before-and-after slider preview, save-location selection, PNG/JPEG/TXT/ANSI exports, a redesigned Tkinter interface and a persistent searchable conversion library. Validated conversion, export and library behaviour on Linux. |
| 27 December 2026 | Polished the interface, added independent image export scaling with live dimensions, and set up native Mac, Windows and Linux packaging with automated tests. |

## 🔬 Research — 6 December 2026

**Research and planning session.** These notes record the plan from 6 December. The preview and saving features were implemented on 13 December. Native executable packaging was added on 27 December with separate builds for each operating system and Mac CPU architecture.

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

- Test the downloaded apps on personal Mac, Windows and Linux computers.
- Add drag-and-drop image loading in a future lesson.
- Add more character styles and character ramps.
- Suggest unique filenames automatically so multiple variants, including several TXT exports, can be saved side by side.
- Explore signing and notarization for easier distribution.

## 🛠️ Building the desktop apps

PyInstaller builds on the target operating system; it does not turn one build into a universal cross-platform executable. The GitHub Actions workflow uses Python 3.12 and separate Linux, Windows, Apple Silicon Mac and Intel Mac runners.

```bash
python -m pip install -r requirements-build.txt
python -m unittest discover -s tests -v
python scripts/build.py --label YOUR-PLATFORM-AND-CPU
```

Use the matching label, such as `macos-arm64`, `macos-x86_64`, `windows-x86_64` or `linux-x86_64`. A desktop display is needed for the bundled app's smoke test; Linux CI uses Xvfb. macOS packaging also uses the system `hdiutil` tool to make and verify a DMG.

The build script runs the packaged app's conversion, export, library and GUI checks before creating the download. Release assets and validation reports are created in `release-assets/` and `validation/`. CI publishes only when all four builds pass.

## 🔗 Related experiments

| Project | What I explored |
| --- | --- |
| [Encoding-Formats](https://github.com/Python-Swift15/Encoding-Formats) | Unicode, ASCII, Chinese characters and how text encodings represent characters as bytes. We chose ASCII for this converter after these experiments. |
| [OpenCV-Photos](https://github.com/Python-Swift15/OpenCV-Photos) | Pixels, BGR colour channels, greyscale conversion, edge detection and image processing. These experiments helped build the image-processing foundations. |

The current converter uses Pillow and Tkinter. The related projects document the experiments that informed it.

## ✅ Validation — 13 December 2026

Checked conversion and text styles, all four export formats, cancelling the save dialog, preview slider endpoints and dragging, library search and persistence after restart. Also checked reopening a conversion after deleting its source image, concurrent library writes and recovery from failed saves. Desktop checks used Linux; macOS and Windows desktop testing is still planned.

## ✅ Validation — 27 December 2026

Added regression tests for half-size and double-size PNG/JPEG exports, unchanged TXT/ANSI output, invalid scale values, export size limits and preserving an existing file after a failed write. Native builds run the bundled application's temporary-library round trip, all export formats, image sizing and Tk comparison-slider checks on each build runner. Automated build checks do not replace testing the downloaded apps on personal devices.

## 📜 License

Open source - Feel free to take inspiration!

