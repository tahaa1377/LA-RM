import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from testbed_summary import attack_run, ci

KHORUJI = sys.argv[1] if len(sys.argv) > 1 else "results_rev5/testbed_r4.json"
P8 = ["sp", "ecmp", "urm", "larm", "greedy", "sp_retry", "larm_retry", "larm2"]
K3 = ("admission", "admission_avoidable", "admission_unavoidable")


def ejraha(pooshe, siasat):
    khoruji = {}
    for p in sorted(glob.glob(os.path.join(pooshe, f"atk_{siasat}_s*.json"))):
        tokhm = int(re.search(r"_s(\d+)\.json$", p).group(1))
        try:
            r = attack_run(p)
            o = json.load(open(p + ".occ"))
            r["eventual"] = o["flows_admitted_any"] / o["flows_offered"] if o.get("flows_offered") else 1.0
            r["n_refused"] = o.get("n_refused", 0)
            r["n_udp"] = o.get("n_udp", 0)
            r["count_gap_mean"] = sum(o.get("count_gap", [])) / max(1, len(o.get("count_gap", [])))
            r["n_table_full"] = o.get("n_table_full", 0)
            r["n_rollback"] = o.get("n_rollback", 0)
            r["peak"] = max((max(e.values()) for e in o.get("occ", []) if e), default=0.0)
            khoruji[tokhm] = r
        except (KeyError, ValueError, json.JSONDecodeError):
            pass
    return khoruji


def kholase(pooshe):
    natije = {}
    for siasat in P8:
        rs = ejraha(pooshe, siasat)
        if not rs:
            continue
        tokhmha = sorted(rs)
        natije[siasat] = {"n": len(tokhmha), **{k: ci([rs[s][k] for s in tokhmha]) for k in K3 + ("eventual",)},
                          "n_refused": ci([rs[s]["n_refused"] for s in tokhmha], 1),
                          "packet_ins": ci([rs[s]["n_udp"] for s in tokhmha], 1),
                          "count_gap_mean": ci([rs[s]["count_gap_mean"] for s in tokhmha], 3),
                          "n_table_full": ci([rs[s]["n_table_full"] for s in tokhmha], 1),
                          "n_rollback": ci([rs[s]["n_rollback"] for s in tokhmha], 1),
                          "peak_max": max(rs[s]["peak"] for s in tokhmha),
                          "avoidable_min": min(rs[s]["admission_avoidable"] for s in tokhmha), "_runs": rs}
    return natije


def zoji(a, b, kelid):
    moshtarak = sorted(set(a["_runs"]) & set(b["_runs"]))
    return ci([a["_runs"][s][kelid] - b["_runs"][s][kelid] for s in moshtarak]), len(moshtarak)


def main():
    khoruji = {}
    ruydad = kholase("runs_r4_event")
    radd = kholase("runs_r4_refuse")
    ghadimi_poll = kholase("runs_rev")
    ghadimi_ruydad = kholase("runs_evt")
    print("== exact counts, all eight policies (second machine): all / avoidable / other / eventual ==")
    for siasat, a in ruydad.items():
        g = zoji(a, ruydad["sp"], "admission")[0] if "sp" in ruydad and siasat != "sp" else None
        print(f"{siasat:10s} n={a['n']:2d} {a['admission'][0]:.3f}±{a['admission'][1]:.3f} "
              f"{a['admission_avoidable'][0]:.3f} {a['admission_unavoidable'][0]:.3f} {a['eventual'][0]:.3f}"
              + (f"  vs SP {100 * g[0]:+.1f}±{100 * g[1]:.1f}" if g else "")
              + f"  min avoidable {a['avoidable_min']:.3f}")
    print("== cross-check against the earlier exact-count series (first machine), same seeds ==")
    for siasat in P8:
        if siasat in ruydad and siasat in ghadimi_ruydad:
            d, n = zoji(ruydad[siasat], ghadimi_ruydad[siasat], "admission")
            du, _ = zoji(ruydad[siasat], ghadimi_ruydad[siasat], "admission_unavoidable")
            print(f"{siasat:10s} n={n} all {100 * d[0]:+.1f}±{100 * d[1]:.1f}  "
                  f"other {100 * du[0]:+.1f}±{100 * du[1]:.1f}")
    print("== remembered refusals (four policies) against exact counts without it ==")
    for siasat, a in radd.items():
        d, n = zoji(a, ruydad[siasat], "admission_unavoidable") if siasat in ruydad else ((0, 0), 0)
        print(f"{siasat:10s} n={a['n']:2d} all {a['admission'][0]:.3f} avoidable {a['admission_avoidable'][0]:.3f} "
              f"other {a['admission_unavoidable'][0]:.3f} (vs no memory {100 * d[0]:+.1f}±{100 * d[1]:.1f})"
              f" refused packets {a['n_refused'][0]:.0f} packet-ins {a['packet_ins'][0]:.0f}")
    for nam, S in (("event", ruydad), ("refuse", radd), ("old_poll", ghadimi_poll), ("old_event", ghadimi_ruydad)):
        khoruji[nam] = {p: {k: v for k, v in a.items() if k != "_runs"} for p, a in S.items()}
    khoruji["gain_vs_sp_event"] = {p: zoji(ruydad[p], ruydad["sp"], "admission")[0]
                                   for p in ruydad if p != "sp" and "sp" in ruydad}
    khoruji["gain_vs_sp_refuse"] = {p: zoji(radd[p], radd["sp"], "admission")[0]
                                    for p in radd if p != "sp" and "sp" in radd}
    khoruji["event_minus_old_event"] = {p: zoji(ruydad[p], ghadimi_ruydad[p], "admission")[0]
                                        for p in ruydad if p in ghadimi_ruydad}
    khoruji["event_minus_old_poll"] = {p: {k: zoji(ruydad[p], ghadimi_poll[p], k)[0] for k in K3}
                                       for p in ruydad if p in ghadimi_poll}
    sakht_poll = kholase("runs_r6_hard_poll")
    sakht_ruydad = kholase("runs_r6_hard_event")
    for nam, S, paye, onvan in (("hard_poll", sakht_poll, ghadimi_poll, "polled counts"),
                                ("hard_event", sakht_ruydad, ruydad, "exact counts")):
        if not S:
            continue
        print(f"== switches enforce the limit, {onvan}: all / avoidable / other, refusals, rollbacks ==")
        for siasat, a in S.items():
            g = zoji(a, S["sp"], "admission")[0] if "sp" in S and siasat != "sp" else None
            d = {k: zoji(a, paye[siasat], k) for k in K3} if siasat in paye else {}
            print(f"{siasat:10s} n={a['n']:2d} {a['admission'][0]:.3f} {a['admission_avoidable'][0]:.3f} "
                  f"{a['admission_unavoidable'][0]:.3f} refused {a['n_table_full'][0]:.1f} rolled back "
                  f"{a['n_rollback'][0]:.1f} peak {a['peak_max']:.3f}"
                  + (f"  vs SP {100 * g[0]:+.1f}±{100 * g[1]:.1f}" if g else "")
                  + (f"  vs logical limit {100 * d['admission'][0][0]:+.1f}±{100 * d['admission'][0][1]:.1f}"
                     f" (n={d['admission'][1]})" if d else ""))
        khoruji[nam] = {p: {k: v for k, v in a.items() if k != "_runs"} for p, a in S.items()}
        khoruji[nam + "_gain_vs_sp"] = {p: zoji(S[p], S["sp"], "admission")[0] for p in S if p != "sp" and "sp" in S}
        khoruji[nam + "_minus_logical"] = {p: {k: zoji(S[p], paye[p], k)[0] for k in K3} for p in S if p in paye}
    os.makedirs(os.path.dirname(KHORUJI), exist_ok=True)
    json.dump(khoruji, open(KHORUJI, "w"), indent=1)


if __name__ == "__main__":
    main()
