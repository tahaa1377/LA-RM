import collections
import json
import math
import os
import sys

sys.path.insert(0, ".")
from larm.instances import seed_instance
from larm.paths import PathTable, sp_shares
from larm import Sim

HADDE_AKSARE_OD = {"uscarrier": 1500, "cogentco": 1500}
BACKBONEHA = ["abilene", "geant2009", "geant2010", "geant", "uscarrier", "cogentco"]


def _nemoone(nam):
    G, taghaza, _ = seed_instance(nam, 0, max_ods=HADDE_AKSARE_OD.get(nam))
    odha = [od for od, w in taghaza.items() if w > 0]
    return G, taghaza, odha, sum(taghaza[od] for od in odha)


def _jadval(G, odha, taghaza, halat, k=4):
    return PathTable(G, odha, k=k, hadde_aksare_keshidegi=2.5, halat=halat, nerkh=taghaza)


def kharej_az_kandid():
    natije = {}
    for nam in ["fattree4"] + BACKBONEHA:
        G, taghaza, odha, majmoo = _nemoone(nam)
        natije[nam] = {}
        for halat in (["yen"] if nam == "fattree4" else ["yen", "div"]):
            pt = _jadval(G, odha, taghaza, halat)
            sahm, tedad = 0.0, 0
            for od in odha:
                kandidha = [tuple(p) for p in pt.cand[od]]
                biroon = sum(1 for p in pt.ecmp[od] if tuple(p) not in kandidha)
                if biroon:
                    tedad += 1
                    sahm += taghaza[od] / majmoo * biroon / len(pt.ecmp[od])
            natije[nam][halat] = {"sp_inside_pct": round(100 * (1 - sahm), 1), "pairs_outside": tedad}
    G, taghaza, _ = seed_instance("fattree4", 0)
    pt = PathTable(G, list(taghaza), k=3, hadde_aksare_keshidegi=2.5)
    sahm = sum(taghaza[od] * sum(1 for p in pt.ecmp[od] if p not in pt.cand[od]) / len(pt.ecmp[od])
               for od in taghaza) / sum(taghaza.values())
    natije["testbed_fattree_k3"] = {"sp_outside_pct": round(100 * sahm, 1)}
    return natije


def u_tanavo():
    natije = {}
    for nam in BACKBONEHA:
        G, taghaza, odha, majmoo = _nemoone(nam)
        sahmha = sp_shares(G, odha, taghaza)
        hub = max(sahmha, key=sahmha.get)
        natije[nam] = {}
        for halat in ("yen", "div", "divbc"):
            pt = _jadval(G, odha, taghaza, halat)
            U = {n: 0.0 for n in G.nodes()}
            for od in odha:
                moshtarak = set(pt.cand[od][0])
                for p in pt.cand[od][1:]:
                    moshtarak &= set(p)
                for n in moshtarak:
                    U[n] += taghaza[od] / majmoo
            bishine = max(U, key=U.get)
            natije[nam][halat] = {"u_hub": round(U[hub], 3), "u_max": round(U[bishine], 3),
                                  "argmax_is_hub": bishine == hub}
    return natije


def tafavot_divbc():
    natije = {}
    for nam in BACKBONEHA:
        G, taghaza, odha, majmoo = _nemoone(nam)
        a = _jadval(G, odha, taghaza, "div")
        b = _jadval(G, odha, taghaza, "divbc")
        motafavet = [od for od in odha if sorted(map(tuple, a.cand[od])) != sorted(map(tuple, b.cand[od]))]
        natije[nam] = {"pairs_differ": len(motafavet), "pairs": len(odha),
                       "demand_differ_pct": round(100 * sum(taghaza[od] for od in motafavet) / majmoo, 1)}
    return natije


def u_do_switch():
    G, taghaza, odha, majmoo = _nemoone("abilene")
    pt = _jadval(G, odha, taghaza, "yen")

    def u(majmooe):
        return sum(taghaza[od] / majmoo for od in odha
                   if all(any(n in majmooe for n in p) for p in pt.cand[od]))

    tak = {n: round(u({n}), 4) for n in G.nodes()}
    sahmha = sp_shares(G, odha, taghaza)
    hub = max(sahmha, key=sahmha.get)
    bishine = max(tak, key=tak.get)
    natije = {"single": {str(n): v for n, v in tak.items()}, "hub": str(hub), "u_argmax": str(bishine),
              "pairs_with_hub": {str(n): round(u({hub, n}), 4) for n in sorted(G.neighbors(hub))},
              "pairs_with_u_argmax": {str(n): round(u({bishine, n}), 4) for n in sorted(G.neighbors(bishine))}}
    if "name" in G.nodes[hub]:
        natije["names"] = {str(n): G.nodes[n]["name"] for n in G.nodes()}
    return natije


NERKHE_DETOUR = {"fattree4": 24, "abilene": 40, "geant": 40}


def _bar_pas_az(s, por, siasat):
    bar = collections.Counter()
    gom = 0.0
    for od in s.ods:
        kandidha = s.pt.cand[od]
        if siasat == "sp":
            masir = s.sp_path[od] if not (por & set(s.sp_path[od])) else None
        else:
            masir = s.sp_path[od] if not (por & set(s.sp_path[od])) else \
                next((p for p in kandidha if not (por & set(p))), None)
        if masir is None:
            gom += s.lam[od]
            continue
        for n in masir:
            bar[n] += s.lam[od]
    return bar, gom


def detour_tahlil(masir_natije="results_rev5/detour.json", tokhmha=10):
    radifha = json.load(open(masir_natije))["rows"]
    natije = {}
    for nam, nerkh in NERKHE_DETOUR.items():
        jofthaye_dide = collections.Counter(tuple(r["target_pair"]) for r in radifha
                                            if r["topo"] == nam and r.get("target_pair"))
        hubha = collections.Counter(j[0] for j in jofthaye_dide.elements())
        hub_asli = hubha.most_common(1)[0][0]
        u_jofthaye = collections.defaultdict(list)
        bar_tak = collections.defaultdict(list)
        bar_sp = collections.defaultdict(list)
        bar_spr = collections.defaultdict(list)
        gom_sp, gom_spr, hubha_tokhm = [], [], []
        for tokhm in range(tokhmha):
            G, taghaza, f = seed_instance(nam, tokhm)
            s = Sim(G, taghaza, "sp", zarfiat=1000, maghyase_nerkh=nerkh * f, ofogh=1, garmkardan=0,
                    tokhm=tokhm, hadde_aksare_keshidegi=2.5, hamlegar="none", ghavanine_hamle=0)
            L = s.dur_median * math.exp(s.dur_sigma ** 2 / 2) + s.idle
            majmoo = sum(s.lam.values())

            def u(majmooe):
                return sum(s.lam[od] for od in s.ods
                           if all(any(str(n) in majmooe for n in p) for p in s.pt.cand[od])) / majmoo
            for j in jofthaye_dide:
                u_jofthaye[j].append(u(set(j)))
            bar0, _ = _bar_pas_az(s, set(), "sp")
            hub = max(G.nodes(), key=lambda n: bar0[n])
            hubha_tokhm.append(str(hub))
            b_sp, g_sp = _bar_pas_az(s, {hub}, "sp")
            b_spr, g_spr = _bar_pas_az(s, {hub}, "spr")
            gom_sp.append(g_sp / majmoo)
            gom_spr.append(g_spr / majmoo)
            for n in G.nodes():
                if n == hub:
                    continue
                bar_tak[str(n)].append(L * bar0[n])
                bar_sp[str(n)].append(L * b_sp[n])
                bar_spr[str(n)].append(L * b_spr[n])
        miyangin = lambda x: round(sum(x) / len(x), 1)
        dovvomi = sorted(bar_spr, key=lambda n: -sum(bar_spr[n]))[:3]
        natije[nam] = {"hub_by_sp_load": collections.Counter(hubha_tokhm).most_common(3),
                       "hub_by_attacker": hub_asli,
                       "u_pairs": {"-".join(j): round(sum(v) / len(v), 4) for j, v in u_jofthaye.items()},
                       "pairs_seen": {"-".join(j): c for j, c in jofthaye_dide.most_common(8)},
                       "lost_share_sp_hub_full": round(sum(gom_sp) / len(gom_sp), 4),
                       "lost_share_spr_hub_full": round(sum(gom_spr) / len(gom_spr), 4),
                       "second_targets_spr": {n: {"B": miyangin(bar_tak[n]), "B_sp_given_hub": miyangin(bar_sp[n]),
                                                  "B_spr_given_hub": miyangin(bar_spr[n])} for n in dovvomi}}
    return natije


def u_jofthaye_hame(pt, odha, taghaza, gereha):
    tak = collections.defaultdict(float)
    har_do = collections.defaultdict(float)
    ezafe = collections.defaultdict(float)
    for od in odha:
        kandidha = [set(p) for p in pt.cand[od]]
        moshtarak = set.intersection(*kandidha)
        for v in moshtarak:
            tak[v] += taghaza[od]
        mm = sorted(moshtarak, key=str)
        for i, v in enumerate(mm):
            for w in mm[i + 1:]:
                har_do[frozenset((v, w))] += taghaza[od]
        juftha = set()
        for v in kandidha[0] - moshtarak:
            baghi = [p for p in kandidha if v not in p]
            for w in set.intersection(*baghi) - moshtarak - {v}:
                juftha.add(frozenset((v, w)))
        for j in juftha:
            ezafe[j] += taghaza[od]
    majmoo = sum(taghaza[od] for od in odha)
    behtarin, kelid = None, -1.0
    for i, v in enumerate(gereha):
        for w in gereha[i + 1:]:
            j = frozenset((v, w))
            u = tak[v] + tak[w] - har_do[j] + ezafe[j]
            if u > kelid:
                behtarin, kelid = (v, w), u
    tak_behtarin = max(gereha, key=lambda n: tak[n])
    return {"u_single_max": round(tak[tak_behtarin] / majmoo, 4), "single": str(tak_behtarin),
            "u_pair_max": round(kelid / majmoo, 4), "pair": [str(x) for x in behtarin]}


def bad_tarin_joft():
    natije = {}
    for nam in ["fattree4"] + BACKBONEHA:
        G, taghaza, odha, _ = _nemoone(nam)
        gereha = sorted(G.nodes(), key=str)
        natije[nam] = {}
        for halat in (["yen"] if nam == "fattree4" else ["yen", "div"]):
            pt = _jadval(G, odha, taghaza, halat)
            r = u_jofthaye_hame(pt, odha, taghaza, gereha)
            if "name" in G.nodes[gereha[0]]:
                r["pair_names"] = [G.nodes[n]["name"] for n in G.nodes() if str(n) in r["pair"]]
            natije[nam][halat] = r
    return natije


def main():
    khoruji = sys.argv[1] if len(sys.argv) > 1 else "results_rev5/tahlil.json"
    natije = {"sp_inside_candidates": kharej_az_kandid(), "u_div_divbc": u_tanavo(),
              "div_vs_divbc": tafavot_divbc(), "u_two_switches_abilene": u_do_switch(),
              "detour": detour_tahlil(), "worst_pairs": bad_tarin_joft()}
    os.makedirs(os.path.dirname(khoruji), exist_ok=True)
    json.dump(natije, open(khoruji, "w"), indent=1)
    print(json.dumps(natije, indent=1))


if __name__ == "__main__":
    main()
