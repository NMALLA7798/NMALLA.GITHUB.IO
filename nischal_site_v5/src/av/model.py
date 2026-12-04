"""
Autonomy and EV decision model: Peterbilt-class diesel vs Tesla Semi (battery electric) vs driverless Peterbilt-class tractor (Aurora-style Driver-as-a-Service).
Real dollars, 5-year hold. Every input is tagged: S = sourced (see sources.json), A = analyst assumption (stated on the page, adjustable).
"""
import copy, json, math

BASE = dict(
    # --- market and energy
    diesel=4.30,            # A: 7-yr average; EIA STEO Nov-2026: $5.03 for 2027 fading to ~$4.00 long run. Spot wk of 11/30/26 = $5.474 (S)
    fsc_peg=1.20, fsc_mpg=6.0,   # A: fuel-surcharge schedule calibrated to DAT's 83c/mi estimate in Oct 2026 (S)
    elec=0.19,              # A: blend of depot (EIA commercial 14.0c 2026 + demand charges) and public Megacharger (22c reported)
    base_rate=2.668,        # S: Knight-Swift TL Q3-2026 revenue per tractor ex-fuel $56,419 / 21,143 miles
    # --- diesel Peterbilt-class tractor, human driver
    price_diesel=175000,    # S: Inbound Logistics, Apr 2026 (new Class 8 ~ $175k); Peterbilt 579 list price not published -> proxy
    mpg=7.5,                # S/A: ATRI 2025 implies 7.6 (3.66 / 0.482); NACFE cites 7 national avg; Electrek uses 8.0
    driver=1.028,           # S: ATRI 2025 wages 0.818 + benefits 0.210
    rm_diesel=0.215, tires=0.050, tolls=0.043, permits=0.008, ins=0.106, trailer=0.120,   # S: ATRI 2025
    oh_truck=20000, oh_mile=0.30,   # A: overhead calibrated so a diesel truckload fleet runs ~93-95% OR (Werner 96.7, Schneider 93.0, Knight-Swift 89.2)
    miles_h=86000,          # S: ATRI 2025 average miles per truck
    resid_diesel=0.35, hold=5,    # A
    # --- Tesla Semi (500-mile)
    price_ev=290000,        # S (reported): Inbound Logistics / Electrek; Tesla has not confirmed
    kwh=1.85,               # A: 1.7 rated (S), plus charging losses and weather
    rm_ev=0.075,            # A: Electrek assumes $0.06 EV vs $0.18 diesel; ATRI fleet-average R&M is $0.215
    ins_ev_mult=1.15,       # A
    charger=60000,          # S (assumption in Electrek TCO): installed depot charger per truck
    charger_life=10,
    ev_prod_loss=0.03,      # A: miles lost to charging stops (Tesla claims >98% uptime, one source says 95%)
    ev_payload_loss=0.015,  # A: 20% of loads weight-limited x ~3,000 lb heavier / 40,000 lb load
    resid_ev=0.25,          # A
    incentive=0,            # S: federal 45W ended for vehicles acquired after 9/30/2025; California HVIP $120k base for Class 8 (set to 120000 to model)
    ev_share=0.60,          # A: share of fleet miles on lanes a 500-mile truck can serve with depot or en-route charging
    # --- driverless tractor (Driver-as-a-Service)
    av_hw=75000,            # S/A: Goldman $125-150k today, Gen2 hardware >50% cheaper (Aurora) -> ~$75k
    daas=0.85,              # S: Aurora target $0.85+/mile for Driver-as-a-Service
    av_miles=160000,        # S/A: Aurora's 200-truck $80M run-rate implies ~200k mi/truck; assume 80% achieved
    av_rm_extra=0.030,      # A: sensor cleaning, calibration
    ins_av_mult=0.85,       # A: reports claim up to -40%; we assume -15%
    resid_av=0.20,          # A: 800k miles in 5 years
    av_fixed=400000,        # A: safety case, compliance, integration, terminal access, training per year
    av_share=0.50,          # A: share of fleet miles on hub-to-hub lanes eligible for driverless
    ev_fixed=60000,         # A: fleet-level EV program cost per year (utility engineering, training)
    # --- scale
    trucks=100, r=0.07, disc=0.03, driver_adj=-0.01,
)
SCALES = {
    "Small":  dict(trucks=10,   r=0.09, disc=0.00, driver_adj=-0.025, av_share=0.25, ev_fixed=15000,  av_fixed=250000),
    "Medium": dict(trucks=100,  r=0.07, disc=0.03, driver_adj=-0.010, av_share=0.50, ev_fixed=60000,  av_fixed=400000),
    "Large":  dict(trucks=1000, r=0.05, disc=0.07, driver_adj=0.020,  av_share=0.70, ev_fixed=250000, av_fixed=900000),
}

def crf(r, n): return r / (1 - (1 + r) ** -n)
def annual_capital(price, resid, r, n):
    return (price - price * resid / (1 + r) ** n) * crf(r, n)

def per_mile(p):
    """Levelised cost per mile for each option on the same freight, plus revenue per mile."""
    fsc = max(0.0, (p["diesel"] - p["fsc_peg"]) / p["fsc_mpg"])
    rev = p["base_rate"] + fsc
    drv = p["driver"] + p["driver_adj"]
    common = p["tires"] + p["tolls"] + p["permits"] + p["trailer"]
    out = {}
    # Diesel
    pd_ = p["price_diesel"] * (1 - p["disc"]); M = p["miles_h"]
    d = dict(driver=drv, fuel=p["diesel"] / p["mpg"], maintenance=p["rm_diesel"], insurance=p["ins"], other=common,
             capital=annual_capital(pd_, p["resid_diesel"], p["r"], p["hold"]) / M,
             overhead=p["oh_truck"] / M + p["oh_mile"], autonomy_fee=0.0)
    out["Diesel"] = dict(parts=d, miles=M, rev=rev, fixed_program=0.0)
    # Tesla Semi
    pe = p["price_ev"] * (1 - p["disc"]) - p["incentive"]; M = p["miles_h"] * (1 - p["ev_prod_loss"])
    cap = (annual_capital(pe, p["resid_ev"], p["r"], p["hold"]) + p["charger"] * crf(p["r"], p["charger_life"])) / M
    e = dict(driver=drv, fuel=p["kwh"] * p["elec"], maintenance=p["rm_ev"], insurance=p["ins"] * p["ins_ev_mult"], other=common,
             capital=cap, overhead=p["oh_truck"] / M + p["oh_mile"], autonomy_fee=0.0)
    out["Tesla Semi"] = dict(parts=e, miles=M, rev=rev * (1 - p["ev_payload_loss"]), fixed_program=p["ev_fixed"])
    # Driverless diesel tractor
    pa = (p["price_diesel"] + p["av_hw"]) * (1 - p["disc"]); M = p["av_miles"]
    a = dict(driver=0.0, fuel=p["diesel"] / p["mpg"], maintenance=p["rm_diesel"] + p["av_rm_extra"], insurance=p["ins"] * p["ins_av_mult"], other=common,
             capital=annual_capital(pa, p["resid_av"], p["r"], p["hold"]) / M,
             overhead=p["oh_truck"] / M + p["oh_mile"], autonomy_fee=p["daas"])
    out["Driverless"] = dict(parts=a, miles=M, rev=rev, fixed_program=p["av_fixed"])
    for k, v in out.items():
        v["cost"] = sum(v["parts"].values()); v["profit_mile"] = v["rev"] - v["cost"]
        v["or"] = v["cost"] / v["rev"]
    return out

def fleet(p):
    """Fleet-level view for one scale: miles moved to each technology, annual saving vs diesel, NPV and payback."""
    pm = per_mile(p)
    fleet_miles = p["trucks"] * p["miles_h"]
    res = {}
    for k, share in (("Tesla Semi", p["ev_share"]), ("Driverless", p["av_share"])):
        miles = fleet_miles * share
        adv_mile = pm[k]["profit_mile"] - pm["Diesel"]["profit_mile"]       # includes capital, so this is the annual economic gain per mile
        annual = adv_mile * miles - pm[k]["fixed_program"]
        trucks_new = miles / pm[k]["miles"]
        # capital actually spent up front vs buying diesel for the same miles
        if k == "Tesla Semi":
            up = trucks_new * (p["price_ev"] * (1 - p["disc"]) - p["incentive"] + p["charger"]) - miles / pm["Diesel"]["miles"] * p["price_diesel"] * (1 - p["disc"])
        else:
            up = trucks_new * (p["price_diesel"] + p["av_hw"]) * (1 - p["disc"]) - miles / pm["Diesel"]["miles"] * p["price_diesel"] * (1 - p["disc"])
        # cash-based annual advantage (excludes capital recovery) for payback
        cash_adv = ((pm[k]["profit_mile"] + pm[k]["parts"]["capital"]) - (pm["Diesel"]["profit_mile"] + pm["Diesel"]["parts"]["capital"])) * miles - pm[k]["fixed_program"]
        npv = annual * (1 - (1 + p["r"]) ** -p["hold"]) / p["r"] if p["r"] else annual * p["hold"]
        res[k] = dict(miles=miles, trucks=trucks_new, annual_gain=annual, npv=npv, upfront=up, cash_adv=cash_adv,
                      payback=(up / cash_adv if cash_adv > 0 and up > 0 else (0 if up <= 0 and cash_adv > 0 else None)),
                      adv_mile=adv_mile, roi=(npv / up if up > 0 else None))
    return pm, res

def scaled(name, **over):
    p = copy.deepcopy(BASE); p.update(SCALES[name]); p.update(over); return p

if __name__ == "__main__":
    for n in SCALES:
        p = scaled(n); pm, f = fleet(p)
        print(n, {k: (round(v["cost"], 3), round(v["rev"], 3), round(v["or"], 3), round(v["miles"])) for k, v in pm.items()})
        print("   ", {k: dict(adv_mile=round(v["adv_mile"], 3), annual=round(v["annual_gain"]), npv=round(v["npv"]), up=round(v["upfront"]), pb=v["payback"] and round(v["payback"], 2)) for k, v in f.items()})
    print({k: {a: round(b, 3) for a, b in v["parts"].items()} for k, v in per_mile(scaled("Medium")).items()})
