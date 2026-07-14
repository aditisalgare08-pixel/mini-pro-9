"""Cartoon Image Generator 3D - Flask Web Application.

Run:
    python app.py
Then open:
    http://127.0.0.1:5000
"""
from __future__ import annotations

from pathlib import Path
from uuid import uuid4
import os

from flask import Flask, jsonify, redirect, render_template, request, send_file, url_for
from werkzeug.utils import secure_filename

from processor import ALLOWED_STYLES, process_image
from database import add_record, delete_record, init_db, list_records, summary_stats

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
OUTPUT_DIR = BASE_DIR / "static" / "outputs"
ANALYTICS_DIR = BASE_DIR / "static" / "analytics"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "bmp"}

app = Flask(__name__)
app.config["SECRET_KEY"] = "cartoon-image-generator-3d-secret"
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

for directory in (UPLOAD_DIR, OUTPUT_DIR, ANALYTICS_DIR):
    directory.mkdir(parents=True, exist_ok=True)
init_db()


def is_allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def unique_filename(filename: str, prefix: str = "img") -> str:
    safe = secure_filename(filename)
    stem = Path(safe).stem[:40] or prefix
    ext = Path(safe).suffix.lower() or ".png"
    return f"{prefix}_{stem}_{uuid4().hex[:10]}{ext}"


def process_upload(file_storage, form_data):
    if not file_storage or file_storage.filename == "":
        raise ValueError("Please choose an image file.")
    if not is_allowed_file(file_storage.filename):
        raise ValueError("Only PNG, JPG, JPEG, WEBP, and BMP files are allowed.")

    input_name = unique_filename(file_storage.filename, "input")
    output_name = unique_filename(file_storage.filename, "cartoon")
    input_path = UPLOAD_DIR / input_name
    output_path = OUTPUT_DIR / output_name
    file_storage.save(input_path)

    style = form_data.get("style", "classic")
    strength = form_data.get("strength", 7)
    edge_strength = form_data.get("edge_strength", 7)
    colors = form_data.get("colors", 12)

    _saved, metrics = process_image(
        input_path=input_path,
        output_path=output_path,
        style=style,
        strength=strength,
        edge_strength=edge_strength,
        colors=colors,
    )
    record_id = add_record(
        original_name=file_storage.filename,
        input_file=input_name,
        output_file=output_name,
        metrics=metrics.to_dict(),
    )
    return {
        "id": record_id,
        "original_name": file_storage.filename,
        "input_url": url_for("static", filename=f"uploads/{input_name}"),
        "output_url": url_for("static", filename=f"outputs/{output_name}"),
        "download_url": url_for("download_output", filename=output_name),
        "metrics": metrics.to_dict(),
    }


@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    error = None
    if request.method == "POST":
        try:
            result = process_upload(request.files.get("image"), request.form)
        except Exception as exc:  # Friendly UI error
            error = str(exc)
    return render_template(
        "index.html",
        result=result,
        error=error,
        styles=ALLOWED_STYLES,
        records=list_records(6),
        stats=summary_stats(),
    )


@app.route("/api/process", methods=["POST"])
def api_process():
    try:
        result = process_upload(request.files.get("image"), request.form)
        return jsonify({"ok": True, "result": result})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/history")
def history():
    return render_template(
        "history.html",
        records=list_records(100),
        stats=summary_stats(),
        styles=ALLOWED_STYLES,
    )


@app.route("/download/<path:filename>")
def download_output(filename: str):
    safe = secure_filename(filename)
    path = OUTPUT_DIR / safe
    if not path.exists():
        return "File not found", 404
    return send_file(path, as_attachment=True)


@app.route("/delete/<int:record_id>", methods=["POST"])
def delete_history_item(record_id: int):
    delete_record(record_id)
    return redirect(url_for("history"))


@app.route("/export.csv")
def export_csv():
    try:
        import pandas as pd
    except ImportError:
        return "Pandas is not installed. Run: pip install pandas", 500

    records = list_records(10_000)
    csv_path = BASE_DIR / "data" / "cartoon_history_export.csv"
    df = pd.DataFrame(records)
    df.to_csv(csv_path, index=False)
    return send_file(csv_path, as_attachment=True)


@app.route("/analytics.png")
def analytics_png():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return "Matplotlib is not installed. Run: pip install matplotlib", 500

    records = list_records(10_000)
    if not records:
        return redirect(url_for("static", filename="img/no-data.svg"))

    style_counts = {}
    for row in records:
        style_counts[row["style"]] = style_counts.get(row["style"], 0) + 1

    labels = [ALLOWED_STYLES.get(k, k.title()) for k in style_counts.keys()]
    values = list(style_counts.values())
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(labels, values)
    ax.set_title("Cartoon Image Generator - Style Usage")
    ax.set_xlabel("Style")
    ax.set_ylabel("Generated Images")
    ax.tick_params(axis="x", rotation=25)
    fig.tight_layout()
    out = ANALYTICS_DIR / "style_usage.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return send_file(out, mimetype="image/png")


@app.route("/health")
def health():
    return jsonify({"status": "ok", "project": "Cartoon Image Generator 3D"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=True)
