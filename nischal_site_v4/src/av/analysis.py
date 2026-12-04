import json, random, copy, statistics as st
from model import *

def gain(p, k): 
    pm, f = fleet(p); return f[k]["annual_gain"]
out = {"base": BASE, "scales": {}, "scenarios": {}, "breakeven": {}, "tornado": {}, "mc": {}}

for n in SCALES:
    p = scaled(n); pm, f = fleet(p)
    out["scales"][n] = dict(params={k: p[k] for k in ("trucks","r","disc","driver_adj","av_share","ev_share","ev_fixed","av_fixed")},
        per_mile={k: dict(cost=v["cost"], rev=v["rev"], profit=v["profit_mile"], op_ratio=v["or"], miles=v["miles"], parts=v["parts"],
                          annual_profit_per_truck=v["profit_mile"]*v["miles"]) for k, v in pm.items()},
        fleet=f)

# fuel scenarios
for lab, d in (("Diesel $3.66 (2025 avg)",3.66),("Diesel $4.30 (base)",4.30),("Diesel $5.03 (EIA 2027F)",5.03),("Diesel $5.47 (spot 11/30/26)",5.474)):
    out["scenarios"][lab] = {n: {k: v["annual_gain"] for k, v in fleet(scaled(n, diesel=d))[1].items()} for n in SCALES}

# break-even fleet size for driverless (annual gain>0), per scale's other parameters
def be_trucks(n, k="Driverless", **o):
    for t in list(range(1, 200)) + list(range(200, 5001, 10)):
        if gain(scaled(n, trucks=t, **o), k) > 0: return t
    return None
for n in SCALES:
    out["breakeven"][n] = dict(av_trucks=be_trucks(n), av_trucks_diesel547=be_trucks(n, diesel=5.474), av_trucks_daas110=be_trucks(n, daas=1.10),
        av_trucks_fixed_x2=be_trucks(n, av_fixed=SCALES[n]["av_fixed"]*2))
# break-even DaaS price and diesel for ev at medium
def solve(f, lo, hi):
    for _ in range(60):
        m = (lo+hi)/2
        if f(m) > 0: lo = m
        else: hi = m
    return (lo+hi)/2
out["breakeven"]["daas_price_medium"] = solve(lambda x: gain(scaled("Medium", daas=x), "Driverless"), 0.5, 3.0)
out["breakeven"]["ev_diesel_price_medium"] = solve(lambda x: -gain(scaled("Medium", diesel=x), "Tesla Semi"), 3, 20)
out["breakeven"]["ev_diesel_price_medium"] = solve(lambda x: -gain(scaled("Medium", diesel=x), "Tesla Semi"), 3, 20)
# revenue scale: revenue/yr of fleet at the breakeven trucks
rev_mile = per_mile(scaled("Medium"))["Diesel"]["rev"]
out["breakeven"]["revenue_per_truck"] = rev_mile*BASE["miles_h"]
for n in SCALES:
    p=scaled(n); pm,f=fleet(p); adv=f["Driverless"]["adv_mile"]; be=p["av_fixed"]/adv
    out["breakeven"][n].update(av_adv_mile=adv, av_miles=be, av_driverless_trucks=be/BASE["av_miles"], av_fleet_trucks=be/BASE["miles_h"]/p["av_share"], av_revenue=be*rev_mile/p["av_share"])

# tornado on medium driverless NPV
rng = {"diesel":(3.66,5.47),"daas":(0.70,1.20),"av_hw":(35000,150000),"av_miles":(110000,200000),"ins_av_mult":(0.6,1.0),"driver":(0.90,1.15),
       "av_fixed":(250000,800000),"resid_av":(0.1,0.3),"r":(0.05,0.10),"av_share":(0.3,0.7)}
tor=[]
for k,(lo,hi) in rng.items():
    a = gain(scaled("Medium", **{k:lo}),"Driverless"); b = gain(scaled("Medium", **{k:hi}),"Driverless"); tor.append((k,lo,hi,a,b))
out["tornado"]["Driverless"]=[dict(k=k,lo=lo,hi=hi,at_lo=a,at_hi=b) for k,lo,hi,a,b in sorted(tor,key=lambda t:-abs(t[3]-t[4]))]
rng2 = {"diesel":(3.66,5.47),"elec":(0.10,0.30),"price_ev":(230000,320000),"kwh":(1.55,2.1),"rm_ev":(0.05,0.15),"charger":(30000,100000),"resid_ev":(0.15,0.4),"ev_prod_loss":(0.0,0.08),"incentive":(0,120000)}
tor=[]
for k,(lo,hi) in rng2.items():
    a = gain(scaled("Medium", **{k:lo}),"Tesla Semi"); b = gain(scaled("Medium", **{k:hi}),"Tesla Semi"); tor.append((k,lo,hi,a,b))
out["tornado"]["Tesla Semi"]=[dict(k=k,lo=lo,hi=hi,at_lo=a,at_hi=b) for k,lo,hi,a,b in sorted(tor,key=lambda t:-abs(t[3]-t[4]))]

# Monte Carlo
random.seed(7)
def tri(a,m,b): return random.triangular(a,b,m)
for n in SCALES:
    av=[];ev=[]
    for _ in range(4000):
        o = dict(diesel=tri(3.5,4.3,5.6), daas=tri(0.7,0.95,1.3), av_hw=tri(40000,80000,150000), av_miles=tri(110000,160000,200000),
                 ins_av_mult=tri(0.6,0.85,1.0), av_fixed=SCALES[n]["av_fixed"]*tri(0.6,1,2), elec=tri(0.11,0.19,0.30), price_ev=tri(240000,290000,330000),
                 kwh=tri(1.55,1.85,2.15), rm_ev=tri(0.05,0.075,0.15), resid_av=tri(0.1,0.2,0.3), resid_ev=tri(0.15,0.25,0.4))
        pm,f = fleet(scaled(n, **o)); av.append(f["Driverless"]["annual_gain"]); ev.append(f["Tesla Semi"]["annual_gain"])
    def s(x): 
        x=sorted(x); return dict(p10=x[len(x)//10],p50=x[len(x)//2],p90=x[9*len(x)//10],prob_pos=sum(1 for v in x if v>0)/len(x),mean=sum(x)/len(x))
    # histogram
    def hist(x,bins=24):
        lo,hi=min(x),max(x); w=(hi-lo)/bins; c=[0]*bins
        for v in x: c[min(bins-1,int((v-lo)/w))]+=1
        return dict(lo=lo,w=w,c=c)
    out["mc"][n]=dict(Driverless=s(av),Tesla=s(ev),hist_av=hist(av),hist_ev=hist(ev))

# sweep: AV gain vs fleet size per scale-parameter set (log-ish grid)
grid=[5,10,20,35,50,75,100,150,250,400,600,1000,2000]
out["sweep"]={n:{"trucks":grid,"av":[gain(scaled(n,trucks=t),"Driverless") for t in grid],"ev":[gain(scaled(n,trucks=t),"Tesla Semi") for t in grid]} for n in SCALES}
out["sweep_diesel"]={ "x":[3.0,3.5,4.0,4.5,5.0,5.5,6.0,7.0], "Medium_av":[gain(scaled("Medium",diesel=d),"Driverless") for d in [3.0,3.5,4.0,4.5,5.0,5.5,6.0,7.0]], "Medium_ev":[gain(scaled("Medium",diesel=d),"Tesla Semi") for d in [3.0,3.5,4.0,4.5,5.0,5.5,6.0,7.0]]}
json.dump(out,open("results.json","w"),indent=1,default=float)
print(json.dumps(out["breakeven"],indent=1)); print(json.dumps(out["scenarios"],indent=1,default=round))
print({n:(out["mc"][n]["Driverless"],out["mc"][n]["Tesla"]) for n in SCALES})
print([ (t["k"],round(t["at_lo"]),round(t["at_hi"])) for t in out["tornado"]["Driverless"]])
