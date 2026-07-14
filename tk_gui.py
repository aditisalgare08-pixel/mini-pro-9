"""Optional Tkinter desktop GUI for Cartoon Image Generator 3D.

Run:
    python tk_gui.py
"""
from __future__ import annotations

from pathlib import Path
from uuid import uuid4
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from processor import ALLOWED_STYLES, process_image
from database import add_record, init_db

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "static" / "outputs"
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


class CartoonDesktopApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Cartoon Image Generator 3D - Desktop")
        self.geometry("1050x680")
        self.minsize(900, 620)
        self.configure(bg="#0b1020")
        self.input_path: Path | None = None
        self.output_path: Path | None = None
        self.preview_original = None
        self.preview_output = None
        init_db()
        self.create_widgets()

    def create_widgets(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TButton", padding=10, font=("Segoe UI", 11, "bold"))
        style.configure("TLabel", background="#0b1020", foreground="#f8fbff", font=("Segoe UI", 11))
        style.configure("TCombobox", padding=8)

        header = tk.Frame(self, bg="#0b1020")
        header.pack(fill="x", padx=24, pady=(22, 10))
        tk.Label(header, text="Cartoon Image Generator 3D", fg="#ffffff", bg="#0b1020", font=("Segoe UI", 26, "bold")).pack(anchor="w")
        tk.Label(header, text="Python + OpenCV + NumPy + Tkinter desktop mode", fg="#aeb9ce", bg="#0b1020", font=("Segoe UI", 12)).pack(anchor="w")

        main = tk.Frame(self, bg="#0b1020")
        main.pack(fill="both", expand=True, padx=24, pady=12)

        controls = tk.Frame(main, bg="#151a31", bd=0, highlightthickness=1, highlightbackground="#2b3150")
        controls.pack(side="left", fill="y", padx=(0, 16), ipadx=18, ipady=18)

        ttk.Button(controls, text="Choose Image", command=self.choose_image).pack(fill="x", pady=(8, 16), padx=14)

        ttk.Label(controls, text="Cartoon Style").pack(anchor="w", padx=14)
        self.style_var = tk.StringVar(value="classic")
        style_combo = ttk.Combobox(controls, textvariable=self.style_var, state="readonly", values=list(ALLOWED_STYLES.keys()))
        style_combo.pack(fill="x", pady=(6, 14), padx=14)

        self.strength_var = tk.IntVar(value=7)
        self.edge_var = tk.IntVar(value=7)
        self.colors_var = tk.IntVar(value=12)
        self.add_slider(controls, "Cartoon Strength", self.strength_var, 1, 10)
        self.add_slider(controls, "Edge Strength", self.edge_var, 3, 15)
        self.add_slider(controls, "Color Levels", self.colors_var, 4, 32)

        ttk.Button(controls, text="Generate Cartoon", command=self.generate).pack(fill="x", pady=18, padx=14)
        ttk.Button(controls, text="Save Output As", command=self.save_as).pack(fill="x", padx=14)

        self.status = tk.Label(controls, text="Ready", fg="#5dffb3", bg="#151a31", wraplength=250, justify="left")
        self.status.pack(fill="x", pady=18, padx=14)

        preview = tk.Frame(main, bg="#0b1020")
        preview.pack(side="left", fill="both", expand=True)
        self.original_label = self.image_box(preview, "Original Preview")
        self.output_label = self.image_box(preview, "Cartoon Output")

    def add_slider(self, parent, title: str, var: tk.IntVar, low: int, high: int) -> None:
        ttk.Label(parent, text=title).pack(anchor="w", padx=14)
        row = tk.Frame(parent, bg="#151a31")
        row.pack(fill="x", padx=14, pady=(4, 14))
        scale = ttk.Scale(row, from_=low, to=high, orient="horizontal", command=lambda val: var.set(round(float(val))))
        scale.set(var.get())
        scale.pack(side="left", fill="x", expand=True)
        tk.Label(row, textvariable=var, fg="#00d4ff", bg="#151a31", width=4).pack(side="left")

    def image_box(self, parent, title: str) -> tk.Label:
        frame = tk.Frame(parent, bg="#151a31", highlightthickness=1, highlightbackground="#2b3150")
        frame.pack(side="left", fill="both", expand=True, padx=8)
        tk.Label(frame, text=title, fg="#ffffff", bg="#151a31", font=("Segoe UI", 15, "bold")).pack(pady=12)
        label = tk.Label(frame, text="No image", fg="#aeb9ce", bg="#090d1b")
        label.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        return label

    def choose_image(self) -> None:
        path = filedialog.askopenfilename(
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp"), ("All files", "*.*")]
        )
        if path:
            self.input_path = Path(path)
            self.show_image(self.input_path, self.original_label, "original")
            self.status.config(text=f"Selected: {self.input_path.name}", fg="#5dffb3")

    def show_image(self, path: Path, label: tk.Label, target: str) -> None:
        image = Image.open(path).convert("RGB")
        image.thumbnail((420, 460))
        photo = ImageTk.PhotoImage(image)
        label.config(image=photo, text="")
        if target == "original":
            self.preview_original = photo
        else:
            self.preview_output = photo

    def generate(self) -> None:
        if not self.input_path:
            messagebox.showwarning("Image required", "Please choose an image first.")
            return
        try:
            copied_input = UPLOAD_DIR / f"desktop_input_{uuid4().hex[:10]}{self.input_path.suffix.lower()}"
            copied_input.write_bytes(self.input_path.read_bytes())
            out = OUTPUT_DIR / f"desktop_cartoon_{uuid4().hex[:10]}.png"
            _saved, metrics = process_image(
                copied_input,
                out,
                style=self.style_var.get(),
                strength=self.strength_var.get(),
                edge_strength=self.edge_var.get(),
                colors=self.colors_var.get(),
            )
            self.output_path = out
            add_record(self.input_path.name, copied_input.name, out.name, metrics.to_dict())
            self.show_image(out, self.output_label, "output")
            self.status.config(text=f"Done in {metrics.processing_ms} ms · Saved to history", fg="#5dffb3")
        except Exception as exc:
            self.status.config(text=str(exc), fg="#ff6b8b")
            messagebox.showerror("Processing failed", str(exc))

    def save_as(self) -> None:
        if not self.output_path or not self.output_path.exists():
            messagebox.showwarning("No output", "Generate a cartoon image first.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")])
        if path:
            Path(path).write_bytes(self.output_path.read_bytes())
            self.status.config(text=f"Saved as {Path(path).name}", fg="#5dffb3")


if __name__ == "__main__":
    app = CartoonDesktopApp()
    app.mainloop()
