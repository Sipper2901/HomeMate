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
  button(g,"Foreslå ret",()=>load("dish",{name:name.value,items:items.value}),true);
  const remove=(card,r)=>{
    if(r.remove)button(card,"Fjern",()=>{if(confirm("Fjern "+r.name+"?"))load("discard",{id:r.id});});
  };
  if(dishes.length){
    const poll=group();
    const day=input(poll,"Dato for måltid","date",selectedDay||today);
    const suggestion=el(poll,"b");
    suggestion.setAttribute("aria-live","polite");
    const planButtons=[];
    function suggest(){
      const existing=plans.find(r=>r.day===day.value);
      for(const b of planButtons)b.disabled=!!existing||!day.value;
      roulette.disabled=!!existing;
      if(existing){
        suggestion.textContent="Allerede planlagt · "+existing.name;
        return;
      }
      const fresh=leftovers.filter(r=>r.day>=today && r.day>=day.value);
      for(const rest of fresh){
        const dish=dishes.find(d=>d.items.some(i=>i.trim().toLowerCase()===rest.name.trim().toLowerCase()));
        if(dish){
          suggestion.textContent="Brug rester i "+dish.name+" · "+rest.name+" har udløbsdato "+rest.day;
          return;
        }
      }
      suggestion.textContent="Forslag · "+dishes[0].name;
    }
    day.onchange=suggest;
    const roulette=button(poll,"Drej madrouletten",()=>{suggestion.textContent="🎯 "+dishes[Math.floor(Math.random()*dishes.length)].name;});
    el(poll,"small","Én stemme pr. person. Planlægning nulstiller afstemningen og danner indkøbslisten.");
    for(const r of dishes){
      el(poll,"strong",r.name+" · "+r.votes+" stemmer");
      el(poll,"small",r.items.join(", "));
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
