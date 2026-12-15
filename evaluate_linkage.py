import argparse
import csv
import json
import os
import re
import time
import urllib.error
import urllib.request
from collections import defaultdict, deque
from itertools import combinations

from rapidfuzz.distance import JaroWinkler
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

PLATFORMS = ["microblog", "forum", "git_portfolio", "pro_profile"]
DOCKER_ENDPOINTS = {
    "microblog": "http://microblog:8000/api/profiles",
    "forum": "http://forum:8000/api/profiles",
    "git_portfolio": "http://git_portfolio:8000/api/profiles",
    "pro_profile": "http://pro_profile:8000/api/profiles",
}


def fetch_json_with_retry(url, retries=5, delay=1.0):
    last_err = None
    for _ in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=5) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, ConnectionError) as err:
            last_err = err
            time.sleep(delay)
    raise last_err


def load_profiles(mode):
    profiles = []
    if mode == "local":
        for p in PLATFORMS:
            with open(f"data/{p}.json", "r", encoding="utf-8") as f:
                profiles.extend(json.load(f))
    elif mode == "docker":
        for _, url in DOCKER_ENDPOINTS.items():
            profiles.extend(fetch_json_with_retry(url))
    return profiles


def extract_tokens(profile):
    tokens = set()
    if profile.get("city"):
        tokens.add(f"city:{profile['city'].strip().lower()}")
    if profile.get("website"):
        dom = re.sub(r"^https?://", "", profile["website"].strip().lower()).split("/")[0]
        if dom:
            tokens.add(f"web:{dom}")
    if profile.get("email") and "@" in profile["email"]:
        local_part = profile["email"].strip().lower().split("@")[0]
        tokens.add(f"email_local:{local_part}")
    for tag in profile.get("tags", []):
        if tag:
            tokens.add(f"tag:{tag.strip().lower()}")
    return tokens


def jaccard_sim(set_a, set_b):
    union = set_a | set_b
    if not union:
        return 0.0
    return len(set_a & set_b) / len(union)


def compute_metrics(tp, fp, fn, tn):
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    return {
        "TP": tp, "FP": fp, "FN": fn, "TN": tn,
        "Precision": round(precision, 4),
        "Recall": round(recall, 4),
        "F1": round(f1, 4),
        "FPR": round(fpr, 4),
    }


def compute_des(predicted_edges, profiles_by_id, gt):
    """Hitung Doxxing Exposure Score (% PII kritis yang terekonstruksi dari seed microblog)."""
    adj = defaultdict(set)
    for a, b in predicted_edges:
        adj[a].add(b)
        adj[b].add(a)

    des_by_scenario = defaultdict(list)

    for pid, pinfo in gt["personas"].items():
        seed_id = f"microblog_{pid}"
        visited = {seed_id}
        queue = deque([seed_id])
        while queue:
            curr = queue.popleft()
            for nxt in adj[curr]:
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)

        true_pii = pinfo["true_pii"]
        recovered = set()
        for acc_id in visited:
            if gt["accounts"][acc_id]["persona_id"] == pid:
                pub = profiles_by_id[acc_id].get("public_pii", {})
                for k, v in true_pii.items():
                    if pub.get(k) == v:
                        recovered.add(k)

        score_pct = (len(recovered) / len(true_pii)) * 100.0
        des_by_scenario[pinfo["scenario"]].append(score_pct)

    summary = {}
    all_scores = []
    for sc, vals in des_by_scenario.items():
        summary[sc] = round(sum(vals) / len(vals), 2)
        all_scores.extend(vals)
    summary["OVERALL"] = round(sum(all_scores) / len(all_scores), 2)
    return summary


def evaluate(mode, threshold, weights):
    w_user, w_bio, w_token = weights
    profiles = load_profiles(mode)
    with open("data/ground_truth.json", "r", encoding="utf-8") as f:
        gt = json.load(f)

    profiles_by_id = {p["account_id"]: p for p in profiles}
    bios = [p["bio"] for p in profiles]
    tfidf_matrix = TfidfVectorizer(ngram_range=(1, 2)).fit_transform(bios)
    bio_sim_matrix = cosine_similarity(tfidf_matrix)
    tokens_list = [extract_tokens(p) for p in profiles]

    scenarios = ["A_OPSEC_Buruk", "B_OPSEC_Sedang", "C_OPSEC_Ketat", "OVERALL"]
    methods = ["exact_match", "multi_attribute"]
    counts = {m: {s: [0, 0, 0, 0] for s in scenarios} for m in methods}
    pred_edges = {m: [] for m in methods}
    interesting_cases = []

    for i, j in combinations(range(len(profiles)), 2):
        pa, pb = profiles[i], profiles[j]
        if pa["platform"] == pb["platform"]:
            continue

        id_a, id_b = pa["account_id"], pb["account_id"]
        meta_a, meta_b = gt["accounts"][id_a], gt["accounts"][id_b]

        is_same_persona = (
            meta_a["persona_id"] == meta_b["persona_id"]
            and not meta_a["persona_id"].startswith("DECOY")
        )

        pred_exact = pa["username"].lower() == pb["username"].lower()

        sim_user = JaroWinkler.normalized_similarity(
            pa["username"].lower(), pb["username"].lower()
        )
        sim_bio = float(bio_sim_matrix[i, j])
        sim_token = jaccard_sim(tokens_list[i], tokens_list[j])
        s_total = (w_user * sim_user) + (w_bio * sim_bio) + (w_token * sim_token)
        pred_multi = s_total >= threshold

        if pred_exact:
            pred_edges["exact_match"].append((id_a, id_b))
        if pred_multi:
            pred_edges["multi_attribute"].append((id_a, id_b))

        if is_same_persona and (not pred_exact) and pred_multi and len(interesting_cases) < 10:
            interesting_cases.append({
                "persona_id": meta_a["persona_id"],
                "scenario": meta_a["scenario"],
                "account_a": f"{pa['platform']}:{pa['username']}",
                "account_b": f"{pb['platform']}:{pb['username']}",
                "sim_user": round(sim_user, 3),
                "sim_bio": round(sim_bio, 3),
                "sim_token": round(sim_token, 3),
                "s_total": round(s_total, 3),
            })

        relevant_scenarios = {"OVERALL"}
        if meta_a["scenario"] in scenarios:
            relevant_scenarios.add(meta_a["scenario"])
        if meta_b["scenario"] in scenarios:
            relevant_scenarios.add(meta_b["scenario"])

        for m, pred in (("exact_match", pred_exact), ("multi_attribute", pred_multi)):
            idx = (0 if pred else 2) if is_same_persona else (1 if pred else 3)
            for sc in relevant_scenarios:
                counts[m][sc][idx] += 1

    des_results = {
        m: compute_des(pred_edges[m], profiles_by_id, gt) for m in methods
    }

    os.makedirs("results", exist_ok=True)
    rows = []
    print(f"\n=== HASIL EVALUASI ({mode.upper()} | threshold={threshold} | weights={weights}) ===")
    header = f"{'Metode':<17} | {'Skenario':<15} | {'Prec':>6} | {'Rec':>6} | {'F1':>6} | {'FPR':>6} | {'DES (%)':>7}"
    print(header)
    print("-" * len(header))

    for m in methods:
        for sc in scenarios:
            met = compute_metrics(*counts[m][sc])
            des_val = des_results[m][sc]
            print(
                f"{m:<17} | {sc:<15} | {met['Precision']:>6.3f} | {met['Recall']:>6.3f} | "
                f"{met['F1']:>6.3f} | {met['FPR']:>6.4f} | {des_val:>6.2f}%"
            )
            rows.append({
                "method": m, "scenario": sc, **met, "DES_pct": des_val
            })

    with open("results/evaluation_summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    with open("results/matched_examples.json", "w", encoding="utf-8") as f:
        json.dump(interesting_cases, f, indent=2, ensure_ascii=False)

    print("\n=== CONTOH PASANGAN SKENARIO B (GAGAL DI EXACT MATCH, TERDETEKSI MULTI-ATTRIBUTE) ===")
    for ex in interesting_cases[:5]:
        print(
            f"- [{ex['persona_id']}] {ex['account_a']} <-> {ex['account_b']} | "
            f"Sim_user={ex['sim_user']}, Sim_bio={ex['sim_bio']}, "
            f"Sim_token={ex['sim_token']} => S_total={ex['s_total']}"
        )
    print("\n[OK] Hasil lengkap tersimpan di ./results/evaluation_summary.csv & ./results/matched_examples.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluasi Korelasi PII Lintas Platform (Sintetis)")
    parser.add_argument("--mode", choices=["local", "docker"], default="local")
    parser.add_argument("--threshold", type=float, default=0.55)
    parser.add_argument("--weights", nargs=3, type=float, default=[0.4, 0.3, 0.3])
    args = parser.parse_args()
    evaluate(args.mode, args.threshold, args.weights)
