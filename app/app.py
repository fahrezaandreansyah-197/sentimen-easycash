import base64
import io
import os
import random
import re
import tempfile
import threading
import time
import uuid

import pandas as pd
import torch
from flask import Flask, jsonify, render_template, request, send_file
from transformers import AutoModelForSequenceClassification, AutoTokenizer
from wordcloud import WordCloud

# ---------------------------------------------------------------- konfigurasi
BASE = os.path.dirname(os.path.abspath(__file__))
LOCAL_MODEL = os.path.join(BASE, "..", "model", "indobert_easycash")
SAMPLE_CSV = os.path.join(BASE, "..", "contoh", "contoh_ulasan.csv")
PREVIEW_LIMIT = 50

# Sumber model: variabel lingkungan MODEL_ID (id repo Hugging Face) bila ada,
# jika tidak, folder lokal model/indobert_easycash.
MODEL_SRC = os.environ.get("MODEL_ID") or (LOCAL_MODEL if os.path.isdir(LOCAL_MODEL) else "")
if not MODEL_SRC:
    raise SystemExit("Model tidak ditemukan. Taruh model di model/indobert_easycash/ "
                     "atau set variabel lingkungan MODEL_ID.")

MAX_ROWS = int(os.environ.get("MAX_ROWS", 1000))   # batas baris per upload
MAX_MB = int(os.environ.get("MAX_MB", 5))          # batas ukuran file (MB)
RESULT_DIR = os.path.join(tempfile.gettempdir(), "sentimen_hasil")
RESULT_TTL = 3600                                  # hasil dihapus otomatis setelah 1 jam
os.makedirs(RESULT_DIR, exist_ok=True)
TEXT_COLS = ("comment", "ulasan", "text", "review", "teks", "content")
LABELS = ["Negatif", "Positif"]     # urutan harus sama dengan saat training (0=neg, 1=pos)

STOPWORDS = set("""
yang dan di ke dari untuk ini itu dengan saya aku kamu kami kita tidak tak ga gak nggak tdk
kok nya sudah udah sdh juga atau pada dalam akan bisa jadi karena tapi tp yg dg sama lagi
aja saja banget bgt sangat sekali mau ada belum masih lebih oleh agar supaya dah kan lah deh
aplikasi apk app easycash eazycash easy cash
g gk kak ya d x sih nih mohon tolong rp rp100 trus
""".split())

# ---------------------------------------------------------------- model
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_MB * 1024 * 1024

tok = AutoTokenizer.from_pretrained(MODEL_SRC)
model = AutoModelForSequenceClassification.from_pretrained(MODEL_SRC).eval()
PRED_LOCK = threading.Lock()   # satu prediksi pada satu waktu (CPU terbatas)


def clean(t):
    """Pembersihan yang SAMA dengan saat training."""
    t = str(t).lower()
    t = re.sub(r"http\S+", " ", t)
    t = re.sub(r"(.)\1{2,}", r"\1\1", t)
    return re.sub(r"\s+", " ", t).strip()


def predict(texts, bs=32):
    """Mengembalikan list dict: label + probabilitas (0-1) tiap kelas."""
    texts = [clean(t) for t in texts]
    out = []
    for i in range(0, len(texts), bs):
        enc = tok(texts[i:i + bs], truncation=True, max_length=64,
                  padding=True, return_tensors="pt")
        with PRED_LOCK, torch.no_grad():
            prob = torch.softmax(model(**enc).logits, dim=-1).numpy()
        for p in prob:
            out.append({"label": LABELS[int(p.argmax())],
                        "neg": float(p[0]), "pos": float(p[1])})
    return out


# ---------------------------------------------------------------- helper
def err(msg, code=400):
    return jsonify(error=msg), code


def result_path(rid):
    """Path hasil milik satu unggahan. rid = token acak, bukan file bersama."""
    if not re.fullmatch(r"[0-9a-f]{32}", rid or ""):
        return None
    return os.path.join(RESULT_DIR, rid + ".csv")


def cleanup_results():
    now = time.time()
    for fn in os.listdir(RESULT_DIR):
        fp = os.path.join(RESULT_DIR, fn)
        try:
            if now - os.path.getmtime(fp) > RESULT_TTL:
                os.remove(fp)
        except OSError:
            pass


def read_upload(f):
    name = f.filename.lower()
    if name.endswith(".xlsx"):
        return pd.read_excel(f)
    raw = f.read()
    for enc in ("utf-8-sig", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    # tebak pemisah dari baris header: ; , atau tab (default koma)
    if not text.strip():
        return pd.DataFrame()
    header = text.lstrip().split("\n", 1)[0]
    sep = max([",", ";", "\t"], key=header.count) if any(s in header for s in ",;\t") else ","
    return pd.read_csv(io.StringIO(text), sep=sep)


def find_text_col(df):
    lower = {str(c).strip().lower(): c for c in df.columns}
    for n in TEXT_COLS:
        if n in lower:
            return lower[n]
    cands = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
    return cands[0] if len(cands) == 1 else None


def _wc_color(sentiment):
    """Fungsi pewarnaan WordCloud berkontras tinggi sesuai kelas sentimen."""
    palette = (
        ["#14532d", "#166534", "#15803d", "#16a34a", "#0f766e", "#047857"]
        if sentiment == "Positif"
        else ["#7f1d1d", "#991b1b", "#b91c1c", "#dc2626", "#be123c", "#9f1239"]
    )
    rng = random.Random(42)

    def _color(*args, **kwargs):
        return rng.choice(palette)

    return _color


def wordcloud_b64(texts, sentiment="Positif"):
    text = " ".join(texts).lower()
    if not text.strip():
        return None
    try:
        wc = WordCloud(
            width=800,
            height=400,
            background_color="white",
            stopwords=STOPWORDS,
            collocations=False,
            max_words=80,
            prefer_horizontal=0.85,
            random_state=42,
            color_func=_wc_color(sentiment),
        ).generate(text)
    except ValueError:
        return None
    buf = io.BytesIO()
    wc.to_image().save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


# ---------------------------------------------------------------- route
@app.get("/")
def index():
    return render_template(
        "index.html",
        max_mb=MAX_MB,
        max_rows=MAX_ROWS,
        has_sample=os.path.isfile(SAMPLE_CSV),
    )


@app.get("/sample")
def download_sample():
    if not os.path.isfile(SAMPLE_CSV):
        return err("File contoh tidak ditemukan.", 404)
    return send_file(SAMPLE_CSV, as_attachment=True,
                     download_name="contoh_ulasan.csv", mimetype="text/csv")


@app.post("/predict")
def predict_one():
    data = request.get_json(silent=True) or {}
    text = str(data.get("text") or "").strip()
    if not text:
        return err("Teks ulasan tidak boleh kosong.")
    r = predict([text])[0]
    pos = round(r["pos"] * 100, 1)
    neg = round(100.0 - pos, 1)
    return jsonify(label=r["label"], neg=neg, pos=pos)


@app.post("/batch")
def batch():
    f = request.files.get("file")
    if f is None or not f.filename:
        return err("Pilih file CSV atau Excel (.xlsx) terlebih dahulu.")
    if not f.filename.lower().endswith((".csv", ".xlsx")):
        return err("Format file tidak didukung. Gunakan .csv atau .xlsx.")

    try:
        df = read_upload(f)
    except pd.errors.EmptyDataError:
        return err("File kosong, tidak ada data untuk dianalisis.")
    except Exception:
        return err("File tidak dapat dibaca. Pastikan isinya CSV/Excel yang valid.")
    if df.empty:
        return err("File kosong, tidak ada data untuk dianalisis.")

    col = find_text_col(df)
    if col is None:
        return err("Kolom teks tidak ditemukan. Beri nama kolom ulasan: "
                   "comment, ulasan, text, atau review.")

    teks = df[col].astype("string")
    valid = teks.notna() & (teks.str.strip() != "")
    skipped = int((~valid).sum())
    df = df[valid].copy()
    if df.empty:
        return err(f"Kolom '{col}' kosong, tidak ada ulasan yang bisa dianalisis.")

    truncated = len(df) > MAX_ROWS
    df = df.head(MAX_ROWS).reset_index(drop=True)

    res = predict(df[col].astype(str).tolist())
    pos_pcts = [round(r["pos"] * 100, 1) for r in res]
    neg_pcts = [round(100.0 - p, 1) for p in pos_pcts]
    df["sentimen"] = [r["label"] for r in res]
    df["keyakinan_%"] = [max(p, n) for p, n in zip(pos_pcts, neg_pcts)]
    df["prob_positif_%"] = pos_pcts
    df["prob_negatif_%"] = neg_pcts
    # CSV gaya Excel Indonesia: pemisah titik koma, desimal koma
    cleanup_results()
    rid = uuid.uuid4().hex
    df.to_csv(result_path(rid), index=False, sep=";", decimal=",", encoding="utf-8-sig")

    pos = df[df.sentimen == "Positif"][col].astype(str).tolist()
    neg = df[df.sentimen == "Negatif"][col].astype(str).tolist()

    return jsonify(
        rid=rid, total=len(df), positif=len(pos), negatif=len(neg),
        avg_confidence=round(float(df["keyakinan_%"].mean()), 1),
        skipped=skipped, truncated=truncated, max_rows=MAX_ROWS,
        preview_limit=PREVIEW_LIMIT, column=str(col),
        preview=df[[col, "sentimen", "keyakinan_%"]].head(PREVIEW_LIMIT)
                  .rename(columns={col: "ulasan"}).to_dict("records"),
        wc_pos=wordcloud_b64(pos, "Positif"), wc_neg=wordcloud_b64(neg, "Negatif"))


def _hasil_atau_error():
    path = result_path(request.args.get("rid", ""))
    if path is None or not os.path.exists(path):
        return None, err("Hasil tidak ditemukan atau sudah kedaluwarsa. "
                         "Proses file Anda lagi.", 404)
    return path, None


@app.get("/download")
def download():
    path, e = _hasil_atau_error()
    if e:
        return e
    return send_file(path, as_attachment=True,
                     download_name="hasil_sentimen.csv", mimetype="text/csv")


@app.get("/download.xlsx")
def download_xlsx():
    path, e = _hasil_atau_error()
    if e:
        return e
    buf = io.BytesIO()
    pd.read_csv(path, sep=";", decimal=",", encoding="utf-8-sig").to_excel(buf, index=False)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name="hasil_sentimen.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@app.errorhandler(413)
def too_big(_):
    return err(f"Ukuran file terlalu besar (maksimal {MAX_MB} MB).", 413)


if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"),
            port=int(os.environ.get("PORT", 5000)), debug=False)