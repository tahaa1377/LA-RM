import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ".")
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from figures_rev import MOSHAKHASATE_SIASAT, KOTAH, FARADADE_KHALI, style_axes

R5 = "results_rev5"
CHAHAR = ["sp", "greedy", "sp_retry", "larm2"]


def _bargozari(nam):
    p = os.path.join(R5, f"{nam}.json")
    return json.load(open(p)) if os.path.exists(p) else None


def _nam_gere(G, n):
    nam = G.nodes[n].get("name", str(n))
    return " ".join(nam.split("_")[1:]) if "_" in nam else nam


def _dastan(ax, siasatha, **kw):
    hs = []
    for p in siasatha:
        bargasb, sotoon, mk, ls = MOSHAKHASATE_SIASAT[p]
        hs.append(Line2D([0], [0], color=sotoon, marker=mk, ls=ls, lw=1.1, ms=5 if mk == "*" else 4,
                         markeredgecolor="white", markeredgewidth=0.5, label=KOTAH[p]))
    return hs


def shekl_bar_detour(khoroji, tokhmha=10):
    import tahlil_round4 as t
    from larm.instances import seed_instance
    from larm import Sim
    jam = {}
    G0 = None
    hub = None
    for tokhm in range(tokhmha):
        G, taghaza, f = seed_instance("abilene", tokhm)
        G0 = G
        s = Sim(G, taghaza, "sp", zarfiat=1000, maghyase_nerkh=40 * f, ofogh=1, garmkardan=0,
                tokhm=tokhm, hadde_aksare_keshidegi=2.5, hamlegar="none", ghavanine_hamle=0)
        L = s.dur_median * math.exp(s.dur_sigma ** 2 / 2) + s.idle
        bar0, _ = t._bar_pas_az(s, set(), "sp")
        hub = max(G.nodes(), key=lambda n: bar0[n])
        b_sp, _ = t._bar_pas_az(s, {hub}, "sp")
        b_spr, _ = t._bar_pas_az(s, {hub}, "spr")
        for n in G.nodes():
            if n == hub:
                continue
            v = jam.setdefault(n, [0.0, 0.0, 0.0])
            v[0] += L * bar0[n] / tokhmha
            v[1] += L * b_sp[n] / tokhmha
            v[2] += L * b_spr[n] / tokhmha
    gereha = sorted(jam, key=lambda n: -jam[n][2])[:6]
    fig, ax = plt.subplots(figsize=(3.5, 1.42))
    x = np.arange(len(gereha))
    pahna = 0.26
    rangha = ["#b7b5ae", MOSHAKHASATE_SIASAT["sp"][1], MOSHAKHASATE_SIASAT["sp_retry"][1]]
    barchasbha = ["No attack", f"SP, {_nam_gere(G0, hub)} full", f"SP+R, {_nam_gere(G0, hub)} full"]
    for j in range(3):
        ax.bar(x + (j - 1) * pahna, [jam[n][j] for n in gereha], pahna, color=rangha[j], label=barchasbha[j],
               edgecolor="white", linewidth=0.4)
    ax.set_xticks(x)
    ax.set_xticklabels([_nam_gere(G0, n) for n in gereha], rotation=14, ha="right", fontsize=6.4)
    ax.set_ylabel("Benign rules")
    style_axes(ax)
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.2), handlelength=1.0,
              columnspacing=0.9, fontsize=6.8)
    fig.tight_layout(pad=0.2)
    fig.savefig(f"{khoroji}/fig_detour_load.pdf", metadata=FARADADE_KHALI)
    plt.close(fig)
    return {_nam_gere(G0, n): [round(v, 1) for v in jam[n]] for n in gereha}


def shekl_kashef(khoroji):
    S = json.load(open(os.path.join(R5, "summary.json")))["combined"]
    panelha = [("Abilene, 800", "abilene|adaptive|800"), ("GEANT2012, 1100", "geant|adaptive|1100"),
               ("Fat-tree, edge, 1300", "fattree4|aware|1300")]
    recallha = [("None", 0.0), ("(0.3, 0.02)", 0.3), ("(0.5, 0.02)", 0.5), ("(0.7, 0.02)", 0.7), ("(0.9, 0.02)", 0.9)]
    fig, axs = plt.subplots(1, 3, figsize=(3.5, 1.5), sharey=True)
    for ax, (onvan, kelid) in zip(axs, panelha):
        t, harif, b = kelid.split("|")
        for p in CHAHAR:
            bargasb, sotoon, mk, ls = MOSHAKHASATE_SIASAT[p]
            y = [100 * S[f"det={r}|{t}|{harif}|{b}|{p}"]["admission"][0] for r, _ in recallha]
            ax.plot([x for _, x in recallha], y, color=sotoon, marker=mk, ls=ls, lw=1.0,
                    ms=4.5 if mk == "*" else 3.2, markeredgecolor="white", markeredgewidth=0.4)
        ax.set_title(onvan, fontsize=7)
        ax.set_xticks([0, 0.3, 0.5, 0.7, 0.9])
        ax.set_xticklabels(["0", ".3", ".5", ".7", ".9"])
        ax.set_xlabel("Recall")
        ax.set_ylim(38, 102)
        style_axes(ax)
    axs[0].set_ylabel("Admission, %")
    fig.legend(handles=_dastan(axs[0], CHAHAR), frameon=False, ncol=4, loc="upper center",
               bbox_to_anchor=(0.5, 1.02), handlelength=1.6, columnspacing=0.9)
    fig.tight_layout(pad=0.2, rect=(0, 0, 1, 0.88))
    fig.savefig(f"{khoroji}/fig_detector.pdf", metadata=FARADADE_KHALI)
    plt.close(fig)


def shekl_testbed(khoroji):
    T = json.load(open(os.path.join(R5, "testbed_r4.json")))
    hasht = ["sp", "ecmp", "urm", "larm", "greedy", "sp_retry", "larm_retry", "larm2"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(3.5, 1.6), gridspec_kw={"width_ratios": [1.25, 1.1]})
    x = np.arange(len(hasht))
    a1.bar(x - 0.2, [100 * T["event"][p]["admission_avoidable"][0] for p in hasht], 0.4,
           color="#2a78d6", label="Avoidable", edgecolor="white", linewidth=0.4)
    a1.bar(x + 0.2, [100 * T["event"][p]["admission_unavoidable"][0] for p in hasht], 0.4,
           color="#eda100", label="Other", edgecolor="white", linewidth=0.4)
    a1.set_xticks(x)
    a1.set_xticklabels([KOTAH[p] for p in hasht], rotation=55, ha="right", fontsize=6.3)
    a1.set_ylabel("Admission, %")
    a1.set_ylim(0, 122)
    a1.set_yticks([0, 25, 50, 75, 100])
    a1.set_title("Exact counts", fontsize=7)
    style_axes(a1)
    a1.legend(frameon=False, fontsize=6.3, loc="upper center", ncol=2, handlelength=1.0, columnspacing=0.8,
              bbox_to_anchor=(0.5, 1.02))
    halatha = [("Log.\npoll", "old_poll"), ("Log.\nexact", "event"), ("Enf.\npoll", "hard_poll"),
               ("Enf.\nexact", "hard_event"), ("Mem.\nexact", "refuse")]
    x2 = np.arange(len(halatha))
    sp = [100 * T[k]["sp"]["admission"][0] for _, k in halatha]
    oa = [100 * np.mean([T[k][p]["admission"][0] for p in ("greedy", "sp_retry", "larm2")]) for _, k in halatha]
    a2.bar(x2 - 0.2, sp, 0.4, color=MOSHAKHASATE_SIASAT["sp"][1], label="SP", edgecolor="white", linewidth=0.4)
    a2.bar(x2 + 0.2, oa, 0.4, color=MOSHAKHASATE_SIASAT["sp_retry"][1], label="Occupancy-aware",
           edgecolor="white", linewidth=0.4)
    a2.set_xticks(x2)
    a2.set_xticklabels([h for h, _ in halatha], fontsize=5.8)
    a2.set_ylim(50, 100)
    a2.set_title("All flows", fontsize=7)
    style_axes(a2)
    a2.legend(frameon=False, fontsize=6.3, loc="upper left", ncol=2, handlelength=1.0, columnspacing=0.6,
              bbox_to_anchor=(-0.02, 1.02))
    fig.tight_layout(pad=0.2, w_pad=0.6)
    fig.savefig(f"{khoroji}/fig_testbed.pdf", metadata=FARADADE_KHALI)
    plt.close(fig)


def shekl_joint(khoroji):
    S = json.load(open(os.path.join(R5, "summary.json")))
    if "joint" not in S or "detour" not in S:
        return None
    panelha = [("Fat-tree, 2600", "fattree4|2600"), ("Abilene, 1900", "abilene|1900"), ("GEANT2012, 1900", "geant|1900")]
    hamleha = [("Adapt.", "adaptive"), ("Detour", "detour"), ("Joint", "joint")]
    fig, axs = plt.subplots(1, 3, figsize=(3.5, 1.52), sharey=True)
    hadha = {}
    for ax, (onvan, kelid) in zip(axs, panelha):
        for p in CHAHAR:
            bargasb, sotoon, mk, ls = MOSHAKHASATE_SIASAT[p]
            y = [100 * S["detour"][f"{kelid}|{p}"]["adaptive"][0], 100 * S["detour"][f"{kelid}|{p}"]["detour"][0],
                 100 * S["joint"][f"{kelid}|{p}"]["admission"][0]]
            ax.plot(range(3), y, color=sotoon, marker=mk, ls=ls, lw=1.0, ms=4.5 if mk == "*" else 3.2,
                    markeredgecolor="white", markeredgewidth=0.4)
        had = 100 * (1 - S["joint"][f"{kelid}|greedy"]["pair_u"])
        hadha[kelid] = round(had, 1)
        ax.axhline(had, color="#52514e", lw=0.7, ls=(0, (2, 2)))
        ax.set_xticks(range(3))
        ax.set_xticklabels([h for h, _ in hamleha], fontsize=6.6)
        ax.set_xlim(-0.35, 2.35)
        ax.set_title(onvan, fontsize=7)
        style_axes(ax)
    axs[0].set_ylabel("Admission, %")
    hs = _dastan(axs[0], CHAHAR) + [Line2D([0], [0], color="#52514e", lw=0.7, ls=(0, (2, 2)), label="$1-u(F^*)$")]
    fig.legend(handles=hs, frameon=False, ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.02),
               handlelength=1.5, columnspacing=0.7, fontsize=6.6)
    fig.tight_layout(pad=0.2, rect=(0, 0, 1, 0.88))
    fig.savefig(f"{khoroji}/fig_joint.pdf", metadata=FARADADE_KHALI)
    plt.close(fig)
    return hadha


def shekl_adalat(khoroji):
    d = _bargozari("adalat")
    if d is None:
        return None
    panelha = [("Abilene, 800", "abilene", 800, "adaptive"), ("Fat-tree, edge, 1300", "fattree4", 1300, "aware")]
    fig, axs = plt.subplots(1, 2, figsize=(3.5, 1.48), sharey=True)
    for ax, (onvan, t, b, harif) in zip(axs, panelha):
        for p in CHAHAR:
            erae, gom = {}, {}
            for r in d["rows"]:
                if r["topo"] == t and r["budget"] == b and r["adversary"] == harif and r["policy"] == p:
                    for s_, d_, e, g in r["pair_flows"]:
                        erae[(s_, d_)] = erae.get((s_, d_), 0) + e
                        gom[(s_, d_)] = gom.get((s_, d_), 0) + g
            juftha = sorted(erae, key=lambda k: 1 - gom[k] / erae[k])
            x = [1 - gom[k] / erae[k] for k in juftha]
            w = np.cumsum([erae[k] for k in juftha]) / sum(erae.values())
            bargasb, sotoon, mk, ls = MOSHAKHASATE_SIASAT[p]
            ax.step([0] + [100 * v for v in x], [0] + list(w), where="post", color=sotoon, ls=ls, lw=1.1)
        ax.set_title(onvan, fontsize=7)
        ax.set_xlabel("Admission of a pair, %")
        ax.set_xlim(0, 101)
        style_axes(ax)
    axs[0].set_ylabel("Share of flows")
    hs = [Line2D([0], [0], color=MOSHAKHASATE_SIASAT[p][1], ls=MOSHAKHASATE_SIASAT[p][3], lw=1.1, label=KOTAH[p])
          for p in CHAHAR]
    fig.legend(handles=hs, frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.02),
               handlelength=1.8, columnspacing=0.9)
    fig.tight_layout(pad=0.2, rect=(0, 0, 1, 0.88))
    fig.savefig(f"{khoroji}/fig_fairness.pdf", metadata=FARADADE_KHALI)
    plt.close(fig)
    return True


def main():
    khoroji = sys.argv[1] if len(sys.argv) > 1 else "figs_rev5"
    kodam = sys.argv[2:] or ["bar_detour", "kashef", "testbed", "joint", "adalat"]
    os.makedirs(khoroji, exist_ok=True)
    natije = {}
    if "bar_detour" in kodam:
        natije["detour_load"] = shekl_bar_detour(khoroji)
    if "kashef" in kodam:
        shekl_kashef(khoroji)
    if "testbed" in kodam:
        shekl_testbed(khoroji)
    if "joint" in kodam:
        natije["joint_bound"] = shekl_joint(khoroji)
    if "adalat" in kodam:
        natije["adalat"] = shekl_adalat(khoroji)
    print(json.dumps(natije, indent=1))


if __name__ == "__main__":
    main()
