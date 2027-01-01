import { panel } from "./planner-ui.js";
export function forecast(history) {
  const dates=[...new Set(history.map(x=>Date.parse(x.day)).filter(Number.isFinite))].sort((a,b)=>a-b);
  if(dates.length<3) return "";
  const gaps=dates.slice(1).map((day,i)=>day-dates[i]).sort((a,b)=>a-b);
  const mid=Math.floor(gaps.length/2);
  return new Date(dates.at(-1)+(gaps[mid]+gaps[gaps.length-1-mid])/2).toISOString().slice(0,10);
}

export function upkeep(tasks,today) {
  return tasks.map(x=>{
    const day=x.due || forecast(x.history);
    const costs=x.history.map(y=>y.cost).filter(n=>Number.isFinite(n)&&n>=0).sort((a,b)=>a-b);
    const n=costs.length;
    return {x,day,days:(Date.parse(day)-Date.parse(today))/86400000,
      cost:n?(costs[Math.floor(n/2)]+costs[Math.floor((n-1)/2)])/2:null};
  }).filter(x=>x.day && x.days<=90).sort((a,b)=>a.days-b.days);
}

export function example(da) {
  const t=(dk,en)=>da?dk:en;
  const h={states:{},user:{id:"example"},config:{time_zone:"UTC"}};
  const today="2028-04-03";

  const thing={name:t("Ventilation","Ventilation unit"),bought:"2025-03-12",parts:[{name:t("Filter","Filter"),number:"A1"}]};
  const task={name:t("Skift filter","Replace filter"),due:"2028-04-10",
    history:["2027-01-10","2027-06-10","2027-11-10"].map(day=>({day,cost:120}))};
  return {sample:true,_hass:h,lang:!da,money:n=>n+" kr.",thing:()=>thing,data:{things:[thing],tasks:[task],today}};
}

export function openPlanner(app) {
  const {section,t,node,input,live,notes,select,advice}=panel(app._hass,app.lang?"Workshop":"Værksted",!app.lang, {app:"FixMate",sample:!!app.sample,start:["Tilføj en ting, dens købsdato og en serviceopgave.","Add an item, its purchase date and a service task."],help:["Prøv at angive levetiden. Udskiftningsåret er et skøn. Servicefristen har forrang.","Try entering a lifespan. Replacement year is an estimate. Follow the service deadline."],demo:danish=>openPlanner(example(danish))});
  const {tasks,things}=app.data;
  const next=upkeep(tasks,app.data.today);
  const known=next.filter(x=>x.cost!==null);
  const first=next[0];
  const budget=advice("fix",[
    first && ["service",first.x.title||first.x.name,first.day+" · "+(first.x.due?t("Planlagt frist","Scheduled deadline"):t("Skøn fra tidligere intervaller","Estimated from previous intervals"))],
    known.length && ["cost",app.money(known.reduce((sum,x)=>sum+x.cost,0)),t("Forfaldne og næste 90 dage · medianpris for ","Due and next 90 days · median cost for ")+known.length+" / "+next.length+t(" opgaver, én gang hver."," tasks, once each.")],
  ],t("Ingen kendte frister de næste 90 dage.","No known deadlines in the next 90 days."));
  const dated=things.filter(x=>x.bought && x.bought<=app.data.today);
  if(dated.length) {
    const thing=select(budget,t("Planlæg udskiftning","Plan replacement"),dated.map(x=>x.name));
    const years=input(budget,t("Forventet levetid fra producenten (år)","Manufacturer's expected lifespan (years)"),"","number");
    years.min="1"; years.max="100"; years.step="1";
    live(budget,()=>t("Planlægningsår ud fra købsdato · ","Planning year based on purchase date · ")+(+dated[thing.selectedIndex].bought.slice(0,4)+ +years.value));
  }
  const care=section(t("Næste vedligehold","Next maintenance"),"care");
  node(care,"p",t("Skøn ud fra medianen af intervaller mellem mindst tre udførelser. Følg altid serviceplanen.","Estimated from median gaps between at least three visits. Always follow the service schedule."));
  const estimates=tasks.map(x=>[forecast(x.history),x]).filter(([day])=>day).sort(([a],[b])=>a.localeCompare(b));
  for(const [day,x] of estimates) node(care,"p",[day,app.thing(x.thing)?.name,x.name,x.needs].filter(Boolean).join(" · "));
  if(!estimates.length) node(care,"p",t("Mangler historik.","Not enough history."));
  const parts=section(t("Reservedelslager","Spare parts"),"parts");
  for(const x of things) for(const p of x.parts) node(parts,"p",[x.name,p.name,p.number].filter(Boolean).join(" · "));
  const name=input(parts,t("Del","Part"));
  const qty=input(parts,t("På lager","In stock"),1,"number");
  const min=input(parts,t("Minimum","Minimum"),1,"number");
  qty.step=min.step="1";
  notes(parts,t("Gem optælling","Save count"),"fix.stock",()=>name.value.trim() && qty.value && min.value && qty.checkValidity() && min.checkValidity() ?
    name.value.trim()+" · "+qty.value+" / "+min.value+(+qty.value< +min.value?t(" · Bestil "," · Order ")+(+min.value-qty.value):""):"");
  const recall=section(t("Tilbagekaldelser","Recalls"),"recall");
  node(recall,"p",t("Kopiér modelnummeret fra en officiel advarsel. Tjek selv serie og år. Ingen automatisk overvågning.","Copy a model from an official notice. Verify series and year. No automatic monitoring."));
  const query=input(recall,t("Modelnummer","Model number"));
  live(recall,()=>things.filter(x=>query.value.trim() && x.model?.toLowerCase().includes(query.value.trim().toLowerCase())).map(x=>[x.name,x.brand,x.model].join(" · ")).join("\n")||t("Intet match i dine ting.","No match among your items."));
  const link=node(recall,"a","EU Safety Gate");
  link.href="https://ec.europa.eu/safety-gate-alerts/screen/webReport";
  link.target="_blank";
  link.rel="noopener noreferrer";
  notes(section(t("Renovering","Renovation"),"notes"),t("Projekt og næste trin","Project and next step"),"fix.projects");
}
