import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, ".")
from larm.instances import seed_instance
from larm import Sim

GARMKARDAN, UFOGH, HADDE_KESHIDEGI, ZARFIAT = 20, 110, 2.5, 1000
P8 = ["sp", "ecmp", "urm", "larm", "greedy", "sp_retry", "larm_retry", "larm2"]
NERKHHA = {"fattree4": 24, "uscarrier": 45, "cogentco": 55}
HADDE_AKSARE_OD = {"uscarrier": 1500, "cogentco": 1500}
POOSHE = "results_rev5"


def _nerkh(topolozhi):
    return NERKHHA.get(topolozhi, 40)


def _yek(kar):
    barchasb, topolozhi, siasat, bodje, tokhm, harif, kw, ezafe = kar
    G, taghaza, f = seed_instance(topolozhi, tokhm, max_ods=ezafe.get("max_ods", HADDE_AKSARE_OD.get(topolozhi)),
                                  tokhme_namoone=ezafe.get("tokhme_namoone"))
    kw = dict(kw)
    if ezafe.get("nahamgen"):
        rng = np.random.default_rng([tokhm, 9])
        kw["zarfiat"] = {n: int(rng.integers(500, 1501)) for n in G.nodes()}
    s = Sim(G, taghaza, siasat, zarfiat=kw.pop("zarfiat", ZARFIAT),
            maghyase_nerkh=ezafe.get("nerkh", _nerkh(topolozhi)) * f, ofogh=UFOGH, garmkardan=GARMKARDAN,
            tokhm=tokhm, hadde_aksare_keshidegi=HADDE_KESHIDEGI, hamlegar=harif if bodje else "none",
            ghavanine_hamle=bodje, **kw)
    r = s.run()
    r["n_ods"] = len(taghaza)
    return kar[:5] + (harif,), r


def _karha(nam):
    karha = []
    if nam == "routed":
        majmooeha = [("fattree4", [900, 1300]), ("abilene", [600, 800, 1100]), ("geant", [600, 800, 1100])]
        for halat, harif in (("routed", "adaptive"), ("routed_u", "aware"), ("pin", "aware")):
            for topolozhi, bodjeha in majmooeha:
                for b in bodjeha:
                    for p in P8:
                        for s in range(10):
                            karha.append((halat, topolozhi, p, b, s, harif, {"hamle_masiryabi": halat}, {}))
    elif nam in ("routed_learn", "routed_predict"):
        majmooeha = [("fattree4", [900, 1300]), ("abilene", [600, 800, 1100]), ("geant", [600, 800, 1100])]
        for topolozhi, bodjeha in majmooeha:
            for b in bodjeha:
                for p in P8:
                    for s in range(10):
                        karha.append((nam, topolozhi, p, b, s, "adaptive", {"hamle_masiryabi": nam}, {}))
    elif nam == "tuned":
        sys.path.insert(0, "experiments")
        from gap_summary import MAJMOOEHA, load
        dide = set()
        for topolozhi, kandidha, harif, l2f, fileha, mainf in MAJMOOEHA:
            meta = load(l2f)
            topo = meta["topo"]
            for b in meta["budgets"]:
                if b == 0 or (topo, kandidha, harif, b) in dide:
                    continue
                dide.add((topo, kandidha, harif, b))
                for s in range(meta["seeds"]):
                    karha.append((f"{topolozhi}|{kandidha}|{harif}|{b}", topo, "larm_retry", b, s, harif,
                                  {"la_kw": {"a": 0.4, "d0": 0.0}, "halate_kandid": kandidha},
                                  {"nerkh": meta["lam"]}))
    elif nam == "combined":
        majmooeha = [("fattree4", 1300, "adaptive"), ("fattree4", 1300, "aware"), ("abilene", 800, "adaptive"),
                     ("geant", 1100, "adaptive")]
        for topolozhi, b, harif in majmooeha:
            for kashef in (None, (0.5, 0.02), (0.9, 0.02)):
                for p in ("sp", "greedy", "sp_retry", "larm2"):
                    for s in range(10):
                        karha.append((f"det={kashef}", topolozhi, p, b, s, harif, {"kashef": kashef}, {}))
    elif nam == "detour":
        for topolozhi, bodjeha in (("fattree4", [1800, 2600]), ("abilene", [1300, 1900]), ("geant", [1300, 1900])):
            for b in bodjeha:
                for harif in ("adaptive", "detour"):
                    for p in P8:
                        for s in range(10):
                            karha.append((harif, topolozhi, p, b, s, harif, {}, {}))
    elif nam == "joint":
        for topolozhi, bodjeha in (("fattree4", [1800, 2600]), ("abilene", [1300, 1900]), ("geant", [1300, 1900])):
            for b in bodjeha:
                for p in P8:
                    for s in range(10):
                        karha.append(("joint", topolozhi, p, b, s, "joint", {}, {}))
    elif nam == "adalat":
        for topolozhi, b, harif in (("abilene", 800, "adaptive"), ("geant", 800, "adaptive"), ("fattree4", 1300, "adaptive"),
                                    ("abilene", 800, "aware"), ("fattree4", 1300, "aware")):
            for p in P8:
                for s in range(10):
                    karha.append((harif, topolozhi, p, b, s, harif, {"adalat": True}, {}))
    elif nam == "kohne":
        for topolozhi, b in (("abilene", 800), ("geant", 800), ("fattree4", 1300)):
            for dameha in (2, 4):
                for tau in (1, 5, 10):
                    for p in ("greedy", "sp_retry"):
                        for s in range(10):
                            karha.append((f"D={dameha},tau={tau}", topolozhi, p, b, s, "adaptive",
                                          {"kontrolerha": (dameha, tau)}, {}))
    elif nam == "dasteh":
        for topolozhi, b in (("abilene", 800), ("geant", 800), ("fattree4", 1300)):
            for p in P8:
                for s in range(10):
                    karha.append(("dasteh=4", topolozhi, p, b, s, "adaptive", {"dasteh": 4}, {}))
    elif nam == "bikari":
        for topolozhi, b in (("abilene", 800), ("geant", 800), ("fattree4", 1300)):
            for bk in (5.0, 20.0):
                for p in ("sp", "greedy", "sp_retry", "larm2"):
                    for s in range(10):
                        karha.append((f"idle={bk:g}", topolozhi, p, b, s, "adaptive", {"bikari": bk}, {}))
    elif nam == "combined_sweep":
        majmooeha = [("fattree4", 1300, "adaptive"), ("fattree4", 1300, "aware"), ("abilene", 800, "adaptive"),
                     ("geant", 1100, "adaptive")]
        for topolozhi, b, harif in majmooeha:
            for kashef in ((0.3, 0.02), (0.7, 0.02)):
                for p in ("sp", "greedy", "sp_retry", "larm2"):
                    for s in range(10):
                        karha.append((f"det={kashef}", topolozhi, p, b, s, harif, {"kashef": kashef}, {}))
    elif nam == "divbc":
        for topolozhi in ("abilene", "geant2009", "geant2010", "geant", "uscarrier", "cogentco"):
            tokhmha = 5 if topolozhi in HADDE_AKSARE_OD else 10
            for b in (600, 1100):
                for p in P8:
                    for s in range(tokhmha):
                        karha.append(("divbc", topolozhi, p, b, s, "adaptive", {"halate_kandid": "divbc"}, {}))
    elif nam == "sampling":
        for topolozhi in ("uscarrier", "cogentco"):
            for andaze in (1500, 6000):
                for p in ("sp", "urm", "larm", "larm_retry", "greedy", "sp_retry", "larm2"):
                    for s in range(5):
                        karha.append((f"indep{andaze}", topolozhi, p, 600, s, "adaptive", {},
                                      {"max_ods": andaze, "tokhme_namoone": 1000 + s}))
    elif nam == "sampling_full":
        for topolozhi in ("uscarrier", "cogentco"):
            for p in ("larm", "larm2", "sp", "greedy", "sp_retry"):
                for s in range(5):
                    karha.append(("full", topolozhi, p, 600, s, "adaptive", {}, {"max_ods": None}))
    elif nam == "retarget":
        for har in (2.0, 5.0):
            for topolozhi, b in (("fattree4", 1300), ("abilene", 800), ("geant", 800)):
                for p in P8:
                    for s in range(10):
                        karha.append((f"every={har}", topolozhi, p, b, s, "adaptive", {"retarget": har}, {}))
    elif nam == "epoch":
        for dore in (0.5, 2.0):
            for topolozhi, b in (("fattree4", 1300), ("abilene", 800), ("geant", 800)):
                for p in ("sp", "greedy", "greedy_poll", "sp_retry", "larm2"):
                    for s in range(10):
                        karha.append((f"epoch={dore}", topolozhi, p, b, s, "adaptive", {"dore": dore}, {}))
    elif nam == "hetero":
        for topolozhi, bodjeha in (("fattree4", [900, 1300]), ("abilene", [600, 800]), ("geant", [600, 800])):
            for b in bodjeha:
                for p in P8:
                    for s in range(10):
                        karha.append(("hetero", topolozhi, p, b, s, "adaptive", {}, {"nahamgen": True}))
    elif nam == "links":
        for topolozhi, b in (("fattree4", 1300), ("abilene", 800), ("geant", 800)):
            for bb in (0, b):
                for p in P8:
                    for s in range(10):
                        karha.append(("links", topolozhi, p, bb, s, "adaptive", {"bar_link": True}, {}))
    else:
        raise SystemExit("experiments: routed routed_learn routed_predict detour joint adalat kohne dasteh bikari tuned combined combined_sweep divbc sampling sampling_full "
                         "retarget epoch hetero links")
    return karha


def main():
    nam = sys.argv[1] if len(sys.argv) > 1 else ""
    farayandha = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    karha = _karha(nam)
    os.makedirs(POOSHE, exist_ok=True)
    t0 = time.time()
    with Pool(farayandha) as estakhr:
        natije = estakhr.map(_yek, karha, chunksize=1)
    radifha = [{"tag": k[0], "topo": k[1], "policy": k[2], "budget": k[3], "seed": k[4], "adversary": k[5], **r}
               for k, r in natije]
    json.dump({"experiment": nam, "elapsed_s": round(time.time() - t0, 1), "rows": radifha},
              open(os.path.join(POOSHE, f"{nam}.json"), "w"), indent=0)
    print(nam, len(radifha), "runs", round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    main()
