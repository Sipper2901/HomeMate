import {el,input} from "./calendar.js";
import {sharedBudget} from "./household.js";

export function shoppingStatus(count){
  if(!count)return "Alle varer er krydset af";
  return count===1?"1 vare mangler":count+" varer mangler";
}

export async function mealForDay(host,day){
  if(host.wall||!host.appEnabled("kitchen"))return null;
  const {connection}=host.h,account=host.h.user?.id;
  let timer;
  try{
    const meal=await Promise.race([
      host.h.callWS({type:"homemate/club",view:"meal",payload:{day}}),
      new Promise(resolve=>{timer=setTimeout(()=>resolve(null),5000);})
    ]);
    if(meal?.day!==day||connection!==host.h.connection||account!==host.h.user?.id||
        host.wall||!host.appEnabled("kitchen"))return null;
    if(meal.name!==undefined&&(!Number.isInteger(meal.missing)||meal.missing<0||typeof meal.name!=="string"))return null;
    return meal;
  }catch{return null;}
  finally{clearTimeout(timer);}
}

export function kitchen({host,group,button,data,load,today,actions},selectedDay){
  const dishes=data.kitchen.filter(r=>r.type==="dish").sort((a,b)=>b.votes-a.votes);
  const dated=type=>data.kitchen.filter(r=>r.type===type).sort((a,b)=>a.day.localeCompare(b.day));
  const leftovers=dated("leftover");
  const plans=dated("plan");
  const selected=plans.find(r=>r.day===selectedDay);
  const g=group();
  el(g,"h2","Hvad skal vi spise?");
  if(selectedDay)el(g,"small","Valgt dato · "+selectedDay);
  if(host.data.menumate?.loaded&&host.can("budget"))sharedBudget(host,g);
  if(host.data.postmate?.loaded&&host.can("automation")&&host.can("tasks")&&host.appEnabled("automation")&&host.appEnabled("taskmate")){
    button(g,"Planlæg fast tjek af rester",()=>host.show("automation",{leftovers:true}));
    button(g,"Planlæg en fast indkøbsopgave",()=>host.show("automation",{shopping:true}));
  }
  const name=input(g,"Ret","text"),items=input(g,"Ingredienser adskilt af komma","text","",{maxLength:600});
  const details=el(g,"details");
  el(details,"summary","Tid, pris og portioner (valgfrit)");
  const fields=[["minutes","Minutter",1440],["price","Samlet pris i hele kr.",100000],["portions","Portioner",100]]
    .map(([key,title,max])=>[key,input(details,title,"number","",{min:1,max,step:1})]);
  button(g,"Foreslå ret",()=>{
    const payload={name:name.value,items:items.value};
    for(const [key,field] of fields){
      if(!field.validity.valid){details.open=true;field.reportValidity();return;}
      if(field.value)payload[key]=field.valueAsNumber;
    }
    load("dish",payload);
  },true);
  const remove=(card,r)=>{
    if(r.remove)button(card,"Fjern",()=>{if(confirm("Fjern "+r.name+"?"))load("discard",{id:r.id});});
  };
  if(dishes.length){
    const poll=group();
    const day=input(poll,"Dato for måltid","date",selectedDay||today);
    const limit=input(poll,"Højst antal minutter (valgfrit)","number","",{min:1,max:1440});
    const budget=input(poll,"Højst kr. pr. portion (valgfrit)","number","",{min:1});
    const unit=r=>r.price&&r.portions?r.price/r.portions:null;
    let choices=[];
    const suggestion=el(poll,"b");
    suggestion.setAttribute("aria-live","polite");
    const planButtons=[];
    function suggest(){
      const existing=plans.find(r=>r.day===day.value);
      for(const b of planButtons)b.disabled=!!existing||!day.value;
      choices=dishes.filter(r=>(!limit.value||(r.minutes&&r.minutes<=+limit.value))&&
        (!budget.value||(unit(r)&&unit(r)<=+budget.value)));
      roulette.disabled=!!existing||!choices.length||!day.value;
      if(existing){
        suggestion.textContent="Allerede planlagt · "+existing.name;
        return;
      }
      if(!day.value||!choices.length){
        suggestion.textContent=day.value?"Ingen forslag med kendte tal inden for dine grænser.":"Vælg en dato.";
        return;
      }
      const fresh=leftovers.filter(r=>r.day>=today && r.day>=day.value);
      for(const rest of fresh){
        const dish=choices.find(d=>d.items.some(i=>i.trim().toLowerCase()===rest.name.trim().toLowerCase()));
        if(dish){
          suggestion.textContent="Brug rester i "+dish.name+" · "+rest.name+" har udløbsdato "+rest.day;
          return;
        }
      }
      const recent=new Set(plans.filter(r=>{
        const gap=(Date.parse(day.value)-Date.parse(r.day))/86400000;
        return gap>0&&gap<=7;
      }).map(r=>r.name.trim().toLowerCase()));
      const varied=choices.find(r=>!recent.has(r.name.trim().toLowerCase()));
      suggestion.textContent="Forslag · "+(varied||choices[0]).name;

    }
    day.onchange=limit.oninput=budget.oninput=suggest;
    el(poll,"small","Grænser gælder forslag og roulette. Retter uden de valgte tal springes over. Forslag prioriterer rester, derefter variation i forhold til de sidste syv dage.");
    const roulette=button(poll,"Drej madrouletten",()=>{suggestion.textContent="🎯 "+choices[Math.floor(Math.random()*choices.length)].name;});
    el(poll,"small","Én stemme pr. person. Planlægning nulstiller afstemningen og danner indkøbslisten.");
    for(const r of dishes){
      el(poll,"strong",r.name+" · "+r.votes+" stemmer");
      el(poll,"small",r.items.join(", "));
      const facts=[r.minutes&&r.minutes+" min.",r.price&&r.price+" kr.",r.portions&&r.portions+" portioner",
        unit(r)&&unit(r).toLocaleString("da-DK",{maximumFractionDigits:2})+" kr. pr. portion"].filter(Boolean);
      if(facts.length)el(poll,"small",facts.join(" · "));
      if(host.appEnabled("inventory")){
        const status=el(poll,"small");
        status.setAttribute("aria-live","polite");
        const check=button(poll,"Tjek lager til "+r.name,async()=>{
          if(host.wall||!host.appEnabled("inventory"))return;
          const {connection,user}=host.h;
          check.disabled=true;status.textContent="Tjekker lager…";
          try{
            const matches=await host.h.callWS({type:"homemate/club",view:"pantry",payload:{id:r.id}});
            if(!check.isConnected||connection!==host.h.connection||user.id!==host.h.user?.id||
               host.wall||!host.appEnabled("inventory")){status.textContent="";return;}
            const found=r.items.filter(i=>Object.hasOwn(matches,i)).map(i=>i+(matches[i]==="low"?" (lav beholdning)":""));
            status.textContent=found.length?"På lager · "+found.join(", ")+". Tjek selv mængder.":"Ingen navne matchede varer på lager.";
          }catch{status.textContent="Kunne ikke tjekke lageret. Prøv igen.";}
          finally{check.disabled=false;}
        });
      }
      const a=actions(poll);
      button(a,r.mine?"Træk stemme":"Stem",()=>load("vote",{id:r.id}));
      planButtons.push(button(a,"Planlæg",()=>load("plan",{id:r.id,day:day.value}),true));remove(a,r);
    }
    suggest();
  }
  for(const r of plans){
    const card=group();
    el(card,"h2",r.day+" · "+r.name);
    if(r===selected)g.before(card);
    el(card,"strong","Indkøb · "+shoppingStatus(r.done.filter(done=>!done).length));
    r.items.forEach((item,i)=>{
      const box=input(card,item,"checkbox",r.done[i]);
      box.onchange=()=>load("check",{id:r.id,index:i+1,done:box.checked});
    });
    if(host.data.menumate?.loaded){
      const list=r.items.filter((_,i)=>!r.done[i]);
      if(list.length)button(card,"Kopiér manglende varer til MenuMate",async e=>{
        const b=e.currentTarget;b.disabled=true;
        try{
          await host.h.callService("menumate","add_shopping_item",{item:list.join("\n")});
          b.textContent="Sendt til MenuMate";
        }catch{b.textContent="Kunne ikke sende. Prøv igen";b.disabled=false;}
      });
    }
    remove(card,r);
  }
  const rest=group();
  el(rest,"h2","Rester");
  const food=input(rest,"Mad eller råvare","text"),day=input(rest,"Udløbsdato","date",today);
  button(rest,"Gem rest",()=>load("leftover",{name:food.value,day:day.value}));
  for(const r of leftovers){
    const a=actions(rest);
    el(a,"b",r.name+" · "+r.day+(r.day<today?" · Udløbet":r.day===today?" · I dag":""));
    remove(a,r);
  }
}
