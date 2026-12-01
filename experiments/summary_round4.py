import glob
import json
import os
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, ".")
from larm.stats import ci95

R5 = "results_rev5"
P8 = ["sp", "ecmp", "urm", "larm", "greedy", "sp_retry", "larm_retry", "larm2"]
NAMHA = {"sp": "SP", "ecmp": "ECMP", "urm": "URM", "larm": "LA-RM", "greedy": "Greedy", "sp_retry": "SP+R",
         "larm_retry": "LA-RM+R", "larm2": "LA-RM2", "greedy_poll": "Greedy (poll)"}


def bargozari(nam):
    p = os.path.join(R5, f"{nam}.json")
    return json.load(open(p))["rows"] if os.path.exists(p) else None


def goruh(radifha, kelidha, meghdar="admission"):
    g = defaultdict(dict)
    for r in radifha:
        g[tuple(r[k] for k in kelidha)][r["seed"]] = r[meghdar]
    return g


def sabet_ghabli(topolozhi, harif, bodje):
    khoruji = {}
    for f in sorted(glob.glob("results_rev*/*.json")):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        if d.get("topo") != topolozhi or d.get("adversary", "adaptive") != harif or d.get("candidates", "yen") != "yen":
            continue
        if "policies" not in d:
            continue
        for p, v in d["policies"].items():
            e = v.get(str(bodje)) if isinstance(v, dict) else None
            if isinstance(e, dict) and "adm_runs" in e and p not in khoruji:
                khoruji[p] = e["adm_runs"]
    return khoruji


def _jadval_masiryabi(radifha, barchasbha, sabet_ham):
    khoruji = {}
    kelid = ("tag", "topo", "budget", "policy")
    paziresh = goruh(radifha, kelid)
    hamle = goruh(radifha, kelid, "atk_on_target")
    kharej = goruh(radifha, kelid, "atk_off")
    talash = goruh(radifha, kelid, "atk_attempts")
    halatha = sorted({(r["topo"], r["budget"]) for r in radifha})
    for barchasb, harif in barchasbha:
        for topolozhi, b in halatha:
            sabet = sabet_ghabli(topolozhi, "adaptive", b) if barchasb in sabet_ham else None
            khat = []
            for p in P8:
                a = paziresh[(barchasb, topolozhi, b, p)]
                k = hamle[(barchasb, topolozhi, b, p)]
                v = [a[s] for s in sorted(a)]
                e = {"admission": ci95(v), "atk_on_target": ci95([k[s] for s in sorted(k)], scale=1.0, nd=1),
                     "adm_runs": v}
                if talash[(barchasb, topolozhi, b, p)]:
                    e["off_share"] = round(sum(kharej[(barchasb, topolozhi, b, p)].values()) /
                                           max(1, sum(talash[(barchasb, topolozhi, b, p)].values())), 3)
                if sabet and p in sabet:
                    d = [x - y for x, y in zip(v, sabet[p])]
                    e["minus_pinned"] = ci95(d, scale=100.0, nd=1)
                    e["pinned"] = ci95(sabet[p])
                khoruji[f"{barchasb}|{topolozhi}|{b}|{p}"] = e
                ezafe = f" d{e['minus_pinned'][0]:+.1f}" if "minus_pinned" in e else ""
                khat.append(f"{NAMHA[p]} {100 * e['admission'][0]:.1f} ({e['atk_on_target'][0]:.0f}){ezafe}")
            print(f"{barchasb:8s} {harif:8s} {topolozhi:8s} {b:5d}: " + " | ".join(khat))
    return khoruji


def masiryabi_shode(S):
    radifha = bargozari("routed")
    if radifha is None:
        return
    print("== routed attack flows: admission % (attack rules on target) ==")
    S["routed"] = _jadval_masiryabi(radifha, (("routed", "adaptive"), ("routed_u", "aware"), ("pin", "aware")),
                                    ("routed",))


def yadgir(S):
    radifha = bargozari("routed_learn")
    if radifha is None:
        return
    print("== routed attack flows, attacker reusing the pairs that reached the target ==")
    S["routed_learn"] = _jadval_masiryabi(radifha, (("routed_learn", "adaptive"),), ("routed_learn",))


def pishbini(S):
    radifha = bargozari("routed_predict")
    if radifha is None:
        return
    print("== routed attack flows, attacker that knows the policy and the tables ==")
    S["routed_predict"] = _jadval_masiryabi(radifha, (("routed_predict", "adaptive"),), ("routed_predict",))


def tanzimshode(S):
    radifha = bargozari("tuned")
    if radifha is None:
        return
    shekafha = json.load(open("results_rev4/gaps.json"))
    paziresh = goruh(radifha, ("tag",))
    meghdarha = []
    for r in shekafha["settings"]:
        kelid = f"{r['topology']}|{r['candidates']}|{r['adversary']}|{r['budget']}"
        ejraha = paziresh.get((kelid,))
        if not ejraha:
            print("missing", kelid)
            continue
        t = 100.0 * sum(ejraha.values()) / len(ejraha)
        behtarin = max(r["admission"].values())
        meghdarha.append({"setting": kelid, "tuned": round(t, 3), "gap_tuned": round(t - behtarin, 3),
                          "gap_larm2": r["gap"]["larm2"], "gap_larm_retry": r["gap"]["larm_retry"],
                          "larm2_minus_tuned": round(r["admission"]["larm2"] - t, 3)})
    g = np.array([v["gap_tuned"] for v in meghdarha])
    d = np.array([v["larm2_minus_tuned"] for v in meghdarha])
    bad = meghdarha[int(g.argmin())]
    S["tuned"] = {"settings": len(meghdarha), "mean_gap": round(float(g.mean()), 2),
                  "worst_gap": round(float(g.min()), 2), "worst_at": bad["setting"],
                  "best_or_tied": int((g > -0.05).sum()),
                  "larm2_minus_tuned_mean": round(float(d.mean()), 2),
                  "larm2_minus_tuned_min": round(float(d.min()), 2), "larm2_minus_tuned_max": round(float(d.max()), 2),
                  "larm2_better": int((d > 0.05).sum()), "rows": meghdarha}
    print("== LA-RM+R at a=0.4, d0=0 over the settings ==")
    print({k: v for k, v in S["tuned"].items() if k != "rows"})
    ab = [v for v in meghdarha if v["setting"].startswith("abilene|yen|adaptive|800")]
    if ab:
        print("abilene 800:", ab)


def tarkibi(S):
    radifha = bargozari("combined")
    if radifha is None:
        return
    radifha = radifha + (bargozari("combined_sweep") or [])
    khoruji = {}
    kelid = ("tag", "topo", "adversary", "budget", "policy")
    paziresh = goruh(radifha, kelid)
    ekhraj = goruh(radifha, kelid, "benign_evicted")
    erae = goruh(radifha, kelid, "benign_offered")
    ekhraje_hamle = goruh(radifha, kelid, "atk_evicted")
    print("== detector eviction combined with routing: admission % [benign evicted per 100 offered] ==")
    for topolozhi, harif, b in sorted({(r["topo"], r["adversary"], r["budget"]) for r in radifha}):
        for barchasb in ("det=None", "det=(0.3, 0.02)", "det=(0.5, 0.02)", "det=(0.7, 0.02)", "det=(0.9, 0.02)"):
            khat = []
            for p in ("sp", "greedy", "sp_retry", "larm2"):
                k = (barchasb, topolozhi, harif, b, p)
                a = paziresh.get(k)
                if not a:
                    continue
                v = [a[s] for s in sorted(a)]
                charkhesh = [ekhraj[k][s] / max(1, erae[k][s]) for s in sorted(a)]
                e = {"admission": ci95(v), "adm_runs": v, "benign_evicted": ci95(charkhesh),
                     "atk_evicted": ci95([ekhraje_hamle[k][s] for s in sorted(a)], scale=1.0, nd=0)}
                khoruji["|".join(map(str, k))] = e
                khat.append(f"{NAMHA[p]} {100 * e['admission'][0]:.1f} [{100 * e['benign_evicted'][0]:.1f}]")
            print(f"{topolozhi:8s} {harif:8s} {b:5d} {barchasb:16s}: " + " | ".join(khat))
    S["combined"] = khoruji


def masire_digar(S):
    radifha = bargozari("detour")
    if radifha is None:
        return
    tahlil = json.load(open(os.path.join(R5, "tahlil.json"))).get("detour", {})
    paziresh = goruh(radifha, ("adversary", "topo", "budget", "policy"))
    dojoft = goruh([r for r in radifha if "two_full_share" in r], ("adversary", "topo", "budget", "policy"),
                   "two_full_share")
    jofthaye = defaultdict(lambda: defaultdict(int))
    for r in radifha:
        if r.get("target_pair"):
            jofthaye[(r["topo"], r["budget"], r["policy"])]["-".join(r["target_pair"])] += 1
    khoruji = {}
    print("== attacker that fills the hub and then the busiest other switch: admission % (detour minus adaptive) ==")
    for topolozhi, b in sorted({(r["topo"], r["budget"]) for r in radifha}):
        u_ha = tahlil.get(topolozhi, {}).get("u_pairs", {})
        khat = []
        for p in P8:
            a = paziresh[("adaptive", topolozhi, b, p)]
            d = paziresh[("detour", topolozhi, b, p)]
            tokhmha = sorted(set(a) & set(d))
            fargh = ci95([d[t] - a[t] for t in tokhmha])
            jft = jofthaye[(topolozhi, b, p)]
            u_vazni = sum(c * u_ha[j] for j, c in jft.items() if j in u_ha) / max(1, sum(
                c for j, c in jft.items() if j in u_ha))
            dj = [v for v in dojoft[("detour", topolozhi, b, p)].values() if v is not None]
            khoruji[f"{topolozhi}|{b}|{p}"] = {"adaptive": ci95([a[t] for t in tokhmha]),
                                               "detour": ci95([d[t] for t in tokhmha]), "diff": fargh,
                                               "two_full": round(sum(dj) / len(dj), 3) if dj else None,
                                               "pairs": dict(sorted(jft.items(), key=lambda x: -x[1])[:3]),
                                               "u_pair_mean": round(u_vazni, 4),
                                               "bound": round(1 - u_vazni, 4)}
            khat.append(f"{NAMHA[p]} {100 * ci95([d[t] for t in tokhmha])[0]:.1f} ({100 * fargh[0]:+.1f})")
        print(f"{topolozhi:8s} {b:5d}: " + " | ".join(khat))
    S["detour"] = khoruji


def jofti(S):
    radifha = bargozari("joint")
    if radifha is None:
        return
    masire_digar_radifha = bargozari("detour") or []
    paziresh = goruh(radifha, ("topo", "budget", "policy"))
    paye = goruh([r for r in masire_digar_radifha if r["adversary"] == "adaptive"], ("topo", "budget", "policy"))
    digar = goruh([r for r in masire_digar_radifha if r["adversary"] == "detour"], ("topo", "budget", "policy"))
    khoruji = {}
    print("== joint adversary: pair with the largest u(F), admission % (minus adaptive, minus detour) and 1-u ==")
    for topolozhi, b in sorted({(r["topo"], r["budget"]) for r in radifha}):
        jft = {tuple(r["target_pair"]) for r in radifha if r["topo"] == topolozhi and r["budget"] == b}
        u = [r["pair_u"] for r in radifha if r["topo"] == topolozhi and r["budget"] == b][0]
        khat = []
        for p in P8:
            a = paziresh[(topolozhi, b, p)]
            tokhmha = sorted(a)
            e = {"admission": ci95([a[t] for t in tokhmha]), "pair_u": u, "pairs": sorted("-".join(j) for j in jft),
                 "two_full": round(sum(r["two_full_share"] for r in radifha if r["topo"] == topolozhi
                                       and r["budget"] == b and r["policy"] == p) / len(tokhmha), 3)}
            if (topolozhi, b, p) in paye:
                e["minus_adaptive"] = ci95([a[t] - paye[(topolozhi, b, p)][t] for t in tokhmha])
            if (topolozhi, b, p) in digar:
                e["minus_detour"] = ci95([a[t] - digar[(topolozhi, b, p)][t] for t in tokhmha])
            khoruji[f"{topolozhi}|{b}|{p}"] = e
            khat.append(f"{NAMHA[p]} {100 * e['admission'][0]:.1f}")
        print(f"{topolozhi:8s} {b:5d} pair {sorted(jft)} 1-u {100 * (1 - u):.1f}: " + " | ".join(khat))
    S["joint"] = khoruji


def adalat(S):
    radifha = bargozari("adalat")
    if radifha is None:
        return
    khoruji = {}
    print("== who loses: admission %, flow share of pairs below half, Jain index over pairs with >= 20 flows ==")
    for topolozhi, b, harif in sorted({(r["topo"], r["budget"], r["adversary"]) for r in radifha}):
        khat = []
        for p in P8:
            erae, gom = defaultdict(int), defaultdict(int)
            for r in radifha:
                if r["topo"] == topolozhi and r["budget"] == b and r["adversary"] == harif and r["policy"] == p:
                    for s_, d_, e, g in r["pair_flows"]:
                        erae[(s_, d_)] += e
                        gom[(s_, d_)] += g
            kol = sum(erae.values())
            gorosne = sum(erae[k] for k in erae if 1 - gom[k] / erae[k] < 0.5) / kol
            x = [1 - gom[k] / erae[k] for k in erae if erae[k] >= 20]
            jain = sum(x) ** 2 / (len(x) * sum(v * v for v in x)) if x else None
            khoruji[f"{topolozhi}|{harif}|{b}|{p}"] = {"admission": round(1 - sum(gom.values()) / kol, 4),
                                                     "starved_share": round(gorosne, 4),
                                                     "jain": round(jain, 4) if jain else None, "pairs": len(x)}
            khat.append(f"{NAMHA[p]} {100 * (1 - sum(gom.values()) / kol):.1f}/{100 * gorosne:.1f}/{jain:.3f}")
        print(f"{topolozhi:8s} {harif:8s} {b:5d}: " + " | ".join(khat))
    S["adalat"] = khoruji


def ba_paye(S, nam, onvan, siasatha=None):
    radifha = bargozari(nam)
    if radifha is None:
        return
    khoruji = {}
    paziresh = goruh(radifha, ("topo", "budget", "tag", "policy"))
    print(f"== {onvan}: admission % (paired difference from the setting of the paper) ==")
    for topolozhi, b, barchasb in sorted({(r["topo"], r["budget"], r["tag"]) for r in radifha}, key=str):
        paye = sabet_ghabli(topolozhi, "adaptive", b)
        khat = []
        for p in (siasatha or P8):
            a = paziresh.get((topolozhi, b, barchasb, p))
            if not a:
                continue
            tokhmha = sorted(a)
            e = {"admission": ci95([a[t] for t in tokhmha])}
            if p in paye and len(paye[p]) >= len(tokhmha):
                e["minus_paper"] = ci95([a[t] - paye[p][t] for t in tokhmha])
                e["paper"] = ci95([paye[p][t] for t in tokhmha])
            khoruji[f"{topolozhi}|{b}|{barchasb}|{p}"] = e
            khat.append(f"{NAMHA[p]} {100 * e['admission'][0]:.1f}"
                        + (f" ({100 * e['minus_paper'][0]:+.1f})" if "minus_paper" in e else ""))
        print(f"{topolozhi:8s} {b:5d} {barchasb:14s}: " + " | ".join(khat))
    S[nam] = khoruji


def sade(S, nam, kelidha, onvan, siasatha=None):
    radifha = bargozari(nam)
    if radifha is None:
        return
    khoruji = {}
    paziresh = goruh(radifha, kelidha + ("policy",))
    print(f"== {onvan} ==")
    for k in sorted({tuple(r[x] for x in kelidha) for r in radifha}, key=str):
        list_siasat = siasatha or [p for p in P8 + ["greedy_poll"] if (k + (p,)) in paziresh]
        khat = []
        for p in list_siasat:
            a = paziresh.get(k + (p,))
            if not a:
                continue
            v = [a[s] for s in sorted(a)]
            khoruji["|".join(map(str, k + (p,)))] = {"admission": ci95(v), "adm_runs": v}
            khat.append(f"{NAMHA[p]} {100 * ci95(v)[0]:.1f}")
        print(" ".join(map(str, k)), ": " + " | ".join(khat))
    S[nam] = khoruji
    return radifha


def linkha(S):
    radifha = bargozari("links")
    if radifha is None:
        return
    khoruji = {}
    bar = goruh(radifha, ("topo", "budget", "policy"), "link_max")
    print("== busiest link: mean active benign flows (ratio to SP without attack) ==")
    for topolozhi, b in sorted({(r["topo"], r["budget"]) for r in radifha}):
        paye = sum(bar[(topolozhi, 0, "sp")].values()) / len(bar[(topolozhi, 0, "sp")])
        khat = []
        for p in P8:
            v = [bar[(topolozhi, b, p)][s] for s in sorted(bar[(topolozhi, b, p)])]
            khoruji[f"{topolozhi}|{b}|{p}"] = {"link_max": ci95(v, scale=1.0, nd=1),
                                               "ratio_sp0": round(sum(v) / len(v) / paye, 3)}
            khat.append(f"{NAMHA[p]} {sum(v) / len(v):.0f} ({sum(v) / len(v) / paye:.2f})")
        print(f"{topolozhi:8s} {b:5d}: " + " | ".join(khat))
    S["links"] = khoruji


def main():
    kodam = sys.argv[1:] or ["routed", "routed_learn", "routed_predict", "tuned", "combined", "divbc", "sampling", "sampling_full",
                             "retarget", "epoch", "hetero", "links", "detour", "joint", "adalat", "kohne", "dasteh",
                             "bikari"]
    masir = os.path.join(R5, "summary.json")
    S = json.load(open(masir)) if os.path.exists(masir) else {}
    for w in kodam:
        if w == "routed":
            masiryabi_shode(S)
        elif w == "routed_learn":
            yadgir(S)
        elif w == "routed_predict":
            pishbini(S)
        elif w == "tuned":
            tanzimshode(S)
        elif w == "combined":
            tarkibi(S)
        elif w == "divbc":
            sade(S, "divbc", ("topo", "budget"), "diverse sets ranked by betweenness, adaptive adversary")
        elif w == "sampling":
            sade(S, "sampling", ("topo", "tag"), "carriers: independent samples per seed, 600 rules")
        elif w == "sampling_full":
            sade(S, "sampling_full", ("topo", "tag"), "carriers: full demand matrices, 600 rules")
        elif w == "retarget":
            sade(S, "retarget", ("topo", "budget", "tag"), "adaptive adversary retargeting faster")
        elif w == "epoch":
            sade(S, "epoch", ("topo", "budget", "tag"), "epoch (poll interval) length")
        elif w == "hetero":
            sade(S, "hetero", ("topo", "budget"), "capacities uniform in 500..1500")
        elif w == "links":
            linkha(S)
        elif w == "detour":
            masire_digar(S)
        elif w == "joint":
            jofti(S)
        elif w == "adalat":
            adalat(S)
        elif w == "kohne":
            ba_paye(S, "kohne", "several controllers with stale counts of the other domains", ["greedy", "sp_retry"])
        elif w == "dasteh":
            ba_paye(S, "dasteh", "batch arrivals with mean batch size 4")
        elif w == "bikari":
            ba_paye(S, "bikari", "idle timeouts of 5 and 20 s", ["sp", "greedy", "sp_retry", "larm2"])
    json.dump(S, open(masir, "w"), indent=1)


if __name__ == "__main__":
    main()
