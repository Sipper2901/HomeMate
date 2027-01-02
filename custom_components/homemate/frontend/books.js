import {sharedBudget} from "./household.js";
import {el, input, choose, dayName, nextDay} from "./calendar.js";
import {dateParts} from "./dashboard.js";

export const books={
  petmate:["PetMate","Foder, pleje og dyrlæge","paw","#a44468"],
  carmate:["CarMate","Service, syn og kilometer","car","#3568a2"],
  budgetmate:["BudgetMate","Månedsbudget og abonnementer","wallet","#176a53"]
};
const categories={
  petmate:["Foder","Vand","Gåtur","Leg","Pleje","Medicin","Dyrlæge","Andet"],
  carmate:["Service","Syn","Brændstof","Opladning","Andet"],
  budgetmate:["Indtægt","Udgift","Abonnement","Budgetgrænse"]
};

export async function records(host,id){
  const response=await host.h.callWS({type:"frontend/get_user_data",key:"homemate_"+id});
  if(!response || !Object.hasOwn(response,"value") || (response.value!=null && !Array.isArray(response.value)))throw Error();
  return response.value || [];
}

const taskName=r=>r.real?r.real+" · "+r.name:r.name;

export function upcoming(id,items,today){
  return items.filter(r=>!r.done && r.kind!=="Budgetgrænse" && !r.monthly && r.date<=today).map(r=>({
    app:id,id:id+":"+r.key,text:taskName(r),linked:!!r.real,note:r.kind+" · "+dayName(r.date),
    level:r.date<today?"now":"today"
  }));
}

export async function openBook(host,main,id){
  const [name,desc]=books[id];
  el(main,"h1",name);
  if(id==="petmate")host.action(main,"Fælles pasning",()=>host.show("care"),"secondary");
  if(id==="budgetmate"&&host.can("budget"))sharedBudget(host,main);
  el(main,"p",desc+" · Kun på din Home Assistant-konto.");
  const status=el(main,"p","Henter …");status.setAttribute("role","status");
  const area=el(main,"div");
  let items;
  try {items=await records(host,id);}
  catch{status.textContent="Kan ikke hente dine oplysninger. Åbn modulet igen.";return;}
  if(!main.isConnected)return;
  status.textContent="";
  const budget=id==="budgetmate",car=id==="carmate",today=dateParts(host.h).day;
  const money=n=>(n/100).toLocaleString("da-DK",{style:"currency",currency:host.h.config.currency || "DKK"});
  async function commit(next){
    if(area.inert)return;
    const h=host.h;
    area.inert=true;status.textContent="Gemmer …";
    try{
      const latest=await records(host,id);
      if(!area.isConnected || h.user.id!==host.h.user.id)return;
      if(JSON.stringify(latest)!==JSON.stringify(items)){
        status.textContent="Listen er ændret på en anden skærm. Åbn modulet igen før du gemmer.";return;
      }
      await h.callWS({type:"frontend/set_user_data",key:"homemate_"+id,value:next});
      items=next;host.bookCache=null;status.textContent="Gemt";paint();
    }catch{status.textContent="Kunne ikke bekræfte ændringen. Tjek forbindelsen og åbn modulet igen.";}
    finally{area.inert=false;}
  }
  function edit(item={}){
    status.textContent="";area.replaceChildren();
    const form=el(area,"form","","group");
    const title=input(form,budget?"Navn":car?"Bil og opgave":"Dyr og opgave","text",item.name || "",{required:true,maxLength:85});
    const kind=choose(form,"Kategori",categories[id].map(k=>[k,k]),item.kind);
    const date=input(form,budget?"Dato":"Dato for opgaven","date",item.date || today,{required:true});
    const real=id==="petmate"&&input(form,"Rigtigt kæledyr (valgfrit)","text",item.real||"",{maxLength:40,placeholder:"Fx Bella"});
    const repeat=real&&choose(form,"Gentag efter udførelse",[["0","Kun én gang"],["1","Dagligt"],["7","Ugentligt"]],String(item.repeat||0));
    if(real)el(form,"small","Skriv dyrets navn for at vise opgaven hos dit virtuelle dyr. Brug fx Frisk vand som opgavetitel.");
    const cost=input(form,"Beløb i "+(host.h.config.currency || "DKK"),"number",item.cost?item.cost/100:"",{min:0,max:100000000,step:0.01,required:budget});
    const km=car && input(form,"Kilometertæller","number",item.km ?? "",{min:0,max:9999999});
    const monthly=budget && input(form,"Gentag hver måned fra denne måned","checkbox",item.monthly);
    if(budget) el(form,"small","Gentagne poster medregnes i månedsoversigten, indtil du redigerer eller sletter dem.");
    const due=car&&input(form,"Næste service ved km (valgfrit)","number",item.due||"",{min:1,max:9999999});
    const note=input(form,"Bemærkning","text",item.note || "",{maxLength:200});
    el(form,"button","Gem");
    host.action(area,"Annuller",paint,"secondary");
    form.onsubmit=e=>{
      e.preventDefault();
      if(!title.value.trim())return;
      const record={...item,key:item.key || crypto.randomUUID?.() || String(Date.now()),name:title.value.trim(),
        kind:kind.value,date:date.value,cost:Math.round(Number(cost.value)*100),note:note.value.trim(),
        km:km?km.value:"",monthly:!!monthly?.checked,done:!!item.done};
      if(car)record.due=due.value;
      if(real){
        record.real=real.value.trim();
        record.repeat=Number(repeat.value);
        if(record.date!==item.date||record.repeat!==item.repeat)delete record.previous;
      }
      commit(item.key?items.map(r=>r.key===item.key?record:r):[...items,record]);
    };
    title.focus();
  }
  let month=today.slice(0,7);
  function paint(){
    area.replaceChildren();
    host.action(area,budget?"Tilføj post":"Tilføj opgave",()=>edit());
    const monthBox=el(area,"div","","group");
    const field=input(monthBox,"Måned","month",month);
    field.onchange=()=>{if(field.value){month=field.value;paint();}};
    const current=items.filter(r=>r.date.slice(0,7)===month || (r.monthly && r.date.slice(0,7)<month));
    const sum=match=>current.filter(match).reduce((n,r)=>n+r.cost,0);
    const expenses=sum(r=>!["Indtægt","Budgetgrænse"].includes(r.kind));
    el(monthBox,"strong","Udgifter · "+money(expenses));
    if(budget){
      const income=sum(r=>r.kind==="Indtægt"), limit=sum(r=>r.kind==="Budgetgrænse");
      el(monthBox,"span","Tilbage af indtægt · "+money(income-expenses));
      if(limit)el(monthBox,"span","Tilbage i budgettet · "+money(limit-expenses),expenses>limit?"flag":"");
    }
    const rows=budget?current:items;
    if(!rows.length)el(area,"p",budget?"Ingen poster i den valgte måned.":"Tilføj en opgave. Den vises på forsiden, når det er tid.");
    for(const item of [...rows].sort((a,b)=>Number(a.done)-Number(b.done)||a.date.localeCompare(b.date))){
      const line=el(area,"div","","group");
      el(line,"strong",taskName(item));
      if(car&&item.due&&!item.done){
        const left=Number(item.due)-Number(item.km);
        el(line,"b",item.km?(left>0?left+" km til service":"Service er forfalden"):"Service ved "+item.due+" km",item.km&&left<=500?"flag":"");
      }
      if(item.repeat)el(line,"small",item.repeat===1?"Dagligt":"Ugentligt");
      if(item.completed)el(line,"small","Sidst udført "+item.completed);
      el(line,"small",[item.kind,item.date,item.monthly?"Hver måned":"",item.cost?money(item.cost):"",item.km?item.km+" km":"",item.note].filter(Boolean).join(" · "));
      const bar=el(line,"div","","actions");
      if(id==="petmate"){
        const undo=item.done||!!item.previous;
        const finish=host.action(bar,item.done?"Markér som ugjort":"Markér udført",()=>{
          const day=dateParts(host.h).day;
          if(!item.done&&item.real&&!confirm("Har du udført opgaven i virkeligheden? "+taskName(item)))return;
          const changed={...item,done:!item.done,completed:item.done?"":day};
          if(!item.done&&item.repeat){
            changed.previous={date:item.date,completed:item.completed||""};
            changed.done=false;
            changed.date=nextDay(day,item.repeat);
          }
          commit(items.map(r=>r.key===item.key?changed:r));
        });
        finish.disabled=!!item.repeat&&!item.done&&item.date>dateParts(host.h).day;
        if(undo&&item.previous)host.action(bar,"Fortryd seneste pasning",()=>{
          const changed={...item,...item.previous};
          delete changed.previous;
          commit(items.map(r=>r.key===item.key?changed:r));
        },"secondary");
      }else if(!budget)host.action(bar,item.done?"Markér som ugjort":"Markér udført",()=>commit(items.map(r=>r.key===item.key?{...r,done:!r.done}:r)));
      host.action(bar,"Rediger",()=>edit(item),"secondary");
      host.action(bar,"Slet",()=>{if(confirm("Slet "+item.name+"?"))commit(items.filter(r=>r.key!==item.key));},"secondary");
    }
  }
  paint();
}

export async function personalAgenda(host,stamp){
  const ids=["petmate","carmate"].filter(id=>host.prefs.enabled?.[id]===true && host.prefs.apps?.[id]!==false);
  const scope=JSON.stringify([host.h.user?.id,host.h.user?.is_admin,host.rights,stamp.day]);
  const connection=host.h.connection;
  let cache=host.bookCache;
  if(cache?.scope!==scope || cache.connection!==connection){
    cache=host.bookCache={scope,connection,entries:new Map()};
  }
  for(const id of cache.entries.keys())if(!ids.includes(id))cache.entries.delete(id);
  const results=await Promise.all(ids.map(async id=>{
    let entry=cache.entries.get(id);
    if(!entry || Date.now()-entry.time>=30000){
      const end=Date.parse(stamp.day)+7*86400000;
      entry={time:Date.now(),result:records(host,id).then(rows=>({
        today:upcoming(id,rows,stamp.day),
        week:rows.filter(r=>!r.done && r.date>=stamp.day && Date.parse(r.date)<end)
          .map(r=>({app:id,day:r.date,time:"",text:taskName(r)}))
      }))};
      cache.entries.set(id,entry);
    }
    try{
      const data=await entry.result;
      if(host.bookCache===cache && cache.entries.get(id)===entry)return data;
    }catch{
      if(cache.entries.get(id)===entry)cache.entries.delete(id);
    }
    return null;
  }));
  return {today:results.flatMap(r=>r?.today||[]),week:results.flatMap(r=>r?.week||[]),error:results.includes(null)};
}
