import {el,input} from "./calendar.js";
import {dateParts} from "./dashboard.js";

function dates(host){
  try{
    const rows=JSON.parse(localStorage.getItem(host.prefKey+".dates"));
    return Array.isArray(rows)?rows.sort((a,b)=>a.day.localeCompare(b.day)):[];
  }catch{return [];}
}
function remaining(row,today){
  const n=Math.round((Date.parse(row.day)-Date.parse(today))/86400000);
  return row.name+" · "+(n<0?"Afholdt":n===0?"I dag 🎉":n===1?"I morgen":n+" dage");
}
export function nextEvent(host,today){
  const row=dates(host).find(r=>r.day>=today);
  return row?remaining(row,today):"";
}

export function moments(host,main){
  main.className="wizard";
  el(main,"h1","Nedtællinger og roulette");
  host.action(main,"Samlet Wrapped",()=>host.show("wrapped"),"secondary");
  host.action(main,"Synkroniserede nedtællinger",()=>host.show("events"),"secondary");
  const today=dateParts(host.h).day;
  const form=el(main,"form","","group");
  el(form,"strong","Mine nedtællinger");
  el(form,"small","Gemmes på denne enhed. Næste begivenhed vises på din forside.");
  const name=input(form,"Begivenhed","text","",{required:true,maxLength:60,placeholder:"Fx sommerferie"});
  const day=input(form,"Dato for begivenheden","date",today,{required:true,min:today});
  el(form,"button","Gem nedtælling").type="submit";
  const list=el(main,"div");
  function paint(){
    list.replaceChildren();
    const rows=dates(host);
    rows.forEach((row,i)=>{
      const card=el(list,"div","","group");
      el(card,"strong",remaining(row,today)).style.overflowWrap="anywhere";
      el(card,"small",row.day);
      host.action(card,"Kopiér til min konto",async e=>{
        const b=e.currentTarget;b.disabled=true;
        try{
          await host.h.callWS({type:"homemate/club",view:"events",op:"event",payload:{name:row.name,day:row.day}});
          b.textContent="Gemt på konto";
        }catch{b.textContent="Kunne ikke kopiere";b.disabled=false;}
      },"secondary");
      host.action(card,"Fjern "+row.name,()=>{
        if(confirm("Fjern "+row.name+"?"))write(rows.filter((_,index)=>index!==i));
      },"secondary");
    });
  }
  function write(rows){
    try{localStorage.setItem(host.prefKey+".dates",JSON.stringify(rows));paint();return true;}
    catch{el(list,"p","Kunne ikke gemme på enheden.");return false;}
  }
  form.onsubmit=e=>{
    e.preventDefault();
    if(name.value.trim()&&write([...dates(host),{name:name.value.trim(),day:day.value}]))form.reset();
  };
  paint();
  const pick=el(main,"div","","group");
  el(pick,"strong","Jeg kan ikke beslutte mig");
  const options=el(el(pick,"label","Ét forslag pr. linje"),"textarea");
  options.rows=5;
  options.maxLength=1200;
  options.value=["Filmaften","Gåtur","Brætspil","Bag en kage"].join("\n");
  const result=el(pick,"strong");
  result.setAttribute("role","status");
  result.style.overflowWrap="anywhere";
  const spin=host.action(pick,"Drej rouletten",()=>{
    const choices=[...new Set(options.value.split("\n").map(x=>x.trim()).filter(Boolean))];
    if(choices.length<2){result.textContent="Skriv mindst to forskellige forslag.";return;}
    spin.disabled=options.disabled=true;
    const winner=choices[Math.floor(Math.random()*choices.length)];
    let turns=matchMedia("(prefers-reduced-motion: reduce)").matches?0:10;
    const tick=()=>{
      if(!pick.isConnected)return;
      if(turns-->0){
        spin.textContent=choices[turns%choices.length];
        setTimeout(tick,120-turns*7);
      }else{
        result.textContent="🎯 "+winner;
        spin.textContent="Drej rouletten";
        spin.disabled=options.disabled=false;
      }
    };
    tick();
  });
  if(host.can("statistics")&&host.data.postmate?.loaded){
    const wrapped=el(main,"div","","group wrapped");
    el(wrapped,"strong","HomeMate Wrapped · Familiens fire uger");
    host.action(wrapped,"Vis familiens resultater",async e=>{
      const button=e.currentTarget;
      button.disabled=true;
      try{
        const {activity}=await host.h.callWS({type:"homemate/household",tablet:true});
        if(!wrapped.isConnected)return;
        if(!activity?.weeks?.length)throw Error();
        const weeks=activity.weeks;
        const total=k=>weeks.reduce((sum,w)=>sum+w[k],0);
        el(wrapped,"h2",total("count")+" opgaver · "+total("xp")+" XP");
        el(wrapped,"small","Fra "+weeks[0].start+" til i dag. Den aktuelle uge er i gang.");
        const peak=Math.max(1,...weeks.map(w=>w.count));
        for(const w of weeks){
          const label=el(wrapped,"label",w.start+" · "+w.count+" opgaver");
          const bar=el(label,"progress");
          bar.max=peak;bar.value=w.count;
        }
        button.remove();
      }catch{button.textContent="Kunne ikke hente aktivitet. Prøv igen";button.disabled=false;}
    },"secondary");
  }
}
