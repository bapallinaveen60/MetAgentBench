"""Reproducible generation of IEEE SPACE 2027 paper tables and figures from catalog JSONs."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np


FAMILIES = ("DD", "PP", "DF", "SA", "SV")
FAMILY_NAMES = {
    "DD": "Dataset Discovery",
    "PP": "Preprocessing",
    "DF": "Data Fusion",
    "SA": "Scientific Analysis",
    "SV": "Scientific Verification",
}
PRIMARY_METRICS = (
    "artifact_completeness",
    "provenance_completeness",
    "evidence_quality",
    "reproducibility",
    "limitation_quality",
)
PRIMARY_LABELS = {
    "artifact_completeness": "Artifact Completeness",
    "provenance_completeness": "Provenance Completeness",
    "evidence_quality": "Evidence Quality",
    "reproducibility": "Reproducibility",
    "limitation_quality": "Limitation Quality",
}


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _tex_escape(text: str) -> str:
    return (
        text.replace("\\", "\\textbackslash{}")
        .replace("_", "\\_")
        .replace("%", "\\%")
        .replace("&", "\\&")
        .replace("#", "\\#")
    )


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _write_latex_table(
    path: Path,
    caption: str,
    label: str,
    col_spec: str,
    headers: list[str],
    rows: list[list[str]],
    escape_cells: bool = True,
    two_column: bool = True,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    env = "table*" if two_column else "table"
    lines = [
        f"\\begin{{{env}}}[t]",
        "\\centering",
        "\\footnotesize",
        f"\\caption{{{caption}}}",
        f"\\label{{{label}}}",
    ]
    if not two_column:
        lines.append("\\resizebox{\\columnwidth}{!}{%")
    lines.extend([
        f"\\begin{{tabular}}{{{col_spec}}}",
        "\\toprule",
        " & ".join(headers) + " \\\\",
        "\\midrule",
    ])
    for row in rows:
        formatted = [_tex_escape(cell) if escape_cells else cell for cell in row]
        lines.append(" & ".join(formatted) + " \\\\")
    lines.extend([
        "\\bottomrule",
        "\\end{tabular}",
    ])
    if not two_column:
        lines.append("}")
    lines.extend([
        f"\\end{{{env}}}",
        "",
    ])
    path.write_text("\n".join(lines), encoding="utf-8")


def compute_family_summary(report: dict[str, Any]) -> list[dict[str, Any]]:
    """Aggregate per-family descriptive workflow metrics and token usage."""
    grouped: dict[str, dict[str, list[dict[str, Any]]]] = {fam: {"single_agent": [], "multi_agent": []} for fam in FAMILIES}
    for row in report["rows"]:
        fam = row["instance_id"].split("-")[1]
        if fam in grouped:
            grouped[fam][row["arm"]].append(row)

    summary_rows: list[dict[str, Any]] = []
    for fam in FAMILIES:
        s_rows = grouped[fam]["single_agent"]
        m_rows = grouped[fam]["multi_agent"]
        n_s = len(s_rows) or 1
        n_m = len(m_rows) or 1
        s_reqs = sum(r["usage"]["request_count"] for r in s_rows)
        m_reqs = sum(r["usage"]["request_count"] for r in m_rows)
        s_ptok = sum(r["usage"]["prompt_eval_count"] for r in s_rows)
        s_etok = sum(r["usage"]["eval_count"] for r in s_rows)
        m_ptok = sum(r["usage"]["prompt_eval_count"] for r in m_rows)
        m_etok = sum(r["usage"]["eval_count"] for r in m_rows)
        s_ttok = s_ptok + s_etok
        m_ttok = m_ptok + m_etok
        summary_rows.append(
            {
                "family": fam,
                "family_name": FAMILY_NAMES[fam],
                "task_count": len(s_rows),
                "single_requests": s_reqs,
                "multi_requests": m_reqs,
                "single_prompt_tokens": s_ptok,
                "single_eval_tokens": s_etok,
                "single_total_tokens": s_ttok,
                "multi_prompt_tokens": m_ptok,
                "multi_eval_tokens": m_etok,
                "multi_total_tokens": m_ttok,
                "token_ratio": round(m_ttok / s_ttok, 2) if s_ttok else 0.0,
                "single_provenance": round(sum(r["metrics"]["provenance_completeness"] for r in s_rows) / n_s, 3),
                "multi_provenance": round(sum(r["metrics"]["provenance_completeness"] for r in m_rows) / n_m, 3),
                "single_citation": round(sum(r["diagnostics"]["text_source_citation_rate"] for r in s_rows) / n_s, 3),
                "multi_citation": round(sum(r["diagnostics"]["text_source_citation_rate"] for r in m_rows) / n_m, 3),
                "single_limitation": round(sum(r["metrics"]["limitation_quality"] for r in s_rows) / n_s, 3),
                "multi_limitation": round(sum(r["metrics"]["limitation_quality"] for r in m_rows) / n_m, 3),
            }
        )
    return summary_rows


def _build_table1(study: dict[str, Any], tables_dir: Path) -> None:
    s_wf = study["arms"]["single_agent"]["workflow_metrics"]
    m_wf = study["arms"]["multi_agent"]["workflow_metrics"]
    comps = study["inferential_comparison"]["comparisons"]
    csv_rows: list[dict[str, Any]] = []
    tex_rows: list[list[str]] = []
    for metric in PRIMARY_METRICS:
        comp = comps[metric]
        ci = comp["ci_percentile_95"]
        csv_rows.append(
            {
                "metric": metric,
                "single_mean": round(s_wf[metric]["mean"], 4),
                "multi_mean": round(m_wf[metric]["mean"], 4),
                "mean_diff_b_minus_a": round(comp["mean_diff_b_minus_a"], 4),
                "ci_95_low": round(ci[0], 4),
                "ci_95_high": round(ci[1], 4),
                "unadjusted_p": round(comp["unadjusted_p"], 6),
                "holm_adjusted_p": round(comp["holm_adjusted_p"], 6),
                "significant": comp["significant_at_alpha"],
            }
        )
        tex_rows.append(
            [
                PRIMARY_LABELS[metric],
                f"{s_wf[metric]['mean']:.3f}",
                f"{m_wf[metric]['mean']:.3f}",
                f"{comp['mean_diff_b_minus_a']:+.4f}",
                f"[{ci[0]:.4f}, {ci[1]:.4f}]",
                f"{comp['unadjusted_p']:.6f}",
                f"{comp['holm_adjusted_p']:.6f}",
                "No" if not comp["significant_at_alpha"] else "Yes",
            ]
        )

    _write_csv(
        tables_dir / "table1_study_workflow_inferential.csv",
        [
            "metric",
            "single_mean",
            "multi_mean",
            "mean_diff_b_minus_a",
            "ci_95_low",
            "ci_95_high",
            "unadjusted_p",
            "holm_adjusted_p",
            "significant",
        ],
        csv_rows,
    )
    _write_latex_table(
        tables_dir / "table1_study_workflow_inferential.tex",
        "Primary workflow-quality metrics and paired bootstrap / Holm--Bonferroni tests across all 25 study instances (qwen3:8b, 1,000 resamples, seed 42, $\\alpha=0.05$).",
        "tab:study_inferential",
        "lccccccc",
        [
            "Metric",
            "Single Mean",
            "Multi Mean",
            "$\\Delta$ (B $-$ A)",
            "95\\% Bootstrap CI",
            "Raw $p$",
            "Holm $p$",
            "Sig.",
        ],
        tex_rows,
        escape_cells=False,
    )


def _build_table2(family_rows: list[dict[str, Any]], study: dict[str, Any], tables_dir: Path) -> None:
    s_use = study["arms"]["single_agent"]["compute_usage"]
    m_use = study["arms"]["multi_agent"]["compute_usage"]
    s_wf = study["arms"]["single_agent"]["workflow_metrics"]
    m_wf = study["arms"]["multi_agent"]["workflow_metrics"]
    s_diag = study["arms"]["single_agent"]["diagnostics"]
    m_diag = study["arms"]["multi_agent"]["diagnostics"]

    _write_csv(
        tables_dir / "table2_family_breakdown.csv",
        list(family_rows[0].keys()),
        family_rows,
    )
    tex_rows = [
        [
            f"{row['family']} ({row['family_name']})",
            f"{row['single_requests']} / {row['single_total_tokens']:,}",
            f"{row['multi_requests']} / {row['multi_total_tokens']:,}",
            f"{row['token_ratio']:.2f}$\\times$",
            f"{row['single_provenance']:.3f} / {row['multi_provenance']:.3f}",
            f"{row['single_citation']:.3f} / {row['multi_citation']:.3f}",
            f"{row['single_limitation']:.3f} / {row['multi_limitation']:.3f}",
        ]
        for row in family_rows
    ]
    total_ratio = m_use["total_tokens"] / s_use["total_tokens"]
    tex_rows.append(
        [
            "\\textbf{Total / Mean (25 tasks)}",
            f"\\textbf{{{s_use['total_requests']} / {s_use['total_tokens']:,}}}",
            f"\\textbf{{{m_use['total_requests']} / {m_use['total_tokens']:,}}}",
            f"\\textbf{{{total_ratio:.2f}$\\times$}}",
            f"\\textbf{{{s_wf['provenance_completeness']['mean']:.3f} / {m_wf['provenance_completeness']['mean']:.3f}}}",
            f"\\textbf{{{s_diag['text_source_citation_rate']['mean']:.3f} / {m_diag['text_source_citation_rate']['mean']:.3f}}}",
            f"\\textbf{{{s_wf['limitation_quality']['mean']:.3f} / {m_wf['limitation_quality']['mean']:.3f}}}",
        ]
    )
    _write_latex_table(
        tables_dir / "table2_family_breakdown.tex",
        "Per-family compute usage (requests / total tokens) and varying workflow metrics (\\texttt{single\\_agent} / \\texttt{multi\\_agent}) across five capability families.",
        "tab:family_breakdown",
        "lcccccc",
        [
            "Capability Family",
            "Single (Req/Tok)",
            "Multi (Req/Tok)",
            "Tok Ratio",
            "Provenance (S/M)",
            "Citation (S/M)",
            "Limitation (S/M)",
        ],
        tex_rows,
        escape_cells=False,
    )


def _build_table3(
    pilot: dict[str, Any],
    study: dict[str, Any],
    pilot_prov: dict[str, Any],
    tables_dir: Path,
) -> None:
    p_s = pilot["arms"]["single_agent"]
    p_m = pilot["arms"]["multi_agent"]
    s_s = study["arms"]["single_agent"]
    s_m = study["arms"]["multi_agent"]
    p_assump = sum(r["diagnostics"]["structured_assumption_count"] for r in pilot["rows"])
    s_assump = sum(r["diagnostics"]["structured_assumption_count"] for r in study["rows"])
    s_pv = study["provenance_validation"]

    ablation_rows = [
        {
            "dimension": "Scored instances (arm-task rows)",
            "pilot": f"{pilot['instance_count']} ({pilot['scored_row_count']})",
            "study": f"{study['instance_count']} ({study['scored_row_count']})",
        },
        {
            "dimension": "Deliverable artifact_completeness (S / M)",
            "pilot": f"{p_s['workflow_metrics']['artifact_completeness']['mean']:.3f} / {p_m['workflow_metrics']['artifact_completeness']['mean']:.3f}",
            "study": f"{s_s['workflow_metrics']['artifact_completeness']['mean']:.3f} / {s_m['workflow_metrics']['artifact_completeness']['mean']:.3f}",
        },
        {
            "dimension": "Limitation quality (S / M)",
            "pilot": f"{p_s['workflow_metrics']['limitation_quality']['mean']:.3f} / {p_m['workflow_metrics']['limitation_quality']['mean']:.3f}",
            "study": f"{s_s['workflow_metrics']['limitation_quality']['mean']:.3f} / {s_m['workflow_metrics']['limitation_quality']['mean']:.3f}",
        },
        {
            "dimension": "Structured assumptions captured",
            "pilot": str(p_assump),
            "study": str(s_assump),
        },
        {
            "dimension": "Fully replayable provenance rows",
            "pilot": f"{pilot_prov['fully_replayable_count']}/{pilot_prov['row_count']}",
            "study": f"{s_pv['fully_replayable_count']}/{s_pv['row_count']}",
        },
        {
            "dimension": "Mean generated tokens per request (S / M)",
            "pilot": f"{p_s['compute_usage']['total_eval_tokens'] / p_s['compute_usage']['total_requests']:.1f} / {p_m['compute_usage']['total_eval_tokens'] / p_m['compute_usage']['total_requests']:.1f}",
            "study": f"{s_s['compute_usage']['total_eval_tokens'] / s_s['compute_usage']['total_requests']:.1f} / {s_m['compute_usage']['total_eval_tokens'] / s_m['compute_usage']['total_requests']:.1f}",
        },
        {
            "dimension": "Multi-agent / Single-agent token ratio",
            "pilot": f"{p_m['compute_usage']['total_tokens'] / p_s['compute_usage']['total_tokens']:.2f}x",
            "study": f"{s_m['compute_usage']['total_tokens'] / s_s['compute_usage']['total_tokens']:.2f}x",
        },
    ]
    _write_csv(tables_dir / "table3_pilot_vs_study_ablation.csv", ["dimension", "pilot", "study"], ablation_rows)
    _write_latex_table(
        tables_dir / "table3_pilot_vs_study_ablation.tex",
        "Effect of structured schema contracts, assumption lists, JSON repair, and run manifests: pre-contract 5-task pilot vs. 25-task study (both using qwen3:8b).",
        "tab:pilot_vs_study",
        "lcc",
        ["Evaluation Dimension", "5-Task Pilot (Pre-Contract)", "25-Task Study (Contracted)"],
        [[_tex_escape(r["dimension"]), _tex_escape(r["pilot"]), _tex_escape(r["study"])] for r in ablation_rows],
        escape_cells=False,
        two_column=False,
    )


def _build_table4(split_sens: dict[str, Any], tables_dir: Path) -> None:
    maj = split_sens["majority_baseline"]
    cen = split_sens["nearest_centroid_baseline"]
    entries = [
        ("Global Majority", "Four-class", maj["fourclass"]),
        ("Global Majority", "Stratiform/Convective", maj["stratconv"]),
        ("Global Majority", "Rain/No-Rain", maj["rain"]),
        ("Nearest Centroid (x_A)", "Four-class", cen["A"]["fourclass"]),
        ("Nearest Centroid (x_A)", "Stratiform/Convective", cen["A"]["stratconv"]),
        ("Nearest Centroid (x_A)", "Rain/No-Rain", cen["A"]["rain"]),
        ("Nearest Centroid (x_B)", "Four-class", cen["B"]["fourclass"]),
        ("Nearest Centroid (x_B)", "Stratiform/Convective", cen["B"]["stratconv"]),
        ("Nearest Centroid (x_B)", "Rain/No-Rain", cen["B"]["rain"]),
    ]
    csv_rows: list[dict[str, Any]] = []
    tex_rows: list[list[str]] = []
    for model_name, task_name, block in entries:
        f_res = block["full_split"]
        b_res = block["buffered_gt_72h"]
        csv_rows.append(
            {
                "baseline": model_name,
                "task": task_name,
                "full_acc": round(f_res["accuracy"], 4),
                "buffered_acc": round(b_res["accuracy"], 4),
                "full_macro_f1": round(f_res["macro_f1"], 4),
                "buffered_macro_f1": round(b_res["macro_f1"], 4),
                "delta_macro_f1": round(b_res["macro_f1"] - f_res["macro_f1"], 4),
            }
        )
        tex_rows.append(
            [
                _tex_escape(model_name),
                task_name,
                f"{f_res['accuracy']:.4f}",
                f"{b_res['accuracy']:.4f}",
                f"{f_res['macro_f1']:.4f}",
                f"{b_res['macro_f1']:.4f}",
                f"{b_res['macro_f1'] - f_res['macro_f1']:+.4f}",
            ]
        )
    _write_csv(
        tables_dir / "table4_domain_baselines_sensitivity.csv",
        ["baseline", "task", "full_acc", "buffered_acc", "full_macro_f1", "buffered_macro_f1", "delta_macro_f1"],
        csv_rows,
    )
    _write_latex_table(
        tables_dir / "table4_domain_baselines_sensitivity.tex",
        "Deterministic meteorological pixel baselines on the full test split (2,197 patches) vs. Option A $>72$\\,h buffered sensitivity subset (2,159 patches; 38 boundary patches excluded).",
        "tab:domain_sensitivity",
        "llccccc",
        ["Baseline", "Classification Task", "Full Acc.", "$>72$h Acc.", "Full Macro F1", "$>72$h Macro F1", "$\\Delta$ F1"],
        tex_rows,
        escape_cells=False,
    )


def _save_figure(fig: plt.Figure, out_stem: Path) -> None:
    out_stem.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_stem.with_suffix(".png"), dpi=300, bbox_inches="tight")
    fig.savefig(out_stem.with_suffix(".pdf"), bbox_inches="tight")
    plt.close(fig)


def _build_fig1_architecture(figures_dir: Path) -> None:
    fig, ax = plt.subplots(figsize=(11.8, 3.5))
    ax.set_xlim(0, 11.8)
    ax.set_ylim(0, 3.5)
    ax.axis("off")

    boxes = [
        (0.20, 0.80, 2.00, 1.95, "#E8EEF5", "#2B5B84", "1. External Sources\n(Read-Only)", "INSAT-3D/3DR .npz/.h5\nGPM 2A-Ku .hdf5\nmanifest.csv (-99 mask)"),
        (2.55, 0.80, 2.05, 1.95, "#EAF4EC", "#2E7D32", "2. Deterministic Audits\n& Leakage Gates", "x_A / x_B normalization\n11 scene pairs <72h\nOption A >72h filter"),
        (4.95, 0.80, 2.05, 1.95, "#FFF4E5", "#B26A00", "3. 25-Task Contracts\n& Human Gate", "5 families (DD..SV)\n25/25 study references\napproved before runs"),
        (7.35, 1.92, 2.05, 1.25, "#F3E8F7", "#6A1B9A", "4a. Single-Agent", "1 sequential req/task\nqwen3:8b, 384 cap, JSON"),
        (7.35, 0.35, 2.05, 1.25, "#FCE8EC", "#AD1457", "4b. Multi-Agent", "Specialists -> Coordinator\n-> Verifier (<=5 req/task)"),
        (9.75, 0.80, 1.90, 1.95, "#E6F4F1", "#00695C", "5. Provenance &\nPaired Inference", "run_manifest (SHA-256)\n50/50 replay | claims=[]\nBootstrap + Holm (a=.05)"),
    ]
    for x, y, w, h, fc, ec, title, body in boxes:
        rect = mpatches.FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.08", facecolor=fc, edgecolor=ec, linewidth=1.5
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 0.16, title, ha="center", va="top", fontsize=8.8, fontweight="bold", color=ec)
        ax.text(x + w / 2, y + h * 0.30, body, ha="center", va="center", fontsize=7.6, color="#222222")

    arrows = [
        ((2.26, 1.78), (2.49, 1.78)),
        ((4.66, 1.78), (4.89, 1.78)),
        ((7.06, 2.20), (7.29, 2.50)),
        ((7.06, 1.35), (7.29, 1.00)),
        ((9.46, 2.50), (9.69, 2.15)),
        ((9.46, 1.00), (9.69, 1.40)),
    ]
    for start, end in arrows:
        ax.annotate("", xy=end, xytext=start, arrowprops=dict(arrowstyle="->", lw=1.4, color="#444444"))

    ax.set_title("MetAgentBench End-to-End Controlled Benchmarking Pipeline", fontsize=10.8, fontweight="bold", pad=6)
    _save_figure(fig, figures_dir / "fig1_architecture_pipeline")


def _build_fig2_family(family_rows: list[dict[str, Any]], figures_dir: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.4))
    x = np.arange(len(family_rows))
    width = 0.21
    labels = [r["family"] for r in family_rows]

    s_prov = [r["single_provenance"] for r in family_rows]
    m_prov = [r["multi_provenance"] for r in family_rows]
    s_cit = [r["single_citation"] for r in family_rows]
    m_cit = [r["multi_citation"] for r in family_rows]

    ax1.bar(x - 1.5 * width, s_prov, width, label="Single Provenance", color="#4C72B0")
    ax1.bar(x - 0.5 * width, m_prov, width, label="Multi Provenance", color="#1F4E78")
    ax1.bar(x + 0.5 * width, s_cit, width, label="Single Citation Rate", color="#DD8452")
    ax1.bar(x + 1.5 * width, m_cit, width, label="Multi Citation Rate", color="#B84B14")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontweight="bold")
    ax1.set_ylim(0.50, 1.18)
    ax1.set_ylabel("Mean Score (0.0 - 1.0)")
    ax1.set_title("(a) Provenance & Source Citation by Family")
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.legend(loc="upper center", ncol=2, fontsize=7.6, framealpha=0.95)

    s_ptok = np.array([r["single_prompt_tokens"] for r in family_rows]) / 1000.0
    s_etok = np.array([r["single_eval_tokens"] for r in family_rows]) / 1000.0
    m_ptok = np.array([r["multi_prompt_tokens"] for r in family_rows]) / 1000.0
    m_etok = np.array([r["multi_eval_tokens"] for r in family_rows]) / 1000.0

    bw = 0.34
    ax2.bar(x - bw / 2, s_ptok, bw, label="Single Prompt", color="#76A5AF")
    ax2.bar(x - bw / 2, s_etok, bw, bottom=s_ptok, label="Single Generated", color="#134F5C")
    ax2.bar(x + bw / 2, m_ptok, bw, label="Multi Prompt", color="#E69F9F")
    ax2.bar(x + bw / 2, m_etok, bw, bottom=m_ptok, label="Multi Generated", color="#990000")
    for idx, row in enumerate(family_rows):
        total_m = (row["multi_total_tokens"]) / 1000.0
        ax2.text(idx + bw / 2, total_m + 0.6, f"{row['token_ratio']:.2f}x", ha="center", va="bottom", fontsize=8.0, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontweight="bold")
    ax2.set_ylim(0, 31)
    ax2.set_ylabel("Total Tokens per 5-Task Family (Thousands)")
    ax2.set_title("(b) Token Overhead by Family (Overall 3.96x)")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.legend(loc="upper right", fontsize=7.6, ncol=2, framealpha=0.92)

    fig.tight_layout()
    _save_figure(fig, figures_dir / "fig2_family_tokens_vs_metrics")


def _build_fig3_bootstrap_ablation(
    study: dict[str, Any],
    pilot: dict[str, Any],
    pilot_prov: dict[str, Any],
    figures_dir: Path,
) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.1))
    comps = study["inferential_comparison"]["comparisons"]
    y = np.arange(len(PRIMARY_METRICS))
    diffs = [comps[m]["mean_diff_b_minus_a"] for m in PRIMARY_METRICS]
    ci_lows = [diffs[i] - comps[m]["ci_percentile_95"][0] for i, m in enumerate(PRIMARY_METRICS)]
    ci_highs = [comps[m]["ci_percentile_95"][1] - diffs[i] for i, m in enumerate(PRIMARY_METRICS)]

    ax1.axvline(0.0, color="#444444", linestyle="--", linewidth=1.1)
    ax1.errorbar(diffs, y, xerr=[ci_lows, ci_highs], fmt="o", color="#1F4E78", ecolor="#1F4E78", capsize=4, elinewidth=1.8)
    for i, m in enumerate(PRIMARY_METRICS):
        hp = comps[m]["holm_adjusted_p"]
        ax1.text(0.072, i, f"p_Holm={hp:.3f}", va="center", fontsize=8.0, color="#222222")
    ax1.set_yticks(y)
    ax1.set_yticklabels([PRIMARY_LABELS[m] for m in PRIMARY_METRICS])
    ax1.invert_yaxis()
    ax1.set_xlim(-0.125, 0.145)
    ax1.set_xlabel("Paired Mean Difference (multi_agent - single_agent)")
    ax1.set_title("(a) Paired Bootstrap 95% CIs & Holm Correction (N=25)")
    ax1.grid(axis="x", linestyle="--", alpha=0.35)

    p_s = pilot["arms"]["single_agent"]["workflow_metrics"]
    p_m = pilot["arms"]["multi_agent"]["workflow_metrics"]
    s_s = study["arms"]["single_agent"]["workflow_metrics"]
    s_m = study["arms"]["multi_agent"]["workflow_metrics"]
    s_pv = study["provenance_validation"]

    cats = ["Deliverable\nCompleteness", "Replayable\nProvenance", "Limitation\nQuality (Single)", "Limitation\nQuality (Multi)"]
    pilot_vals = [
        p_s["artifact_completeness"]["mean"],
        pilot_prov["fully_replayable_count"] / pilot_prov["row_count"],
        p_s["limitation_quality"]["mean"],
        p_m["limitation_quality"]["mean"],
    ]
    study_vals = [
        s_s["artifact_completeness"]["mean"],
        s_pv["fully_replayable_count"] / s_pv["row_count"],
        s_s["limitation_quality"]["mean"],
        s_m["limitation_quality"]["mean"],
    ]
    x2 = np.arange(len(cats))
    bw = 0.34
    ax2.bar(x2 - bw / 2, pilot_vals, bw, label="5-Task Pilot (Pre-Contract)", color="#C97B63")
    ax2.bar(x2 + bw / 2, study_vals, bw, label="25-Task Study (Contracted)", color="#2E7D32")
    for i, (pv, sv) in enumerate(zip(pilot_vals, study_vals)):
        ax2.text(i - bw / 2, pv + 0.02, f"{pv:.2f}", ha="center", va="bottom", fontsize=7.6)
        ax2.text(i + bw / 2, sv + 0.02, f"{sv:.2f}", ha="center", va="bottom", fontsize=7.6)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(cats, fontsize=8.3)
    ax2.set_ylim(0, 1.24)
    ax2.set_ylabel("Mean Rate / Score (0.0 - 1.0)")
    ax2.set_title("(b) Contract Engineering Gain: Pilot vs. Full Study")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.legend(loc="upper center", ncol=2, fontsize=7.8, framealpha=0.95)

    fig.tight_layout()
    _save_figure(fig, figures_dir / "fig3_bootstrap_and_pilot_ablation")


def build_all_paper_artifacts(project_root: str | Path, output_root: str | Path | None = None) -> dict[str, Any]:
    """Generate all IEEE SPACE 2027 tables and figures from verified catalog JSON files."""
    root = Path(project_root)
    out = Path(output_root) if output_root is not None else root / "paper"
    tables_dir = out / "tables"
    figures_dir = out / "figures"

    catalog = root / "data" / "catalog"
    study = _read_json(catalog / "study_comparison_report.json")
    pilot = _read_json(catalog / "model_backed_comparison_report.json")
    pilot_prov = _read_json(catalog / "replay_provenance_audit.json")
    split_sens = _read_json(catalog / "split_sensitivity_baseline.json")

    family_rows = compute_family_summary(study)
    _build_table1(study, tables_dir)
    _build_table2(family_rows, study, tables_dir)
    _build_table3(pilot, study, pilot_prov, tables_dir)
    _build_table4(split_sens, tables_dir)

    _build_fig1_architecture(figures_dir)
    _build_fig2_family(family_rows, figures_dir)
    _build_fig3_bootstrap_ablation(study, pilot, pilot_prov, figures_dir)

    table_files = sorted(str(p.relative_to(out)) for p in tables_dir.glob("*"))
    figure_files = sorted(str(p.relative_to(out)) for p in figures_dir.glob("*"))
    return {
        "output_root": str(out),
        "table_count": len(table_files),
        "figure_count": len(figure_files),
        "table_files": table_files,
        "figure_files": figure_files,
        "family_count": len(family_rows),
        "ground_truth_status": study["ground_truth_status"],
    }
