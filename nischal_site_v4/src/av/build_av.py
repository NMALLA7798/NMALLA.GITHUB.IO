import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(f"{HERE}/results.json"))
D = json.load(open(f"{HERE}/pagedata.json"))

def usd(v, d=1):
    s = "-" if v < 0 else ""; v = abs(v)
    return f"{s}${v/1e6:.{d}f}M" if v >= 1e6 else (f"{s}${v/1e3:.0f}K" if v >= 1e3 else f"{s}${v:.0f}")

def body(NAV, FOOT, C):
    pmM = R["scales"]["Medium"]["per_mile"]; be = R["breakeven"]; mc = R["mc"]; sc = R["scenarios"]
    fl = {n: R["scales"][n]["fleet"] for n in R["scales"]}
    def cpm(n, k): return R["scales"][n]["per_mile"][k]["cost"]
    rows = ""
    for n in ("Small", "Medium", "Large"):
        a = R["scales"][n]["params"]
        rows += (f'<tr><td><strong>{n}</strong><br><span class="note">{a["trucks"]} trucks</span></td>'
                 f'<td class="n">${cpm(n,"Diesel"):.2f}</td><td class="n">${cpm(n,"Tesla Semi"):.2f}</td><td class="n">${cpm(n,"Driverless"):.2f}</td>'
                 f'<td class="n">{usd(fl[n]["Tesla Semi"]["annual_gain"])}</td><td class="n">{usd(fl[n]["Driverless"]["annual_gain"])}</td></tr>')
    scen = ""
    for lab, v in sc.items():
        scen += f'<tr><td>{lab}</td>' + "".join(f'<td class="n">{usd(v[n]["Tesla Semi"])}</td><td class="n">{usd(v[n]["Driverless"])}</td>' for n in ("Small", "Medium", "Large")) + "</tr>"
    srcs = [
     ("ATRI, An Analysis of the Operational Costs of Trucking: 2026 Update (CY2025 data)", "https://truckingresearch.org", "Total $2.336/mi; driver wages $0.818 and benefits $0.210; truck and trailer payments $0.404; repairs $0.215; insurance $0.106; tires $0.050; tolls $0.043; permits $0.008; 85,991 miles per truck."),
     ("Knight-Swift Q3 2026 results (SEC 8-K exhibit)", "https://www.sec.gov", "$56,419 revenue per tractor per quarter ex-fuel on 21,143 miles, which sets the $2.67 per mile base rate."),
     ("Werner, Schneider, J.B. Hunt, Heartland Q3 2026 (SEC filings)", "https://www.sec.gov", "Operating ratios of 93% to 99%, used to calibrate overhead so the diesel baseline earns a realistic margin."),
     ("EIA Short-Term Energy Outlook, November 2026 and weekly diesel", "https://www.eia.gov/outlooks/steo/", "Diesel $5.474 (11/30/26), $3.66 (2025), $5.25 (2026F), $5.03 (2027F); commercial electricity 14.0 cents per kWh (2026)."),
     ("DAT Freight and Analytics, October 2026", "https://www.dat.com", "Van contract $3.28 per mile with a record fuel surcharge near $0.83."),
     ("BLS Occupational Employment, May 2025", "https://www.bls.gov/oes/", "Median heavy truck driver pay $58,640 a year."),
     ("Electrek and Inbound Logistics, 2026 (Tesla Semi pricing and TCO)", "https://electrek.co", "Reported $290K long-range price (Tesla has not confirmed), 1.7 kWh per mile rated, $60K depot charger, 5-year TCO comparison; Bernstein found a 3% advantage versus a Cascadia."),
     ("Aurora Innovation Q3 2026 shareholder letter (SEC 8-K)", "https://investor.aurora.tech", "500,000+ driverless miles, 20+ driverless trucks, 200+ by Feb 2027, $234M quarterly net loss, Driver-as-a-Service target of $0.85 or more per mile, Gen 2 hardware more than 50% cheaper."),
     ("Kodiak AI Q3 2026 results", "https://ir.kodiak.ai", "37 customer-owned unsupervised trucks, $2.97M quarterly revenue, long-haul launch targeted for year-end 2026."),
     ("Goldman Sachs and Kearney/MIT via FreightWaves and CCJ", "https://www.freightwaves.com", "Autonomy hardware premium $125K to $150K today; autonomous cost parity near $2.60 per mile around 2028."),
     ("California HVIP and federal 45W status", "https://californiahvip.org", "Class 8 base voucher $120K; the federal 45W credit ended for vehicles acquired after Sept 30, 2025."),
    ]
    src_html = "".join(f'<tr><td><a href="{u}" rel="noopener">{t}</a></td><td>{n}</td></tr>' for t, u, n in srcs)
    am = [
     ("Diesel baseline", "New Class 8 tractor $175K, 7.5 mpg, 86,000 miles a year, 35% resale after 5 years", "Peterbilt does not publish 579 list prices, so $175K is the cited new Class 8 average."),
     ("Tesla Semi", "$290K, 1.85 kWh per mile, $0.075 per mile maintenance, $60K charger, 3% miles lost to charging, 25% resale", "Price is reported, not confirmed. Efficiency adds charging losses to the 1.7 rating. Maintenance is lower than ATRI's $0.215 fleet average."),
     ("Driverless Peterbilt-class", "$75K hardware premium, $0.85 per mile Driver-as-a-Service fee, 160,000 miles a year, insurance 15% lower, 20% resale", "Fee is Aurora's target, not a price anyone pays at scale yet. 160K is 80% of the run rate implied by Aurora's own 200-truck revenue target."),
     ("Scale effects", "Discount off list price (0%, 3%, 7%), cost of capital (9%, 7%, 5%), driver cost adjustments, fixed program cost ($250K, $400K, $900K a year)", "My assumptions. Small fleets pay more for credit and get no volume pricing."),
     ("Freight", "Revenue is $2.67 base plus a fuel surcharge of (diesel - $1.20) / 6", "Calibrated so the surcharge matches DAT's $0.83 in Oct 2026. Same freight in all three cases."),
    ]
    am_html = "".join(f'<tr><td><strong>{a}</strong></td><td>{b}</td><td>{c}</td></tr>' for a, b, c in am)
    avp = R["mc"]
    return f"""{NAV()}
<main class="wrap">
<div class="page-h"><a class="crumb" href="index.html">← Nischal Malla</a><p class="eyebrow" style="margin-top:18px">Strategy case study · Board-level decision</p>
<h1>Should a trucking fleet switch to electric or driverless trucks?</h1>
<p class="lede">A cost, ROI and risk model of a Peterbilt-class diesel tractor, a Tesla Semi and a driverless Peterbilt-class tractor, run for a small (10 truck), medium (100) and large (1,000) fleet on 2026 U.S. industry data.</p>
<p class="meta">Built December 2026 from public sources: ATRI, EIA, SEC filings, DAT, BLS, Aurora, Kodiak and Tesla reporting. Unconfirmed items are labelled as assumptions. This is my analysis, not company data.</p></div>

<div class="tldr"><h2>Recommendation to the CEO</h2>
<p><strong>Do not switch the fleet to full autonomy, and do not convert to electric at today's prices. Buy driverless capacity in stages, and only at the scale where it covers its fixed costs.</strong></p>
<ul>
<li><strong>Driverless:</strong> a 100-truck fleet gains about <strong>{usd(fl['Medium']['Driverless']['annual_gain'])} a year</strong> and a 1,000-truck fleet about <strong>{usd(fl['Large']['Driverless']['annual_gain'])}</strong>, but a 10-truck fleet loses {usd(abs(fl['Small']['Driverless']['annual_gain']))}. The fixed cost of a safety and compliance program needs roughly <strong>{be['Medium']['av_driverless_trucks']:.0f} driverless trucks ({be['Medium']['av_miles']/1e6:.1f}M miles a year)</strong> to pay off.</li>
<li><strong>Tesla Semi:</strong> loses about {usd(abs(fl['Medium']['Tesla Semi']['annual_gain']))} a year for a 100-truck fleet at $4.30 diesel. It breaks even near <strong>${be['ev_diesel_price_medium']:.2f} per gallon</strong>. Diesel is $5.47 this week, so it is close, but the EIA expects $5.03 in 2027 and lower after.</li>
<li><strong>The driverless case rests on one price:</strong> the Driver-as-a-Service fee. It pays off up to about <strong>${be['daas_price_medium']:.2f} a mile</strong> (Aurora targets $0.85). At $1.10 the medium fleet needs {be['Medium']['av_trucks_daas110']} trucks to break even instead of {be['Medium']['av_trucks']}.</li>
<li><strong>Risk:</strong> in 4,000 simulated futures the 100-truck fleet gains in {mc['Medium']['Driverless']['prob_pos']*100:.0f}% of them, the 1,000-truck fleet in {mc['Large']['Driverless']['prob_pos']*100:.0f}%, and Tesla Semi in only {mc['Medium']['Tesla']['prob_pos']*100:.0f}% (medium) to {mc['Large']['Tesla']['prob_pos']*100:.0f}% (large).</li></ul></div>

<h2 class="s">The question and the three options</h2>
<p class="lead">Trucking runs on thin margins: ATRI's 2026 report puts the average cost at <strong>$2.34 per mile</strong> and truckload margins near <strong>0.4%</strong>. Fuel and driver pay are about two-thirds of that. Both new technologies attack one of those two lines, and both add a large capital or fixed cost. The model answers which one pays back, at what size, and how sure we can be.</p>
<div class="grid3">
<div class="card"><h3>Peterbilt diesel (baseline)</h3><p>New Class 8 tractor with a human driver. Costs come straight from ATRI's per-mile line items, and the baseline earns a 93% to 96% operating ratio, in line with Werner, Schneider and Knight-Swift.</p></div>
<div class="card"><h3>Tesla Semi (battery electric)</h3><p>Cuts fuel and maintenance, still needs a driver. Costs more to buy, needs a depot charger, loses some miles to charging and a little payload.</p></div>
<div class="card"><h3>Driverless Peterbilt-class</h3><p>A diesel tractor with a driverless system sold per mile, as Aurora sells it. No driver cost, 160,000 miles a year instead of 86,000, but a per-mile fee and a fixed safety program.</p></div></div>

<h2 class="s" id="calc">Decision calculator</h2>
<p class="lead">Pick a fleet size, then change the prices that matter most. Every number on this page below the controls updates. Defaults are my base case.</p>
<div class="panel">
<div class="ctl"><span>Fleet scale</span><div class="seg" id="sc-seg" role="group" aria-label="Fleet scale"><button type="button" data-s="Small" aria-pressed="false">Small · 10</button><button type="button" data-s="Medium" aria-pressed="true">Medium · 100</button><button type="button" data-s="Large" aria-pressed="false">Large · 1,000</button></div><span></span></div>
<div class="ctl"><label for="i-trucks">Trucks in fleet</label><input id="i-trucks" type="range" min="5" max="2000" step="5" value="100"><output id="i-trucks-o"></output></div>
<div class="ctl"><label for="i-diesel">Diesel price</label><input id="i-diesel" type="range" min="3" max="7" step="0.05" value="4.3"><output id="i-diesel-o"></output></div>
<div class="ctl"><label for="i-elec">Electricity price</label><input id="i-elec" type="range" min="0.08" max="0.35" step="0.01" value="0.19"><output id="i-elec-o"></output></div>
<div class="ctl"><label for="i-daas">Driverless fee per mile</label><input id="i-daas" type="range" min="0.5" max="1.5" step="0.05" value="0.85"><output id="i-daas-o"></output></div>
<div class="ctl"><label for="i-av">Miles on driverless lanes</label><input id="i-av" type="range" min="10" max="90" step="5" value="50"><output id="i-av-o"></output></div>
<div class="ctl"><label for="i-ev">Miles on electric lanes</label><input id="i-ev" type="range" min="10" max="90" step="5" value="60"><output id="i-ev-o"></output></div>
<div class="ctl"><label for="i-inc">Tesla purchase incentive</label><input id="i-inc" type="range" min="0" max="120000" step="10000" value="0"><output id="i-inc-o"></output></div>
<div class="ctl"><label for="i-pk">Packages per trailer</label><input id="i-pk" type="range" min="200" max="2000" step="50" value="800"><output id="i-pk-o"></output></div>
<div class="ctl"><label for="i-haul">Average haul</label><input id="i-haul" type="range" min="100" max="1500" step="50" value="500"><output id="i-haul-o"></output></div>
<p class="note"><button type="button" class="btn small" id="av-reset">Reset to base case</button></p>

<div class="tw"><table><thead><tr><th>Per truck, 5-year levelised</th><th class="n">Peterbilt diesel</th><th class="n">Tesla Semi</th><th class="n">Driverless</th></tr></thead><tbody>
<tr><td>Cost per mile</td><td class="n" id="k-diesel-cpm"></td><td class="n" id="k-tesla-cpm"></td><td class="n" id="k-driverless-cpm"></td></tr>
<tr><td>Revenue per mile (same freight)</td><td class="n" id="k-diesel-rev"></td><td class="n" id="k-tesla-rev"></td><td class="n" id="k-driverless-rev"></td></tr>
<tr><td>Operating ratio (cost ÷ revenue)</td><td class="n" id="k-diesel-or"></td><td class="n" id="k-tesla-or"></td><td class="n" id="k-driverless-or"></td></tr>
<tr><td>Miles per truck per year</td><td class="n" id="k-diesel-mi"></td><td class="n" id="k-tesla-mi"></td><td class="n" id="k-driverless-mi"></td></tr>
<tr><td>Cost per vehicle per year</td><td class="n" id="k-diesel-yr"></td><td class="n" id="k-tesla-yr"></td><td class="n" id="k-driverless-yr"></td></tr>
<tr><td>Profit per vehicle per year</td><td class="n" id="k-diesel-pt"></td><td class="n" id="k-tesla-pt"></td><td class="n" id="k-driverless-pt"></td></tr>
<tr><td>Fixed cost per mile</td><td class="n" id="k-diesel-fx"></td><td class="n" id="k-tesla-fx"></td><td class="n" id="k-driverless-fx"></td></tr>
<tr><td>Variable cost per mile</td><td class="n" id="k-diesel-vr"></td><td class="n" id="k-tesla-vr"></td><td class="n" id="k-driverless-vr"></td></tr>
<tr><td>Cost per ton-mile (20-ton load)</td><td class="n" id="k-diesel-ton"></td><td class="n" id="k-tesla-ton"></td><td class="n" id="k-driverless-ton"></td></tr>
<tr><td>Cost per package (at inputs above)</td><td class="n" id="k-diesel-pkg"></td><td class="n" id="k-tesla-pkg"></td><td class="n" id="k-driverless-pkg"></td></tr></tbody></table></div>

<div class="grid2" style="margin-top:16px">
<div class="card"><h3>Tesla Semi conversion</h3><div class="big" id="g-tesla-v"></div><p id="g-tesla-m"></p>
<p class="note">Fleet moved: <span id="g-tesla-tr"></span><br>Annual gain vs diesel: <strong id="g-tesla-gain"></strong> · 5-year NPV: <strong id="g-tesla-npv"></strong><br>Extra capital up front: <strong id="g-tesla-up"></strong> · Payback: <strong id="g-tesla-pb"></strong></p></div>
<div class="card"><h3>Driverless adoption</h3><div class="big" id="g-driverless-v"></div><p id="g-driverless-m"></p>
<p class="note">Fleet moved: <span id="g-driverless-tr"></span><br>Annual gain vs diesel: <strong id="g-driverless-gain"></strong> · 5-year NPV: <strong id="g-driverless-npv"></strong><br>Extra capital up front: <strong id="g-driverless-up"></strong> · Payback: <strong id="g-driverless-pb"></strong></p></div></div>
</div>
<p class="note">"Annual gain" is the full economic gain after capital cost, versus buying diesel for the same miles, minus the fixed program cost. Driverless trucks run more miles, so fewer are needed and up-front capital can be negative.</p>

<h2 class="s">Where the cost per mile goes</h2>
<p class="lead">The driverless truck removes about $1.02 of driver cost per mile and spreads capital over nearly twice the miles, then gives back $0.85 as a fee. The Tesla Semi saves about $0.22 on energy and $0.14 on maintenance, but pays about $0.42 more per mile for the truck and charger.</p>
<div class="panel"><div class="cv tall" style="height:380px"><canvas id="c-cpm" role="img" aria-label="Stacked bar chart of cost per mile by cost line for diesel, Tesla Semi and driverless trucks"></canvas></div></div>
<div class="panel"><h3 style="margin-top:0">Fixed versus variable cost</h3><div class="cv"><canvas id="c-fv" role="img" aria-label="Stacked bar of fixed and variable cost per mile"></canvas></div>
<p class="note" style="margin-top:8px">Fixed means costs that do not change with miles driven (capital, insurance, trailer, permits, truck overhead). The driverless fee is variable but the program behind it (safety case, compliance, terminal access) is a fixed cost of {usd(R['base']['av_fixed'],1)} a year for a 100-truck fleet that is charged separately, below.</p></div>

<h2 class="s">Results by fleet size</h2>
<div class="tw"><table><thead><tr><th>Fleet</th><th class="n">Diesel $/mi</th><th class="n">Tesla $/mi</th><th class="n">Driverless $/mi</th><th class="n">Tesla annual gain</th><th class="n">Driverless annual gain</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="note" style="margin-top:8px">Base case: diesel $4.30, electricity $0.19, driverless fee $0.85. Annual gain is for the share of miles on eligible lanes (electric 60%; driverless 25%, 50% and 70% for small, medium, large).</p>

<h2 class="s">When does it pay: size and revenue</h2>
<p class="lead">Fixed program costs are what make scale decisive. A driverless truck saves about $0.30 to $0.33 a mile after every cost, so the program breaks even at a number of miles, not a revenue share.</p>
<div class="tw"><table><thead><tr><th>Fleet</th><th class="n">Saving per driverless mile</th><th class="n">Fixed program cost</th><th class="n">Break-even driverless miles</th><th class="n">Driverless trucks</th><th class="n">Fleet size</th><th class="n">Fleet revenue</th></tr></thead><tbody>
{''.join(f'<tr><td><strong>{n}</strong></td><td class="n">${be[n]["av_adv_mile"]:.2f}</td><td class="n">{usd(R["base"]["av_fixed"]*0+D["scales"][n]["av_fixed"])}</td><td class="n">{be[n]["av_miles"]/1e6:.2f}M</td><td class="n">{be[n]["av_driverless_trucks"]:.0f}</td><td class="n">{be[n]["av_fleet_trucks"]:.0f}</td><td class="n">{usd(be[n]["av_revenue"],0)}</td></tr>' for n in ("Small","Medium","Large"))}</tbody></table></div>
<p class="note" style="margin-top:8px">Fleet size and revenue assume the share of miles on driverless lanes for that scale and average 2026 revenue of about $274K per truck. Break-even on the average fleet is roughly <strong>$8M to $13M of annual revenue</strong>, or 8 to 17 driverless trucks. Below that, buy capacity from a carrier already running driverless freight.</p>
<div class="panel"><p class="note" style="margin:0 0 8px">Annual gain versus fleet size at your current calculator settings. Where the line crosses zero is the break-even fleet.</p><div class="cv"><canvas id="c-sweep" role="img" aria-label="Line chart of annual gain from driverless and Tesla Semi versus fleet size"></canvas></div></div>

<h2 class="s">Fuel price is the Tesla bet</h2>
<p class="lead">Diesel spiked after the U.S.-Iran conflict began in February 2026 and averaged $5.47 at the end of November. That helped the electric case a lot. It does not touch the driverless case, because the driverless truck still burns diesel.</p>
<div class="panel"><div class="cv"><canvas id="c-diesel" role="img" aria-label="Line chart of annual gain versus diesel price"></canvas></div></div>
<div class="tw"><table><thead><tr><th rowspan="2">Diesel scenario</th><th colspan="2" class="n">Small</th><th colspan="2" class="n">Medium</th><th colspan="2" class="n">Large</th></tr><tr><th class="n">Tesla</th><th class="n">Driverless</th><th class="n">Tesla</th><th class="n">Driverless</th><th class="n">Tesla</th><th class="n">Driverless</th></tr></thead><tbody>{scen}</tbody></table></div>
<p class="note" style="margin-top:8px">Annual gain vs diesel. Even at $5.47 the medium fleet's Tesla gain is only {usd(sc['Diesel $5.47 (spot 11/30/26)']['Medium']['Tesla Semi'])}. A large fleet that can buy at a 7% discount and charge at depot rates gains {usd(sc['Diesel $5.47 (spot 11/30/26)']['Large']['Tesla Semi'])}, but at the EIA's 2027 forecast that falls to {usd(sc['Diesel $5.03 (EIA 2027F)']['Large']['Tesla Semi'])}.</p>

<h2 class="s">How sure are we: 4,000 simulated futures</h2>
<p class="lead">Each trial draws diesel, electricity, truck prices, driverless fee, hardware cost, uptime miles, insurance, fixed costs and resale value from a range (triangular distributions, listed in the assumptions). Choose a fleet scale in the calculator to redraw.</p>
<div class="grid2"><div class="panel"><h3 style="margin-top:0">Driverless vs diesel</h3><div class="cv"><canvas id="c-mc-av" role="img" aria-label="Histogram of simulated annual gain from driverless trucks"></canvas></div><p class="note">Gains in <strong id="mc-av"></strong> of trials. Middle 80% range: <span id="mc-av-r"></span></p></div>
<div class="panel"><h3 style="margin-top:0">Tesla Semi vs diesel</h3><div class="cv"><canvas id="c-mc-ev" role="img" aria-label="Histogram of simulated annual gain from Tesla Semi"></canvas></div><p class="note">Gains in <strong id="mc-ev"></strong> of trials. Middle 80% range: <span id="mc-ev-r"></span></p></div></div>
<p class="note">Fleet shown: <strong id="mc-sc"></strong>. Each fleet uses its own cost of capital, discount and fixed cost.</p>
<h3 class="s">What moves the answer</h3>
<p class="lead">For the driverless case in a 100-truck fleet, the fee per mile and the miles each truck actually drives dwarf everything else. Hardware price, which gets the most attention, matters less than the fee.</p>
<div class="panel"><div class="cv tall" style="height:380px"><canvas id="c-tor" role="img" aria-label="Tornado chart of driverless annual gain sensitivity"></canvas></div></div>
<div class="panel"><h3 style="margin-top:0">Tesla Semi sensitivity</h3><div class="cv tall" style="height:380px"><canvas id="c-tor2" role="img" aria-label="Tornado chart of Tesla Semi annual gain sensitivity"></canvas></div></div>

<h2 class="s">Is full autonomy feasible today?</h2>
<p class="lead">Technically yes on a narrow set of lanes. Commercially, not at fleet scale yet.</p>
<div class="tw"><table><thead><tr><th>Evidence</th><th>What it says</th></tr></thead><tbody>
<tr><td>Aurora (Q3 2026)</td><td>500,000+ driverless miles with 100% on-time delivery. Only 20+ driverless trucks built; 200+ planned by end of Feb 2027, 1,000+ by end of 2027. Q3 revenue $3M against a $234M net loss. Third-generation hardware arrives H2 2027.</td></tr>
<tr><td>Kodiak (Q3 2026)</td><td>37 customer-owned unsupervised trucks on private off-road lanes (Atlas). Public-highway long-haul launch targeted for year-end 2026.</td></tr>
<tr><td>Peterbilt link</td><td>Aurora's current platforms are Volvo VNL and International LT. Peterbilt integration is in progress, so the "driverless Peterbilt" case here uses a Peterbilt-class diesel tractor and Aurora-style pricing.</td></tr>
<tr><td>Price</td><td>Aurora's $0.85 per mile is a target. Kearney/MIT see cost parity around $2.60 per mile near 2028.</td></tr>
<tr><td>Lanes</td><td>Today's driverless freight is hub-to-hub on Sun Belt interstates. First and last mile, bad weather and hazmat still need a human, which is why only 25% to 70% of miles are eligible.</td></tr></tbody></table></div>

<h2 class="s">Decision memo by fleet size</h2>
<div class="grid3">
<div class="card"><span class="badge">Small · about 10 trucks</span><h3>No-go on both. Buy capacity.</h3><p>Fixed cost of a driverless program ({usd(250000)} a year) needs about 5 driverless trucks' worth of miles and a 39-truck fleet. Tesla loses {usd(abs(fl['Small']['Tesla Semi']['annual_gain']))} a year and pays 9% on the loan. Use a carrier or broker that runs driverless lanes, and revisit electric only if a state voucher covers most of the price.</p></div>
<div class="card"><span class="badge">Medium · about 100 trucks</span><h3>Pilot driverless. Hold electric.</h3><p>Sign a 5 to 10 truck Driver-as-a-Service agreement on one hub-to-hub lane. Go to scale only if the fee stays under about ${be['daas_price_medium']:.2f} a mile and trucks log 140,000+ miles a year. Convert to electric only with a voucher or diesel above about ${be['ev_diesel_price_medium']:.2f}.</p></div>
<div class="card"><span class="badge">Large · 1,000+ trucks</span><h3>Commit in stages.</h3><p>Driverless gains about {usd(fl['Large']['Driverless']['annual_gain'])} a year in the base case, positive in {mc['Large']['Driverless']['prob_pos']*100:.0f}% of trials. Commit to 20 trucks on two lanes in 2027, scale on proof of uptime and insurance terms. Electric is worth a depot-by-depot test where diesel is at or above $5 and power is cheap.</p></div></div>
<p class="note" style="margin-top:12px"><strong>Gates before scaling driverless:</strong> verified miles per truck above 140,000, a fee at or below about $1.00 per mile, insurance quotes at or below human-driven cost, and a carrier or OEM contract that covers service outages. <strong>Kill criteria:</strong> fee above $1.10, or fewer than 110,000 miles per truck after two quarters.</p>

<h2 class="s">Inputs and assumptions</h2>
<div class="tw"><table><thead><tr><th>Item</th><th>Value used</th><th>Basis</th></tr></thead><tbody>{am_html}</tbody></table></div>
<p class="note" style="margin-top:8px"><strong>What I could not verify:</strong> a published Peterbilt 579 diesel or 579EV price, a confirmed Tesla Semi price or kWh per mile on real routes, autonomy insurance rates, per-truck autonomy hardware cost, and a packages-per-trailer figure. Those are assumptions or adjustable sliders.</p>
<h3 class="s">Sources</h3>
<div class="tw"><table><thead><tr><th>Source</th><th>What I used</th></tr></thead><tbody>{src_html}</tbody></table></div>
<p class="note" style="margin-top:10px">Method: levelised annual cost per truck, five-year hold, capital recovered at each fleet's cost of capital net of discounted resale value. Annual gain compares each technology with buying a diesel truck for the same miles. NPV is the five-year annuity of the annual gain. Monte Carlo uses 4,000 trials with triangular distributions. The page calculator is checked against the Python model for identical output.</p>
<p class="note">Limits: public data only, no company-specific lane, driver or maintenance data. Results are directional and should be re-run on the fleet's own lanes before a real decision.</p>
</main>{FOOT}
<script id="avdata" type="application/json">{json.dumps({k: D[k] for k in ("base","scales","mc","tornado")}, separators=(",", ":"))}</script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<script>{open(f'{HERE}/page_av.js').read()}{C.THEME_JS}</script>"""
