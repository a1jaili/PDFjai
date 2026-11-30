# PDFJai 1.0.0 — installable edition

PDFJai is a free, local-first Windows desktop PDF application. No account, cloud storage, server, subscription, ads, telemetry or document uploads. This is a development preview, not an audited or fully compatible Acrobat replacement.

## New in 1.0.0 — Windows installer
Install Inno Setup (6.3 or later) from https://jrsoftware.org/isdl.php on the build PC. For personal testing, no paid installer tooling is needed; Inno Setup requests commercial users purchase a license. Review its terms before commercial distribution.

Double-click `build_installer.bat`. It rebuilds the portable executable, runs the automated tests, then compiles `PDFJai.iss`. The output is `installer\PDFJai-Setup.exe`. Share that one installer with testers; they do not need Python or Inno Setup. You can also keep `dist\PDFJai.exe` as the portable build. Both are unsigned. The actual Windows builds have not been compiled in the Linux development environment.

Setup installs for the current user under `%LOCALAPPDATA%\Programs\PDFJai` by default, without requiring administrator permissions. It creates a Start menu entry, optional desktop shortcut, an Installed apps entry and uninstaller. It registers PDFJai as a candidate PDF reader and installs the full branded document icon. Windows requires the user to choose their default PDF app; setup does not force it. Both icons retain the 0.9.3 ribbon artwork. Copyright is kept in file metadata, the installed notices, and the About window; there is no separate copyright or license page in the installer. Uninstall removes installed files and the app's registration but preserves local workspace history and personal PDFs. If you have pinned an older portable version, unpin it and pin the installed app instead.

## Update from earlier versions
1. Close PDFJai. Extract this archive into a new folder, or replace all source files in your existing folder. Keep your own PDFs separate.
2. Double-click `run_windows.bat`. If you already installed Python 3.12, you do not need to reinstall it. The first run after upgrading from versions before 0.5 may download an added drag-and-drop dependency. Later runs skip dependency installation when the required versions are present.
3. If you previously used the standalone EXE, rebuild with `build_windows.bat`, then use the new `dist\PDFJai.exe` (single executable). Re-register Windows Open with if the application path changed.

## Run on Windows 10/11 (64-bit)
Install 64-bit Python 3.12 with Tcl/Tk and Python Launcher from python.org if not already installed. Extract the ZIP. Double-click `run_windows.bat`. Internet access is needed only to install dependencies or build tooling; the app works offline after setup. No hosting required.

## New in 0.9.3
- Both the executable/window icon and the PDF association now use the same approved red ribbon document artwork, including the PDFJai wordmark. Every frame is rendered from the original high-resolution source. The 256 px image is first in the ICO directory; 16 native sizes use 32-bit DIB and transparency masks. Small taskbar icons cannot make six letters fully readable at 16–24 px.
- The persistent association icon is now PDFJaiDocument-v3.ico. Registration updates the document ProgID, the standard and current executable basename, and the registered application icon. It does not override the protected Windows UserChoice.
- Rebuild the EXE, unpin/close older copies, register Open with again, and select PDFJai as the default for .pdf in Windows Settings. If needed restart Explorer or sign out and back in. Windows may still show cached icons or PDF thumbnails. Windows runtime and shell behavior remain unverified.

## New in 0.9.2
- Both the PDFJai.Document and Applications\PDFJai.exe associations now use the original ribbon document icon. The executable and taskbar keep the solid red icon. A new persistent icon filename helps refresh Explorer caches.
- Register Windows Open with again after rebuilding, then select PDFJai in Windows Default apps for .pdf. If necessary restart Explorer. The EXE itself intentionally retains the solid red icon. Windows shell rendering remains unverified.

## New in 0.9.1
- Centered, minimal About window with creator attribution and a discreet Legal information link. Open-source notices remain accessible under Legal information and bundled with the EXE. No changes to PDF tools or icon resources.

## New in 0.9
- Separate solid red application/taskbar icon with a bold white ribbon, no tiny text; 16 exact pixel sizes in standard 32-bit ICO DIB format. The original PDF document icon is unchanged.
- Windows uses native WM_SETICON on the real top-level window, selecting small and large icons with the current monitor DPI. The executable embeds the new application icon.
- Register Windows Open with again after rebuilding: the original document icon is stored persistently in LocalAppData, outside the one-file EXE temporary directory. Unpin the old taskbar shortcut and pin the new EXE from a permanent folder. Windows may cache old file icons; restart Explorer or sign out if necessary. Native Windows taskbar rendering requires testing on Windows.

## New in 0.8

- Creator credit: Aljaili Abdulqadir Siddiq, in a discreet bottom-right footer and Windows executable version properties. Click it or the bottom-left About & copyright box to read attribution and third-party notices. The notice is not a Windows digital signature.
- Taskbar icon uses the native multi-resolution ICO on Windows rather than a scaled 34px header image. Small sizes are simplified versions of the approved red ribbon, and the full wordmark remains in large sizes. A stable Windows AppUserModelID is set at startup.
- Rebuild the EXE and close/unpin old instances before launching the new executable. Re-register Open with if the path changed, and pin the new app if desired. If Windows still displays an old icon, restart Explorer or sign out. Native taskbar behavior and EXE compilation still require Windows testing.
- See COPYRIGHT.txt and THIRD_PARTY_NOTICES.txt for redistribution information.

## New in 0.7

- Red branding throughout the light and dark workspace, including the primary actions and selected tabs.
- New ribbon-style PDFJai icon embedded in the Windows executable and used by the registered PDF file type.
- Compact document tabs with close buttons, a pinned Home tab, truncated long names with full path tooltips, and overflow navigation. Closing an unsaved document prompts before discarding.
- Build the new EXE with `build_windows.bat`, keep it in a permanent folder, then run Settings → Register Windows Open with again. Select PDFJai as the default for `.pdf` in Windows Settings if desired. Explorer may cache the old icon; restarting Explorer or signing out and back in can help. Windows thumbnails can replace file-type icons in some views.
- Windows packaging and shell registration still need testing on Windows.

## New in 0.6
- Redesigned compact toolbar: distinct up/down page buttons, fit controls, zoom icons, active annotation tools and hover labels.
- Previous/next page buttons disable at document boundaries. Page jumps reuse the existing layout rather than rebuilding all pages.
- Pixel-based wheel/trackpad scrolling, faster non-starving visible-page refresh, arrow/Page Up/Page Down/Home/End keyboard navigation and Shift+wheel horizontal scrolling.
- Scroll-mode button displays the current viewing mode; fit-page mode allows moving between pages with the wheel.
- One-click **single EXE** Windows packaging with app icon and version information. Python is needed on the build PC only, not by users of the resulting executable.
- 22 automated tests passed in the Linux desktop environment; Windows executable compilation and printer output have not been verified here.

## Features introduced in 0.5
- **Home**: Recent documents, favorites, recent-file search, local folders, add/remove favorite folders, blank A4 creation, quick actions and an All tools page. Switch between the Home tab and open documents. Settings includes light/dark mode, clearing recent history, and Windows Open with registration.
- **Viewer**: original graphical toolbar icons, continuous vertical scrolling by default (Fit width), a Scroll mode switch, and Fit page for a single full page. Render visible pages at their actual requested resolution; off-screen bitmaps are evicted. Zoom and window resize preserve the approximate position. Page thumbnails highlight the current page. Enter any page number, including beyond the first 200 thumbnails.
- **Reading**: current page is remembered when switching documents, going Home, closing a tab or quitting. Use Select (or click and drag without another tool selected) to select a rectangular area of searchable text and Ctrl+C to copy it. This is area-based text extraction, not word-by-word selection across pages. Scanned pages still require OCR (not implemented).
- **Annotations**: pen, highlight, eraser, underline, strike-through (Shapes), lines, rectangles, ellipses, free text and sticky notes. Select an annotation tool to reveal its color and width options. Draw directly in the document; changes are stored as PDF annotations and saved with the PDF copy. No pressure sensitivity. Eraser removes annotations only, not original document content. Undo/redo supports up to 8 in-memory edits.
- **Print inside PDFJai**: printer selector, preview, custom page range, copies, paper size, orientation, color/grayscale, 1/2/4 pages per sheet, duplex choice (driver-dependent), fit/actual size, annotations and Print to PDF (when installed). Multiple pages per sheet automatically fit to their cells. Actual-size output can clip. Grayscale transforms rendered content; it does not guarantee monochrome toner usage. Driver controls final printable dimensions and paper support. Preview uses approximate margins. Output is rasterized at up to about 300 DPI. Windows drivers, physical output and duplex behavior are unverified on the development host.
- **Drag and drop**: optional runtime TkDnD integration is included in requirements and the Windows build script. Drop PDF files on the home list or viewer. It is not tested with a real Windows Explorer drag in this environment; the app can still open PDFs without TkDnD.

## Existing tools
Open multiple PDFs, search text, export current page PNG or all text, rotate/delete/insert pages, extract or reorder pages with a range such as `3,1-2,5`, merge PDFs in explicit order, create a PDF from images, lossless compression, AES-256 password-protected copies, and Save as. The application intentionally protects open original files from overwrite; choose a new output filename.

## Windows Explorer integration
Settings > Register Windows Open with (or Tools menu > Register Windows Open with). Confirm. Right-click a PDF > Open with > PDFJai (or Choose another app). The standalone build is recommended; you can also browse directly to PDFJai.exe. Registration does not change your default PDF app. To set it, use Windows Settings > Apps > Default apps > .pdf. Keep the registered files in a stable folder. Native registry behavior remains untested on Windows.

## Shortcuts
Ctrl+O open; Ctrl+P print; Ctrl+S save copy; Ctrl+F find; Ctrl+W close tab; Ctrl+Z undo; Ctrl+Y redo; Ctrl+C copy selected document text; Ctrl+mouse wheel zoom around pointer; Ctrl+0 fit width; Ctrl+1 actual-size view; Ctrl+plus/minus zoom; Esc leave annotation mode. Scroll mode toggles continuous/single-page viewing; Fit page always uses single-page viewing.

## Local privacy
Workspace settings (recent paths, last opened time, last page, favorites, folders and theme) live in `%LOCALAPPDATA%\PDFJai\workspace.json` on Windows, or `~/.local/share/PDFJai/workspace.json` on Linux. No PDF content or password is stored there. This history is not encrypted; clear it from Settings if using a shared computer. PDF content is held in process memory while open. All documents and annotation edits stay local.

## Build and distribution
Double-click `build_windows.bat` to install build dependencies, run tests, and create `dist\PDFJai.exe`. It is a single-file PyInstaller build; it unpacks its runtime temporarily when launched. Keep the license notices with any redistribution. Test on Windows before sharing. Builds are unsigned; do not disable antivirus. The included GitHub Actions workflow can also build on Windows. This ZIP is source code, not an already compiled EXE.

## Tests and known limitations
18 automated tests passed in a Linux desktop environment, including PDF processing, A4/zoom, annotation appearance, later-page annotation and undo, continuous scroll cache, home/recent/favorites/position restoration, text area selection, print preview and mocked printer dispatch. No physical Windows printer, actual Explorer drag-and-drop, native file association or Windows executable compilation was tested. The TkDnD package was unavailable in the isolated development environment; the normal Tk fallback was tested. No existing-text editing, true form filling, signatures, OCR, Office conversion, secure redaction or bookmarks are included yet. A tools page contains only available operations, not placeholder buttons. Large PDFs may be slow to load or edit; rendering is memory-capped at 8192px per side / 24 million pixels per active page and 32 million cached pixels. Search and PDF rewrites run on the UI thread. Use copies for important documents; edits may invalidate digital signatures and merging/extraction may lose document-level data. Encrypted originals are decrypted in memory; password-protected saves use AES-256 but may change original permissions. Exports to images/text are unencrypted. Do not open untrusted PDFs until the rendering stack is reviewed and maintained.

## Developer commands
`python -m pip install -r requirements.txt`; `python app.py`; `python -m unittest -v`. Desktop tests require a display; on Linux use `xvfb-run -a python -m unittest -v`. Set PDFJAI_STATE_FILE to a temporary path for test state isolation.

## Licensing
See THIRD_PARTY_NOTICES.txt and dependency licenses. PDFJai uses pypdf, PDFium/pypdfium2, Pillow, cryptography, Python/Tk and tkinterdnd2/TkDnD. The original notices from 0.4 are retained; before redistributing, include the actual installed dependency licenses (including TkDnD and PyInstaller's exception). No trademark clearance is implied. Icons in the toolbar are drawn by the app from original line shapes.
