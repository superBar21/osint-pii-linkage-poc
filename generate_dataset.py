import json
import os
import random
from itertools import product

SEED = 42
PLATFORMS = ["microblog", "forum", "git_portfolio", "pro_profile"]

FIRST_NAMES = [
    "Raka", "Nadia", "Bagas", "Aulia", "Dimas", "Salsa", "Fajar", "Putri",
    "Reza", "Intan", "Ilham", "Zahra", "Hendra", "Laras", "Kevin", "Tiara",
    "Bayu", "Citra", "Rafi", "Mela"
]
LAST_NAMES = [
    "Pratama", "Wijaya", "Santoso", "Saputra", "Lestari", "Hidayat", "Permata",
    "Nugroho", "Ramadhan", "Kusuma", "Maulana", "Puspita", "Setiawan", "Utami",
    "Fauzan", "Anindya", "Kurniawan", "Maharani", "Wibowo", "Cahyani"
]
CITIES = [
    ("Bandung", "bdg"), ("Jakarta", "jkt"), ("Surabaya", "sby"),
    ("Yogyakarta", "jogja"), ("Semarang", "smg"), ("Malang", "mlg"),
    ("Depok", "dpk"), ("Bekasi", "bks")
]
HOBBIES = [
    ("keamanan siber & CTF", ["cybersec", "ctf"]),
    ("fotografi jalanan & kopi manual brew", ["streetphoto", "kopi"]),
    ("pengembangan backend Python & Linux", ["python", "linux"]),
    ("desain UI/UX dan tipografi minimalis", ["uiux", "design"]),
    ("otomasi IoT dan robotika hobi", ["iot", "robotics"]),
    ("analisis data publik dan visualisasi", ["dataviz", "analytics"]),
    ("lari jarak jauh dan bersepeda akhir pekan", ["running", "cycling"]),
    ("musik indie dan produksi audio rumahan", ["indiemusic", "audio"])
]
AFFILIATIONS = [
    "PT Nusantara Digital Sintetis", "Studio Kode Merah Putih",
    "Institut Teknologi Fiktif Barat", "Lab Rekayasa Sistem Dummy",
    "Koperasi Inovasi Awan Lokal", "PT Siber Aman Sentosa",
    "Universitas Simulasi Nusantara", "CV Cipta Data Mandiri"
]
RANDOM_HANDLES = [
    "silent_orbit", "kopi_tubruk", "neon_kestrel", "bayangan_senja",
    "pixel_nomad", "kaktus_kering", "angin_utara", "delta_cipher",
    "awan_kelabu", "jamur_hutan", "kertas_kosong", "bintang_redup",
    "gelombang_pantai", "lampu_lorong", "serigala_kota", "daun_gugur",
    "teka_teki", "suara_hujan", "kotak_hitam", "jejak_pasir"
]


def make_username_variants(first, last, city_code, num, scenario, rng):
    f, l = first.lower(), last.lower()
    base = f"{f}_{l}"

    if scenario == "A_OPSEC_Buruk":
        return {p: base for p in PLATFORMS}

    if scenario == "B_OPSEC_Sedang":
        return {
            "microblog": f"{f}_{l}{num}",
            "forum": f"{f}{l[:4]}_{city_code}",
            "git_portfolio": f"{f}.{l}",
            "pro_profile": f"{f[0]}{l}_{num}"
        }

    picked = rng.sample(RANDOM_HANDLES, 4)
    return {
        p: f"{picked[i]}{rng.randint(10, 999)}"
        for i, p in enumerate(PLATFORMS)
    }


def make_bio(platform, hobby_text, city, affiliation, scenario, rng):
    if scenario == "A_OPSEC_Buruk":
        templates = {
            "microblog": f"Berbasis di {city}. Fokus pada {hobby_text}. Aktif di {affiliation}.",
            "forum": f"Anggota komunitas {hobby_text} dari {city}. Bekerja di {affiliation}.",
            "git_portfolio": f"Repositori proyek {hobby_text} | {city} | {affiliation}.",
            "pro_profile": f"Profesional di {affiliation}, berdomisili di {city}. Minat: {hobby_text}."
        }
        return templates[platform]

    if scenario == "B_OPSEC_Sedang":
        templates = {
            "microblog": f"Catatan harian seputar {hobby_text}. Domisili {city}.",
            "forum": f"Suka diskusi topik {hobby_text}, sering nongkrong di {city}.",
            "git_portfolio": f"Eksperimen kecil bidang {hobby_text} dari {city}.",
            "pro_profile": f"Bekerja di {affiliation} ({city}). Tertarik pada {hobby_text}."
        }
        return templates[platform]

    generic_bios = {
        "microblog": "Akun arsip bacaan dan catatan singkat pribadi.",
        "forum": "Hanya pembaca pasif yang sesekali ikut berdiskusi.",
        "git_portfolio": "Kumpulan skrip latihan pemrograman dan eksperimen lokal.",
        "pro_profile": f"Staf teknis di {affiliation}."
    }
    return generic_bios[platform]


def generate_all():
    rng = random.Random(SEED)
    all_name_pairs = list(product(FIRST_NAMES, LAST_NAMES))
    rng.shuffle(all_name_pairs)

    persona_names = all_name_pairs[:30]
    decoy_names = all_name_pairs[30:50]

    scenarios = (
        ["A_OPSEC_Buruk"] * 10
        + ["B_OPSEC_Sedang"] * 10
        + ["C_OPSEC_Ketat"] * 10
    )

    platform_data = {p: [] for p in PLATFORMS}
    ground_truth = {"personas": {}, "accounts": {}}

    for idx, ((first, last), scenario) in enumerate(zip(persona_names, scenarios), start=1):
        pid = f"P{idx:03d}"
        full_name = f"{first} {last}"
        city, city_code = rng.choice(CITIES)
        hobby_text, hobby_tags = rng.choice(HOBBIES)
        affiliation = rng.choice(AFFILIATIONS)
        num = rng.randint(11, 99)

        email = f"{first.lower()}.{last.lower()}{num}@mail.example.test"
        website = f"https://{first.lower()}{last.lower()}.example.test"
        usernames = make_username_variants(first, last, city_code, num, scenario, rng)

        ground_truth["personas"][pid] = {
            "scenario": scenario,
            "true_pii": {
                "full_name": full_name,
                "city": city,
                "affiliation": affiliation,
                "contact_email": email
            },
            "account_ids": []
        }

        for p in PLATFORMS:
            acc_id = f"{p}_{pid}"
            bio = make_bio(p, hobby_text, city, affiliation, scenario, rng)

            public_pii = {}
            tokens_raw = {"city": "", "website": "", "email": "", "tags": []}

            if p == "microblog":
                if scenario in ("A_OPSEC_Buruk", "B_OPSEC_Sedang"):
                    public_pii["city"] = city
                    tokens_raw["city"] = city
                    tokens_raw["tags"] = hobby_tags
                if scenario == "A_OPSEC_Buruk":
                    tokens_raw["website"] = website
            elif p == "forum":
                if scenario in ("A_OPSEC_Buruk", "B_OPSEC_Sedang"):
                    public_pii["contact_email"] = email
                    tokens_raw["email"] = email
                    tokens_raw["city"] = city
                    tokens_raw["tags"] = hobby_tags
            elif p == "git_portfolio":
                public_pii["full_name"] = full_name
                if scenario in ("A_OPSEC_Buruk", "B_OPSEC_Sedang"):
                    tokens_raw["website"] = website
                    tokens_raw["tags"] = hobby_tags
                if scenario == "A_OPSEC_Buruk":
                    tokens_raw["email"] = email
            elif p == "pro_profile":
                public_pii["full_name"] = full_name
                public_pii["affiliation"] = affiliation
                if scenario in ("A_OPSEC_Buruk", "B_OPSEC_Sedang"):
                    tokens_raw["city"] = city
                    tokens_raw["tags"] = [hobby_tags[0]]

            profile = {
                "account_id": acc_id,
                "platform": p,
                "username": usernames[p],
                "bio": bio,
                "city": tokens_raw["city"],
                "website": tokens_raw["website"],
                "email": tokens_raw["email"],
                "tags": tokens_raw["tags"],
                "public_pii": public_pii
            }

            platform_data[p].append(profile)
            ground_truth["personas"][pid]["account_ids"].append(acc_id)
            ground_truth["accounts"][acc_id] = {
                "persona_id": pid,
                "scenario": scenario,
                "platform": p
            }

    for d_idx, (first, last) in enumerate(decoy_names, start=1):
        did = f"DECOY_{d_idx:03d}"
        p = PLATFORMS[(d_idx - 1) % len(PLATFORMS)]
        city, _ = rng.choice(CITIES)
        hobby_text, hobby_tags = rng.choice(HOBBIES)
        acc_id = f"{p}_{did}"

        decoy_username = f"{first.lower()}_{last.lower()}{rng.randint(1, 9)}"
        profile = {
            "account_id": acc_id,
            "platform": p,
            "username": decoy_username,
            "bio": f"Pengguna biasa dari {city}, tertarik membaca artikel {hobby_text}.",
            "city": city,
            "website": f"https://decoy{d_idx}.invalid",
            "email": f"user{d_idx}@decoy.invalid",
            "tags": [hobby_tags[0]],
            "public_pii": {"city": city}
        }
        platform_data[p].append(profile)
        ground_truth["accounts"][acc_id] = {
            "persona_id": did,
            "scenario": "DECOY",
            "platform": p
        }

    os.makedirs("data", exist_ok=True)
    for p in PLATFORMS:
        rng.shuffle(platform_data[p])
        with open(f"data/{p}.json", "w", encoding="utf-8") as f:
            json.dump(platform_data[p], f, indent=2, ensure_ascii=False)

    with open("data/ground_truth.json", "w", encoding="utf-8") as f:
        json.dump(ground_truth, f, indent=2, ensure_ascii=False)

    total_acc = sum(len(v) for v in platform_data.values())
    print(f"[OK] Dataset sintetis berhasil dibuat: 30 persona + 20 decoy ({total_acc} akun) di folder ./data/")


if __name__ == "__main__":
    generate_all()
