(function(){
'use strict';
var D=JSON.parse(document.getElementById('avdata').textContent);
function $(i){return document.getElementById(i);}
function css(v){return getComputedStyle(document.documentElement).getPropertyValue(v).trim();}
var charts={};
function mk(id,cfg){if(!window.Chart||!$(id))return;if(charts[id])charts[id].destroy();cfg.options=Object.assign({maintainAspectRatio:false,animation:false},cfg.options||{});charts[id]=new Chart($(id),cfg);}
function base(){if(!window.Chart)return;Chart.defaults.font.family='"DM Sans",system-ui,sans-serif';Chart.defaults.font.size=12;Chart.defaults.color=css('--ink2');Chart.defaults.borderColor=css('--rule');}
function usd(v,d){var s=v<0?'-':'';v=Math.abs(v);if(v>=1e6)return s+'$'+(v/1e6).toFixed(d==null?1:d)+'M';if(v>=1e3)return s+'$'+Math.round(v/1e3)+'K';return s+'$'+Math.round(v);}
function m2(v){return (v<0?'-':'')+'$'+Math.abs(v).toFixed(2);}
/* ---- model: mirrors av/model.py (checked for identical output in tests) ---- */
function crf(r,n){return r/(1-Math.pow(1+r,-n));}
function acap(price,resid,r,n){return (price-price*resid/Math.pow(1+r,n))*crf(r,n);}
function perMile(p){
  var fsc=Math.max(0,(p.diesel-p.fsc_peg)/p.fsc_mpg),rev=p.base_rate+fsc,drv=p.driver+p.driver_adj,common=p.tires+p.tolls+p.permits+p.trailer,out={},M,d,e,a;
  var pd=p.price_diesel*(1-p.disc);M=p.miles_h;
  d={driver:drv,fuel:p.diesel/p.mpg,maintenance:p.rm_diesel,insurance:p.ins,other:common,capital:acap(pd,p.resid_diesel,p.r,p.hold)/M,overhead:p.oh_truck/M+p.oh_mile,autonomy_fee:0};
  out.Diesel={parts:d,miles:M,rev:rev,fixed_program:0,price:pd};
  var pe=p.price_ev*(1-p.disc)-p.incentive;M=p.miles_h*(1-p.ev_prod_loss);
  e={driver:drv,fuel:p.kwh*p.elec,maintenance:p.rm_ev,insurance:p.ins*p.ins_ev_mult,other:common,capital:(acap(pe,p.resid_ev,p.r,p.hold)+p.charger*crf(p.r,p.charger_life))/M,overhead:p.oh_truck/M+p.oh_mile,autonomy_fee:0};
  out.Tesla={parts:e,miles:M,rev:rev*(1-p.ev_payload_loss),fixed_program:p.ev_fixed,price:pe+p.charger};
  var pa=(p.price_diesel+p.av_hw)*(1-p.disc);M=p.av_miles;
  a={driver:0,fuel:p.diesel/p.mpg,maintenance:p.rm_diesel+p.av_rm_extra,insurance:p.ins*p.ins_av_mult,other:common,capital:acap(pa,p.resid_av,p.r,p.hold)/M,overhead:p.oh_truck/M+p.oh_mile,autonomy_fee:p.daas};
  out.Driverless={parts:a,miles:M,rev:rev,fixed_program:p.av_fixed,price:pa};
  Object.keys(out).forEach(function(k){var v=out[k],s=0;for(var q in v.parts)s+=v.parts[q];v.cost=s;v.profit=v.rev-s;v.or=s/v.rev;});
  return out;}
function fleet(p){
  var pm=perMile(p),fm=p.trucks*p.miles_h,res={};
  [['Tesla',p.ev_share],['Driverless',p.av_share]].forEach(function(x){
    var k=x[0],miles=fm*x[1],adv=pm[k].profit-pm.Diesel.profit,annual=adv*miles-pm[k].fixed_program,tn=miles/pm[k].miles,
        dsl=miles/pm.Diesel.miles*p.price_diesel*(1-p.disc),up=tn*pm[k].price-dsl;
    var cash=((pm[k].profit+pm[k].parts.capital)-(pm.Diesel.profit+pm.Diesel.parts.capital))*miles-pm[k].fixed_program;
    var npv=p.r?annual*(1-Math.pow(1+p.r,-p.hold))/p.r:annual*p.hold;
    res[k]={miles:miles,trucks:tn,annual:annual,npv:npv,upfront:up,cash:cash,payback:(cash>0&&up>0)?up/cash:(up<=0&&cash>0?0:null),adv:adv};});
  return {pm:pm,f:res};}
window.__avModel=function(p){return fleet(p);};
var S={scale:'Medium',diesel:4.30,elec:0.19,daas:0.85,trucks:100,av_share:0.5,ev_share:0.6,incentive:0};
function P(){var p=JSON.parse(JSON.stringify(D.base));var sc=D.scales[S.scale];for(var k in sc)p[k]=sc[k];
  p.diesel=S.diesel;p.elec=S.elec;p.daas=S.daas;p.trucks=S.trucks;p.av_share=S.av_share;p.ev_share=S.ev_share;p.incentive=S.incentive;return p;}
var NAMES={Diesel:'Peterbilt diesel',Tesla:'Tesla Semi',Driverless:'Peterbilt + driverless'};
var PARTS=[['driver','Driver wages and benefits','--c2'],['fuel','Fuel or electricity','--c4'],['maintenance','Maintenance and repair','--c3'],['insurance','Insurance',null],['other','Tires, tolls, permits, trailer',null],['capital','Truck capital (net of resale)','--c1'],['overhead','Overhead and dispatch',null],['autonomy_fee','Driver-as-a-Service fee',null]];
var GREY=['--muted','--rule2','--ink2'];
function partColor(i){var c=PARTS[i][2];if(c)return css(c);return css(GREY[i%3]);}
function verdict(k,f){
  var g=f[k].annual;
  if(k==='Tesla'){if(g>250000)return {t:'Convert',c:'--good',m:'positive at these prices'};if(g>0)return {t:'Marginal',c:'--warm',m:'positive but inside the noise'};return {t:'Do not convert',c:'--bad',m:'loses money at these prices'};}
  if(g>250000)return {t:'Pilot, then scale',c:'--good',m:'covers its fixed program cost'};if(g>0)return {t:'Marginal',c:'--warm',m:'barely covers its fixed program cost'};return {t:'Not at this size',c:'--bad',m:'fixed program cost is not covered'};}
function setText(i,t){var e=$(i);if(e)e.textContent=t;}
function draw(){
  base();var p=P(),r=fleet(p),pm=r.pm,f=r.f;
  ['Diesel','Tesla','Driverless'].forEach(function(k,i){var v=pm[k],j=k.toLowerCase();
    setText('k-'+j+'-cpm',m2(v.cost));setText('k-'+j+'-rev',m2(v.rev));setText('k-'+j+'-or',(v.or*100).toFixed(1)+'%');
    setText('k-'+j+'-yr',usd(v.cost*v.miles));setText('k-'+j+'-pt',usd(v.profit*v.miles));
    var tons=20*(k==='Tesla'?(1-p.ev_payload_loss):1);setText('k-'+j+'-ton','$'+(v.cost/tons).toFixed(3));
    setText('k-'+j+'-pkg','$'+(v.cost*S.haul/S.pkgs).toFixed(2));setText('k-'+j+'-mi',Math.round(v.miles/1000)+'K');
    var fx=v.parts.capital+v.parts.insurance+v.parts.overhead+p.permits+p.trailer-0;
    setText('k-'+j+'-fx',m2(v.parts.capital+v.parts.insurance+p.permits+p.trailer+p.oh_truck/v.miles));
    setText('k-'+j+'-vr',m2(v.cost-(v.parts.capital+v.parts.insurance+p.permits+p.trailer+p.oh_truck/v.miles)));});
  ['Tesla','Driverless'].forEach(function(k){var j=k.toLowerCase(),x=f[k],v=verdict(k,f);
    setText('g-'+j+'-gain',usd(x.annual));setText('g-'+j+'-npv',usd(x.npv));setText('g-'+j+'-up',usd(x.upfront));
    setText('g-'+j+'-pb',x.payback==null?'never':(x.payback===0?'immediate':x.payback.toFixed(1)+' yrs'));
    setText('g-'+j+'-tr',Math.round(x.trucks)+' trucks / '+(x.miles/1e6).toFixed(2)+'M mi');
    var e=$('g-'+j+'-v');e.textContent=v.t;e.style.color=css(v.c);setText('g-'+j+'-m',v.m);});
  var lab=['Peterbilt diesel','Tesla Semi','Peterbilt + driverless'];
  mk('c-cpm',{type:'bar',data:{labels:lab,datasets:PARTS.map(function(q,i){return {label:q[1],data:['Diesel','Tesla','Driverless'].map(function(k){return pm[k].parts[q[0]];}),backgroundColor:partColor(i),borderWidth:0};})},
    options:{indexAxis:'y',scales:{x:{stacked:true,title:{display:true,text:'Dollars per mile (5-year levelised, driver-equivalent freight)'},ticks:{callback:function(v){return '$'+v.toFixed(1);}}},y:{stacked:true}},
      plugins:{legend:{position:'bottom',labels:{boxWidth:12}},tooltip:{callbacks:{label:function(c){return c.dataset.label+': '+m2(c.parsed.x);}}}}}});
  var G=[5,10,20,35,50,75,100,150,250,400,600,1000,2000],avs=[],evs=[];
  G.forEach(function(t){var q=JSON.parse(JSON.stringify(p));q.trucks=t;var z=fleet(q).f;avs.push(z.Driverless.annual/1e6);evs.push(z.Tesla.annual/1e6);});
  mk('c-sweep',{type:'line',data:{labels:G,datasets:[{label:'Driverless vs diesel',data:avs,borderColor:css('--c1'),backgroundColor:css('--c1'),borderWidth:2.5,pointRadius:3},{label:'Tesla Semi vs diesel',data:evs,borderColor:css('--c2'),backgroundColor:css('--c2'),borderWidth:2.5,pointRadius:3,borderDash:[6,4]}]},
    options:{scales:{x:{title:{display:true,text:'Trucks in the fleet'}},y:{title:{display:true,text:'Annual gain vs diesel, $M'},ticks:{callback:function(v){return '$'+v+'M';}}}},plugins:{legend:{position:'bottom'}}}});
  var X=[3,3.5,4,4.5,5,5.5,6,7],ea=[],ee=[];
  X.forEach(function(d){var q=JSON.parse(JSON.stringify(p));q.diesel=d;var z=fleet(q).f;ea.push(z.Driverless.annual/1e6);ee.push(z.Tesla.annual/1e6);});
  mk('c-diesel',{type:'line',data:{labels:X.map(function(x){return '$'+x.toFixed(2);}),datasets:[{label:'Driverless vs diesel',data:ea,borderColor:css('--c1'),backgroundColor:css('--c1'),borderWidth:2.5,pointRadius:3},{label:'Tesla Semi vs diesel',data:ee,borderColor:css('--c2'),backgroundColor:css('--c2'),borderWidth:2.5,pointRadius:3,borderDash:[6,4]}]},
    options:{scales:{x:{title:{display:true,text:'Diesel price, $ per gallon'}},y:{title:{display:true,text:'Annual gain vs diesel, $M'},ticks:{callback:function(v){return '$'+v+'M';}}}},plugins:{legend:{position:'bottom'}}}});
  var fv=['Diesel','Tesla','Driverless'].map(function(k){var v=pm[k],fx=v.parts.capital+v.parts.insurance+p.permits+p.trailer+p.oh_truck/v.miles;return [fx,v.cost-fx];});
  mk('c-fv',{type:'bar',data:{labels:lab,datasets:[{label:'Fixed (capital, insurance, trailer, permits, truck overhead)',data:fv.map(function(x){return x[0];}),backgroundColor:css('--c1')},{label:'Variable (driver, fuel, maintenance, tires, tolls, fees)',data:fv.map(function(x){return x[1];}),backgroundColor:css('--c4')}]},
    options:{indexAxis:'y',scales:{x:{stacked:true,ticks:{callback:function(v){return '$'+v.toFixed(1);}},title:{display:true,text:'Dollars per mile'}},y:{stacked:true}},plugins:{legend:{position:'bottom',labels:{boxWidth:12}}}}});
}
function drawStatic(){
  base();var sc=S.scale,mc=D.mc[sc];
  function hist(h,id,lbl){var labels=[],cols=[];for(var i=0;i<h.c.length;i++){var mid=h.lo+h.w*(i+0.5);labels.push((mid/1e6).toFixed(1));cols.push(mid>=0?css('--good'):css('--bad'));}
    mk(id,{type:'bar',data:{labels:labels,datasets:[{label:lbl,data:h.c,backgroundColor:cols,borderWidth:0,categoryPercentage:1,barPercentage:.95}]},options:{scales:{x:{title:{display:true,text:'Annual gain vs diesel, $M'},ticks:{maxTicksLimit:8}},y:{title:{display:true,text:'Share of 4,000 trials'},ticks:{display:false}}},plugins:{legend:{display:false},tooltip:{callbacks:{title:function(c){return '~$'+c[0].label+'M';},label:function(c){return (c.parsed.y/40).toFixed(1)+'% of trials';}}}}}});}
  hist(mc.hist_av,'c-mc-av','Driverless');hist(mc.hist_ev,'c-mc-ev','Tesla Semi');
  setText('mc-av',(mc.Driverless.prob_pos*100).toFixed(0)+'%');setText('mc-ev',(mc.Tesla.prob_pos*100).toFixed(0)+'%');
  setText('mc-av-r',usd(mc.Driverless.p10)+' to '+usd(mc.Driverless.p90));setText('mc-ev-r',usd(mc.Tesla.p10)+' to '+usd(mc.Tesla.p90));
  setText('mc-sc',sc);
  var NM={daas:'Driver-as-a-Service fee ($/mi)',av_miles:'Driverless miles per truck per year',driver:'Human driver cost ($/mi)',av_share:'Share of miles eligible for driverless',av_hw:'Autonomy hardware premium ($)',av_fixed:'Fixed program cost ($/yr)',resid_av:'Resale value after 5 years',ins_av_mult:'Insurance multiplier vs human-driven',r:'Cost of capital',diesel:'Diesel price (no effect: same fuel)'};
  var T=D.tornado.Driverless.filter(function(t){return t.k!=='diesel';});
  mk('c-tor',{type:'bar',data:{labels:T.map(function(t){return NM[t.k];}),datasets:[{label:'Range of annual gain, $M',data:T.map(function(t){return [Math.min(t.at_lo,t.at_hi)/1e6,Math.max(t.at_lo,t.at_hi)/1e6];}),backgroundColor:css('--c1'),borderWidth:0}]},
    options:{indexAxis:'y',scales:{x:{title:{display:true,text:'Annual gain vs diesel, 100-truck fleet, $M (base case about $0.9M)'},ticks:{callback:function(v){return '$'+v+'M';}}}},plugins:{legend:{display:false},tooltip:{callbacks:{label:function(c){var t=T[c.dataIndex];return 'low input '+usd(t.at_lo)+', high input '+usd(t.at_hi);}}}}}});
  var N2={diesel:'Diesel price ($/gal)',elec:'Electricity ($/kWh)',price_ev:'Tesla Semi price',kwh:'kWh per mile',rm_ev:'EV maintenance ($/mi)',charger:'Charger cost per truck',resid_ev:'EV resale value',ev_prod_loss:'Miles lost to charging',incentive:'Purchase incentive ($0 to $120K)'};
  var T2=D.tornado['Tesla Semi'];
  mk('c-tor2',{type:'bar',data:{labels:T2.map(function(t){return N2[t.k];}),datasets:[{label:'Range of annual gain, $M',data:T2.map(function(t){return [Math.min(t.at_lo,t.at_hi)/1e6,Math.max(t.at_lo,t.at_hi)/1e6];}),backgroundColor:css('--c2'),borderWidth:0}]},
    options:{indexAxis:'y',scales:{x:{title:{display:true,text:'Annual gain vs diesel, 100-truck fleet, $M (base case about -$0.7M)'},ticks:{callback:function(v){return '$'+v+'M';}}}},plugins:{legend:{display:false}}}});
}
S.pkgs=800;S.haul=500;
function bind(id,key,fmt,scale){var e=$(id);if(!e)return;function u(){S[key]=parseFloat(e.value)*(scale||1);var o=$(id+'-o');if(o)o.textContent=fmt(parseFloat(e.value));draw();}e.addEventListener('input',u);var o=$(id+'-o');if(o)o.textContent=fmt(parseFloat(e.value));}
function init(){
  bind('i-diesel','diesel',function(v){return '$'+v.toFixed(2);});bind('i-elec','elec',function(v){return '$'+v.toFixed(2);},1);
  bind('i-daas','daas',function(v){return '$'+v.toFixed(2);});bind('i-trucks','trucks',function(v){return Math.round(v);});
  bind('i-av','av_share',function(v){return v+'%';},0.01);bind('i-ev','ev_share',function(v){return v+'%';},0.01);
  bind('i-inc','incentive',function(v){return '$'+Math.round(v/1000)+'K';});
  bind('i-pk','pkgs',function(v){return Math.round(v);});bind('i-haul','haul',function(v){return Math.round(v)+' mi';});
  var segs=document.querySelectorAll('#sc-seg button');
  function pick(n,reset){S.scale=n;segs.forEach(function(b){b.setAttribute('aria-pressed',b.getAttribute('data-s')===n?'true':'false');});
    if(reset){var sc=D.scales[n];S.trucks=sc.trucks;S.av_share=sc.av_share;
      $('i-trucks').value=sc.trucks;$('i-av').value=Math.round(sc.av_share*100);$('i-trucks-o').textContent=sc.trucks;$('i-av-o').textContent=Math.round(sc.av_share*100)+'%';}
    draw();drawStatic();}
  segs.forEach(function(b){b.addEventListener('click',function(){pick(b.getAttribute('data-s'),true);});});
  var rs=$('av-reset');if(rs)rs.addEventListener('click',function(){S.diesel=4.30;S.elec=0.19;S.daas=0.85;S.ev_share=0.6;S.incentive=0;S.pkgs=800;S.haul=500;
    [['i-diesel',4.3],['i-elec',0.19],['i-daas',0.85],['i-ev',60],['i-inc',0],['i-pk',800],['i-haul',500]].forEach(function(x){$(x[0]).value=x[1];var e=$(x[0]+'-o');if(e)e.dispatchEvent&&0;});
    bind('i-diesel','diesel',function(v){return '$'+v.toFixed(2);});$('i-diesel-o').textContent='$4.30';$('i-elec-o').textContent='$0.19';$('i-daas-o').textContent='$0.85';$('i-ev-o').textContent='60%';$('i-inc-o').textContent='$0K';$('i-pk-o').textContent='800';$('i-haul-o').textContent='500 mi';pick(S.scale,true);});
  pick('Medium',true);
  var th=document.getElementById('theme');if(th)th.addEventListener('click',function(){setTimeout(function(){draw();drawStatic();},60);});
  if(window.matchMedia)window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change',function(){setTimeout(function(){draw();drawStatic();},60);});
}
init();
})();
