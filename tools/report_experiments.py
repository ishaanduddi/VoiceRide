"""Experiments and figures for the VoiceRiders project report (docs/report/).

Everything here is computed from the repository's own data and code:

  * ml/data/commands.jsonl       - intent dataset
  * ml/data/asr_samples.jsonl    - paired ASR reference/hypothesis transcripts
  * ml/nlp_reference.py          - Python mirror of the app's normalizer + rule/fuzzy scorers
  * ml/metrics/*.json            - committed metrics of the shipped model

Experiments (all repeated over N_RUNS stratified 70/30 splits, seeds 0..N_RUNS-1):
  1. approach comparison      rule / fuzzy / ML / hybrid, mean +- std
  2. C sweep                  inverse regularisation strength of Logistic Regression
  3. feature sweep            word (1,1), (1,2), (1,3), char_wb (2,5)
  4. fusion-weight sweep      hybrid = w*ML + (1-w)*rules
  5. learning curve           accuracy vs fraction of the training split
  6. risk-coverage            accuracy of accepted commands vs hybrid-score threshold

Usage:  python tools/report_experiments.py
Writes: docs/report/assets/*.png and docs/report/assets/experiments.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import accuracy_score, f1_score  # noqa: E402
from sklearn.model_selection import train_test_split  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ml"))

from nlp_reference import INTENTS, normalize, predict_fuzzy, predict_rule, rule_scores  # noqa: E402

OUT = ROOT / "docs" / "report" / "assets"
OUT.mkdir(parents=True, exist_ok=True)

N_RUNS = 20
TEST_SIZE = 0.3
ML_WEIGHT = 0.65
TOKEN_PATTERN = r"(?u)\b\w+\b"

BLUE, ORANGE, GREEN, GREY, RED = "#2b6cb0", "#dd6b20", "#2f855a", "#718096", "#c53030"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 150})


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")]


rows = load(ROOT / "ml" / "data" / "commands.jsonl")
TEXTS = [r["text"] for r in rows]
LABELS = [r["intent"] for r in rows]
CLASSES = sorted(set(LABELS))

_rule_cache: dict[str, dict[str, float]] = {}
_rule_pred: dict[str, str] = {}
_fuzzy_pred: dict[str, str] = {}


def rules(text: str) -> dict[str, float]:
    if text not in _rule_cache:
        _rule_cache[text] = rule_scores(normalize(text)["canonicalText"])
    return _rule_cache[text]


def rule_pred(text: str) -> str:
    if text not in _rule_pred:
        _rule_pred[text] = predict_rule(text)
    return _rule_pred[text]


def fuzzy_pred(text: str) -> str:
    if text not in _fuzzy_pred:
        _fuzzy_pred[text] = predict_fuzzy(text)
    return _fuzzy_pred[text]


def fit(x_train, y_train, seed, c=10.0, analyzer="word", ngram=(1, 2)):
    kwargs = dict(lowercase=True, ngram_range=ngram, norm="l2", use_idf=True, smooth_idf=True)
    if analyzer == "word":
        kwargs["token_pattern"] = TOKEN_PATTERN
    vec = TfidfVectorizer(analyzer=analyzer, **kwargs)
    clf = LogisticRegression(max_iter=5000, C=c, class_weight="balanced", random_state=seed)
    clf.fit(vec.fit_transform(x_train), y_train)
    return vec, clf


def ml_proba(vec, clf, texts) -> list[dict[str, float]]:
    probs = clf.predict_proba(vec.transform(texts))
    return [{cls: float(p) for cls, p in zip(clf.classes_, row)} for row in probs]


def hybrid(proba: dict[str, float], text: str, w: float = ML_WEIGHT) -> tuple[str, float]:
    r = rules(text)
    scores = {i: w * proba.get(i, 0.0) + (1 - w) * r.get(i, 0.0) for i in INTENTS}
    best = max(scores, key=scores.get)
    return (best if scores[best] >= 0.2 else "UNKNOWN"), scores[best]


def metrics(y, p):
    return accuracy_score(y, p), f1_score(y, p, labels=CLASSES, average="macro", zero_division=0)


def split(seed):
    return train_test_split(TEXTS, LABELS, test_size=TEST_SIZE, random_state=seed, stratify=LABELS)


def ms(values):
    a = np.asarray(values, dtype=float)
    return {"mean": float(a.mean()), "std": float(a.std(ddof=1)), "min": float(a.min()), "max": float(a.max())}


results: dict = {"dataset": {"utterances": len(TEXTS), "intents": len(CLASSES),
                             "perIntent": {c: LABELS.count(c) for c in CLASSES}},
                 "runs": N_RUNS, "testSize": TEST_SIZE}

# ---------------------------------------------------------------- 1. approaches
per_run = {k: {"acc": [], "f1": []} for k in ("rule", "fuzzy", "ml", "hybrid")}
for seed in range(N_RUNS):
    xtr, xte, ytr, yte = split(seed)
    vec, clf = fit(xtr, ytr, seed)
    probas = ml_proba(vec, clf, xte)
    preds = {
        "rule": [rule_pred(t) for t in xte],
        "fuzzy": [fuzzy_pred(t) for t in xte],
        "ml": [max(p, key=p.get) for p in probas],
        "hybrid": [hybrid(p, t)[0] for p, t in zip(probas, xte)],
    }
    for k, p in preds.items():
        a, f = metrics(yte, p)
        per_run[k]["acc"].append(a)
        per_run[k]["f1"].append(f)
results["approaches"] = {k: {"accuracy": ms(v["acc"]), "macroF1": ms(v["f1"]),
                             "accuracyPerRun": v["acc"]} for k, v in per_run.items()}

# ---------------------------------------------------------------- 2. C sweep
C_VALUES = [0.1, 0.3, 1, 3, 10, 30, 100]
c_sweep = {}
for c in C_VALUES:
    acc_ml, acc_h = [], []
    for seed in range(N_RUNS):
        xtr, xte, ytr, yte = split(seed)
        vec, clf = fit(xtr, ytr, seed, c=c)
        probas = ml_proba(vec, clf, xte)
        acc_ml.append(accuracy_score(yte, [max(p, key=p.get) for p in probas]))
        acc_h.append(accuracy_score(yte, [hybrid(p, t)[0] for p, t in zip(probas, xte)]))
    c_sweep[str(c)] = {"ml": ms(acc_ml), "hybrid": ms(acc_h)}
results["cSweep"] = c_sweep

# ---------------------------------------------------------------- 3. features
FEATURES = {"word 1-gram": ("word", (1, 1)), "word 1-2-gram (shipped)": ("word", (1, 2)),
            "word 1-3-gram": ("word", (1, 3)), "char_wb 2-5-gram": ("char_wb", (2, 5))}
feat = {}
for name, (an, ng) in FEATURES.items():
    acc_ml, f1_ml = [], []
    for seed in range(N_RUNS):
        xtr, xte, ytr, yte = split(seed)
        vec, clf = fit(xtr, ytr, seed, analyzer=an, ngram=ng)
        p = clf.predict(vec.transform(xte))
        a, f = metrics(yte, p)
        acc_ml.append(a)
        f1_ml.append(f)
    feat[name] = {"accuracy": ms(acc_ml), "macroF1": ms(f1_ml)}
results["featureSweep"] = feat

# ---------------------------------------------------------------- 4. fusion weight
WEIGHTS = [round(w, 2) for w in np.linspace(0, 1, 11)] + [0.65]
WEIGHTS = sorted(set(WEIGHTS))
cache = []
for seed in range(N_RUNS):
    xtr, xte, ytr, yte = split(seed)
    vec, clf = fit(xtr, ytr, seed)
    cache.append((xte, yte, ml_proba(vec, clf, xte)))
fusion = {}
for w in WEIGHTS:
    accs = [accuracy_score(yte, [hybrid(p, t, w)[0] for p, t in zip(pr, xte)]) for xte, yte, pr in cache]
    fusion[str(w)] = ms(accs)
results["fusionSweep"] = fusion

# ---------------------------------------------------------------- 5. learning curve
FRACTIONS = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
curve = {}
for frac in FRACTIONS:
    acc_ml, acc_h, sizes = [], [], []
    for seed in range(N_RUNS):
        xtr, xte, ytr, yte = split(seed)
        if frac < 1.0:
            try:
                xtr, _, ytr, _ = train_test_split(xtr, ytr, train_size=frac, random_state=seed, stratify=ytr)
            except ValueError:
                xtr, _, ytr, _ = train_test_split(xtr, ytr, train_size=frac, random_state=seed)
        if len(set(ytr)) < 2:
            continue
        sizes.append(len(xtr))
        vec, clf = fit(xtr, ytr, seed)
        probas = ml_proba(vec, clf, xte)
        acc_ml.append(accuracy_score(yte, [max(p, key=p.get) for p in probas]))
        acc_h.append(accuracy_score(yte, [hybrid(p, t)[0] for p, t in zip(probas, xte)]))
    curve[str(frac)] = {"trainSize": float(np.mean(sizes)), "ml": ms(acc_ml), "hybrid": ms(acc_h)}
results["learningCurve"] = curve

# ---------------------------------------------------------------- 6. risk-coverage
scored = []  # (score, correct)
for xte, yte, pr in cache:
    for p, t, y in zip(pr, xte, yte):
        pred, score = hybrid(p, t)
        scored.append((score, pred == y))
scored.sort(key=lambda s: -s[0])
THRESHOLDS = [round(x, 2) for x in np.arange(0.20, 0.96, 0.05)]
rc = {}
for th in THRESHOLDS:
    acc = [c for s, c in scored if s >= th]
    rc[str(th)] = {"coverage": len(acc) / len(scored), "accuracyAccepted": (sum(acc) / len(acc)) if acc else None}
results["riskCoverage"] = rc

(OUT / "experiments.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

# =================================================================== figures
committed = json.loads((ROOT / "ml" / "metrics" / "intent_metrics.json").read_text(encoding="utf-8"))
wer = json.loads((ROOT / "ml" / "metrics" / "asr_wer.json").read_text(encoding="utf-8"))
NAMES = {"rule": "Rule-based", "fuzzy": "Fuzzy only", "ml": "ML only\n(TF-IDF+LR)", "hybrid": "Hybrid\n(shipped)"}


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=200)
    plt.close(fig)


# Fig: dataset distribution
fig, ax = plt.subplots(figsize=(7, 3.2))
counts = [LABELS.count(c) for c in CLASSES]
ax.bar(range(len(CLASSES)), counts, color=BLUE)
ax.set_xticks(range(len(CLASSES)), [c.replace("_", "\n") for c in CLASSES], fontsize=8)
ax.set_ylabel("Utterances")
for i, v in enumerate(counts):
    ax.text(i, v + 0.3, str(v), ha="center", fontsize=8)
save(fig, "fig_dataset.png")

# Fig: approach comparison (committed split + 20-run mean)
fig, ax = plt.subplots(figsize=(7, 3.4))
keys = ["rule", "fuzzy", "ml", "hybrid"]
ckeys = {"rule": "exactRule", "fuzzy": "fuzzyOnly", "ml": "mlOnly", "hybrid": "hybridOnDevice"}
x = np.arange(len(keys))
acc_m = [results["approaches"][k]["accuracy"]["mean"] for k in keys]
acc_s = [results["approaches"][k]["accuracy"]["std"] for k in keys]
f1_m = [results["approaches"][k]["macroF1"]["mean"] for k in keys]
f1_s = [results["approaches"][k]["macroF1"]["std"] for k in keys]
ax.bar(x - 0.2, acc_m, 0.4, yerr=acc_s, capsize=3, color=BLUE, label="Accuracy")
ax.bar(x + 0.2, f1_m, 0.4, yerr=f1_s, capsize=3, color=ORANGE, label="Macro F1")
ax.set_xticks(x, [NAMES[k] for k in keys])
ax.set_ylim(0.5, 1.0)
ax.set_ylabel(f"Score (mean ± std, {N_RUNS} runs)")
ax.legend(frameon=False, loc="lower right")
save(fig, "fig_approaches.png")

# Fig: accuracy per run (consistency)
fig, ax = plt.subplots(figsize=(7, 3.2))
for k, col, lab in (("rule", GREEN, "Rule-based = Fuzzy (identical)"), ("ml", ORANGE, "ML only (TF-IDF+LR)"),
                    ("hybrid", BLUE, "Hybrid (shipped)")):
    ax.plot(range(N_RUNS), results["approaches"][k]["accuracyPerRun"], marker="o", ms=3, color=col, label=lab)
ax.set_xlabel("Run (random split seed)")
ax.set_ylabel("Held-out accuracy")
ax.set_xticks(range(0, N_RUNS, 2))
ax.legend(frameon=False, fontsize=8, ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.42))
save(fig, "fig_runs.png")

# Fig: learning curve
fig, ax = plt.subplots(figsize=(6.5, 3.4))
sizes = [curve[str(f)]["trainSize"] for f in FRACTIONS]
for key, col, lab in (("ml", ORANGE, "ML only"), ("hybrid", BLUE, "Hybrid (shipped)")):
    m = np.array([curve[str(f)][key]["mean"] for f in FRACTIONS])
    s = np.array([curve[str(f)][key]["std"] for f in FRACTIONS])
    ax.plot(sizes, m, marker="o", color=col, label=lab)
    ax.fill_between(sizes, m - s, m + s, color=col, alpha=0.15)
rule_mean = results["approaches"]["rule"]["accuracy"]["mean"]
ax.axhline(rule_mean, color=GREY, ls="--", lw=1, label="Rule-based (no training)")
ax.set_xlabel("Training utterances")
ax.set_ylabel("Held-out accuracy")
ax.legend(frameon=False, fontsize=8, loc="lower right")
save(fig, "fig_learning_curve.png")

# Fig: C sweep
fig, ax = plt.subplots(figsize=(6.5, 3.2))
for key, col, lab in (("ml", ORANGE, "ML only"), ("hybrid", BLUE, "Hybrid")):
    m = np.array([c_sweep[str(c)][key]["mean"] for c in C_VALUES])
    s = np.array([c_sweep[str(c)][key]["std"] for c in C_VALUES])
    ax.errorbar(C_VALUES, m, yerr=s, marker="o", capsize=3, color=col, label=lab)
ax.set_xscale("log")
ax.axvline(10, color=GREY, ls=":", lw=1)
ax.text(10, ax.get_ylim()[0] + 0.01, " C = 10 (shipped)", fontsize=8, color=GREY)
ax.set_xlabel("Inverse regularisation strength C (log scale)")
ax.set_ylabel("Held-out accuracy")
ax.legend(frameon=False, fontsize=8)
save(fig, "fig_c_sweep.png")

# Fig: fusion weight
fig, ax = plt.subplots(figsize=(6.5, 3.2))
m = np.array([fusion[str(w)]["mean"] for w in WEIGHTS])
s = np.array([fusion[str(w)]["std"] for w in WEIGHTS])
ax.plot(WEIGHTS, m, marker="o", color=BLUE)
ax.fill_between(WEIGHTS, m - s, m + s, color=BLUE, alpha=0.15)
ax.axvline(0.65, color=GREY, ls=":", lw=1)
ax.text(0.655, ax.get_ylim()[0] + 0.01, "w = 0.65 (shipped)", fontsize=8, color=GREY)
ax.set_xlabel("ML weight w in  score = w·P_ML + (1 − w)·S_rule")
ax.set_ylabel("Held-out accuracy")
save(fig, "fig_fusion.png")

# Fig: risk-coverage
fig, ax1 = plt.subplots(figsize=(6.5, 3.2))
ths = THRESHOLDS
cov = [rc[str(t)]["coverage"] for t in ths]
acc = [rc[str(t)]["accuracyAccepted"] or np.nan for t in ths]
ax1.plot(ths, acc, marker="o", color=BLUE, label="Accuracy of accepted commands")
ax1.plot(ths, cov, marker="s", color=ORANGE, label="Coverage (fraction accepted)")
ax1.set_xlabel("Threshold on hybrid intent score")
ax1.set_ylabel("Fraction")
ax1.set_ylim(0, 1.05)
ax1.legend(frameon=False, fontsize=8, loc="lower left")
save(fig, "fig_risk_coverage.png")

# Fig: confusion matrix (committed hybrid)
cm = np.array(committed["hybridOnDevice"]["confusionMatrix"]["matrix"])
labs = committed["hybridOnDevice"]["confusionMatrix"]["labels"]
fig, ax = plt.subplots(figsize=(6.2, 5.2))
ax.imshow(cm, cmap="Blues")
ax.set_xticks(range(len(labs)), [l.replace("_", " ") for l in labs], rotation=45, ha="right", fontsize=8)
ax.set_yticks(range(len(labs)), [l.replace("_", " ") for l in labs], fontsize=8)
for i in range(len(labs)):
    for j in range(len(labs)):
        if cm[i, j]:
            ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=8,
                    color="white" if cm[i, j] > cm.max() / 2 else "black")
ax.set_xlabel("Predicted intent")
ax.set_ylabel("True intent")
ax.spines[:].set_visible(True)
save(fig, "fig_confusion.png")

# Fig: per-intent F1 (committed)
fig, ax = plt.subplots(figsize=(7, 3.2))
x = np.arange(len(labs))
for off, key, col, lab in ((-0.2, "exactRule", GREY, "Rule-based"), (0.2, "hybridOnDevice", BLUE, "Hybrid")):
    vals = [committed[key]["perIntent"][l]["f1-score"] for l in labs]
    ax.bar(x + off, vals, 0.4, color=col, label=lab)
ax.set_xticks(x, [l.replace("_", "\n") for l in labs], fontsize=7)
ax.set_ylabel("F1-score")
ax.set_ylim(0, 1.1)
ax.legend(frameon=False, fontsize=8, ncol=2, loc="upper center", bbox_to_anchor=(0.5, 1.15))
save(fig, "fig_per_intent.png")

# Fig: WER per environment
envs = ["quiet", "music", "wind", "engine", "traffic"]
fig, ax = plt.subplots(figsize=(6.5, 3.2))
x = np.arange(len(envs))
ax.bar(x - 0.2, [wer[e]["wer"] for e in envs], 0.4, color=RED, label="Word Error Rate")
ax.bar(x + 0.2, [wer[e]["commandRecoveryRate"] for e in envs], 0.4, color=GREEN, label="Command recovered")
ax.set_xticks(x, [e.capitalize() for e in envs])
ax.set_ylim(0, 1.15)
ax.set_ylabel("Fraction")
ax.legend(frameon=False, fontsize=8, ncol=2, loc="upper left")
save(fig, "fig_wer.png")

print(json.dumps({k: {"acc": round(v["accuracy"]["mean"], 3), "acc_sd": round(v["accuracy"]["std"], 3),
                      "f1": round(v["macroF1"]["mean"], 3), "f1_sd": round(v["macroF1"]["std"], 3)}
                  for k, v in results["approaches"].items()}, indent=1))
print("C:", {c: (round(v["ml"]["mean"], 3), round(v["hybrid"]["mean"], 3)) for c, v in c_sweep.items()})
print("feat:", {k: (round(v["accuracy"]["mean"], 3), round(v["macroF1"]["mean"], 3)) for k, v in feat.items()})
print("fusion:", {w: round(v["mean"], 3) for w, v in fusion.items()})
print("curve:", {f: (round(v["trainSize"]), round(v["ml"]["mean"], 3), round(v["hybrid"]["mean"], 3)) for f, v in curve.items()})
print("rc:", {t: (round(v["coverage"], 3), None if v["accuracyAccepted"] is None else round(v["accuracyAccepted"], 3)) for t, v in rc.items()})
