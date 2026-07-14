# Cartoon Image Generator 3D

A complete Python project that converts normal images into cartoon-style images using OpenCV and NumPy. It includes a Flask web dashboard with 3D animated UI, SQLite history, Pandas CSV export, Matplotlib analytics, and an optional Tkinter desktop GUI.

## Features

- Image upload and cartoon generation
- 6 cartoon styles:
  - Classic Cartoon
  - Comic Book
  - Smooth 3D Toon
  - Pencil Sketch
  - Watercolor Toon
  - Poster Pop
- 3D animated modern web interface
- OpenCV + NumPy image processing
- SQLite database history
- Pandas CSV export
- Matplotlib analytics image
- Optional Tkinter desktop application
- VS Code friendly folder structure

## Tech Stack

- Python
- OpenCV
- NumPy
- Flask
- SQLite
- Pandas
- Matplotlib
- Tkinter
- HTML, CSS, JavaScript

## Folder Structure

```text
Cartoon_Image_Generator_3D/
├── app.py
├── processor.py
├── database.py
├── tk_gui.py
├── requirements.txt
├── run_web.bat
├── run_desktop.bat
├── templates/
├── static/
│   ├── css/
│   ├── js/
│   ├── uploads/
│   ├── outputs/
│   └── analytics/
├── data/
└── docs/
```

## How to Run in VS Code

1. Extract the ZIP.
2. Open the folder `Cartoon_Image_Generator_3D` in VS Code.
3. Open terminal in VS Code.
4. Run these commands:

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

5. Open this link in browser:

```text
http://127.0.0.1:5000
```

## One-click Windows Run

Double-click:

```text
run_web.bat
```

## Run Desktop GUI

```bash
python tk_gui.py
```

Or double-click:

```text
run_desktop.bat
```

## Project Modules

### 1. Image Upload Module
Accepts JPG, PNG, JPEG, WEBP, and BMP images.

### 2. Cartoon Processing Module
Uses OpenCV filters such as bilateral filtering, adaptive thresholding, color quantization, Canny edges, stylization, and sketch conversion.

### 3. Dashboard Module
A Flask web dashboard with 3D CSS animation, image preview, controls, and download option.

### 4. Database Module
SQLite stores generated image records and metrics.

### 5. Analytics Module
Matplotlib creates a style usage chart. Pandas exports history to CSV.

### 6. Desktop GUI Module
Tkinter GUI for offline use.

## Common Errors and Fixes

### Flask not found

```bash
pip install Flask
```

### cv2 not found

```bash
pip install opencv-python
```

### Pillow not found for desktop GUI

```bash
pip install Pillow
```

### Port already in use

Change this line in `app.py`:

```python
port = int(os.environ.get("PORT", "5000"))
```

Use another port like `5050`.

## Output

Processed images are saved in:

```text
static/outputs/
```

Uploaded images are saved in:

```text
static/uploads/
```

Database is saved in:

```text
data/cartoon_history.db
```
