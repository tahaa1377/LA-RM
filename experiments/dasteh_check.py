import json
import math
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, ".")
sys.path.insert(0, "experiments")
from larm.instances import seed_instance
from larm import Sim
from cor1_check import erlang_b, GARMKARDAN, ZAMANE_HAMLE, SS0, C, HADDE_KESHIDEGI

HALATHA = {"abilene": (40, [500, 600, 700, 800, 1000]), "geant": (40, [500, 600, 700, 800, 1000])}
DASTEHA = [1, 4, 16]
TOKHMHA = 10


def yek(kar):
    topolozhi, nerkh, A, tokhm, dasteh = kar
    G, taghaza, f = seed_instance(topolozhi, tokhm)
    s = Sim(G, taghaza, "sp", zarfiat=C, maghyase_nerkh=nerkh * f, ofogh=GARMKARDAN + ZAMANE_HAMLE,
            garmkardan=GARMKARDAN, tokhm=tokhm, hadde_aksare_keshidegi=HADDE_KESHIDEGI, hamlegar="static",
            ghavanine_hamle=A, dasteh=dasteh)
    v = s._fixed_target()
    L = s.dur_median * math.exp(s.dur_sigma ** 2 / 2) + s.idle
    Lam = sum(s.lam.values())
    B = L * sum(s.lam[od] for od in s.ods if v in s.sp_path[od])
    sahm = B / (Lam * L)
    s.run()
    tr = s.ol_trace[GARMKARDAN:]
    erae, gom = sum(o for o, _ in tr[SS0:]), sum(l for _, l in tr[SS0:])
    if A < C:
        siyal = 1.0 - max(0.0, A - (C - B)) / (Lam * L)
        erl = 1.0 - sahm * erlang_b(C - A, B)
    else:
        siyal = erl = 1.0 - sahm
    return {"topo": topolozhi, "A": A, "seed": tokhm, "batch": dasteh, "fluid": siyal, "erlang": erl,
            "sim_ss": 1.0 - gom / erae}


def main():
    khoroji = sys.argv[1] if len(sys.argv) > 1 else "results_rev5/dasteh_check.json"
    karha = [(t, nerkh, A, sd, b) for t, (nerkh, bodjeha) in HALATHA.items() for A in bodjeha
             for sd in range(TOKHMHA) for b in DASTEHA]
    with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 2) as estakhr:
        radifha = estakhr.map(yek, karha, chunksize=1)
    kholase = {}
    for t, (nerkh, bodjeha) in HALATHA.items():
        for b in DASTEHA:
            for A in bodjeha:
                r = [x for x in radifha if x["topo"] == t and x["A"] == A and x["batch"] == b]
                m = {k: float(np.mean([x[k] for x in r])) for k in ("fluid", "erlang", "sim_ss")}
                kholase[f"{t}|{b}|{A}"] = {k: round(v, 4) for k, v in m.items()}
                print(f"{t:8s} batch {b:2d} A {A:5d} fluid {m['fluid']:.3f} erlang {m['erlang']:.3f} "
                      f"sim {m['sim_ss']:.3f} sim-erlang {100 * (m['sim_ss'] - m['erlang']):+.1f}")
    json.dump({"rows": radifha, "summary": kholase}, open(khoroji, "w"), indent=1)


if __name__ == "__main__":
    main()
