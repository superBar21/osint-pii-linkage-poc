# osint-pii-linkage-poc

> **Mini Research Study Group Foresty Lab 2026 — Akbar Fawwaz**

Proof-of-Concept (PoC) simulasi terisolasi untuk mengevaluasi korelasi *Personally Identifiable Information* (PII) lintas platform (*cross-platform identity linkage*) serta tingkat paparan doxxing (**Doxxing Exposure Score / DES**) pada berbagai tingkat praktik OPSEC menggunakan dataset sintetis.

> **Disclaimer Etika & Keamanan:** Seluruh data dalam repositori ini adalah **100% sintetis** (dibangkitkan secara deterministik dengan `SEED = 42`), menggunakan domain cadangan `.example.test` dan `.invalid`, serta berjalan pada jaringan Docker terisolasi (`internal: true`) tanpa akses internet atau scraping platform nyata. Proyek ini ditujukan murni untuk riset defensif dan edukasi kesadaran OPSEC.

---

## Ringkasan Arsitektur & Dataset

Simulasi ini memodelkan **4 platform tiruan (*mock platforms*)** yang masing-masing mengekspos endpoint `GET /api/profiles`:

| Platform | PII Publik yang Umumnya Terekspos |
| --- | --- |
| `microblog` | Kota domisili, tag minat, website (tergantung skenario OPSEC) |
| `forum` | Email kontak, kota, tag minat |
| `git_portfolio` | Nama lengkap, website, email, tag minat |
| `pro_profile` | Nama lengkap, afiliasi/instansi, kota, tag minat |

Dataset terdiri dari **140 akun sintetis**:
- **30 Persona** (masing-masing memiliki akun di keempat platform = 120 akun), dibagi ke dalam 3 skenario OPSEC:
  - `A_OPSEC_Buruk` (10 persona): *username* identik lintas platform, bio dan atribut konsisten.
  - `B_OPSEC_Sedang` (10 persona): variasi *username*, sebagian metadata & minat masih tumpang tindih.
  - `C_OPSEC_Ketat` (10 persona): *username* acak berbeda tiap platform, bio generik, dan minim korelasi atribut.
- **20 Akun Decoy** (`DECOY_001` – `DECOY_020`): akun pengalih untuk menguji tingkat *False Positive Rate* (FPR).

---

## Metode Evaluasi

Skrip [`evaluate_linkage.py`](evaluate_linkage.py) membandingkan dua metode pencocokan pasangan akun lintas platform:

1. **`exact_match`**: pencocokan persis berdasarkan *username* (`case-insensitive`).
2. **`multi_attribute`**: skor gabungan berbobot dari tiga sinyal kemiripan:
   $$S_{\text{total}} = w_{\text{user}} \cdot \text{JaroWinkler}(\text{username}) + w_{\text{bio}} \cdot \text{Cosine}_{\text{TF-IDF}}(\text{bio}) + w_{\text{token}} \cdot \text{Jaccard}(\text{tokens})$$
   - Default bobot: `--weights 0.4 0.3 0.3`
   - Default ambang batas: `--threshold 0.55`

### Metrik
- **Precision, Recall, F1-Score, FPR** per skenario OPSEC dan agregat (`OVERALL`).
- **Doxxing Exposure Score (DES %)**: persentase PII kritis (`full_name`, `city`, `affiliation`, `contact_email`) yang berhasil direkonstruksi melalui penelusuran graf (BFS) dimulai dari akun *seed* `microblog` tiap persona.

---

## Struktur Proyek

```text
osint-pii-linkage-poc/
├── data/                    # Dataset sintetis (4 platform + ground_truth.json)
├── generate_dataset.py      # Generator dataset sintetis deterministik (SEED=42)
├── mock_server.py           # HTTP server sederhana untuk menyajikan /api/profiles
├── evaluate_linkage.py      # Engine evaluasi linkage & kalkulasi DES
├── Dockerfile               # Image Python 3.11-slim untuk simulasi
├── docker-compose.yml       # Orkestrasi 4 mock platform + evaluator di jaringan internal
└── requirements.txt         # Dependensi Python (rapidfuzz, scikit-learn)
```

---

## Cara Menjalankan

### Opsi 1: Mode Docker (Terisolasi)
Menjalankan 4 *mock server* dan container `evaluator` di dalam bridge network terisolasi (`osint_isolated_net`, `internal: true`):

```bash
docker compose up --build --abort-on-container-exit
```

### Opsi 2: Mode Lokal (Python 3.11+)

```bash
# 1. Install dependensi
pip install -r requirements.txt

# 2. (Opsional) Generate ulang dataset sintetis
python generate_dataset.py

# 3. Jalankan evaluasi
python evaluate_linkage.py --mode local --threshold 0.55 --weights 0.4 0.3 0.3
```

### Output
Hasil evaluasi tersimpan otomatis di folder `./results/`:
- `results/evaluation_summary.csv` — ringkasan metrik (TP, FP, FN, TN, Precision, Recall, F1, FPR, DES).
- `results/matched_examples.json` — contoh kasus pasangan akun yang lolos dari *exact match* namun terdeteksi oleh *multi-attribute linkage*.

---

## Author

**Akbar Fawwaz**  
Mini Research Study Group — Foresty Lab 2026
