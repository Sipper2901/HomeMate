import {el,input} from "./calendar.js";

export const organizers={
  clean:["CleanMate","Rengøringsplan for hvert rum","🧹"],
  garden:["GardenMate","Vanding, gødning og havearbejde","🌱"],
  travel:["TravelMate","Rejser og fælles pakkelister","🧳"],
  inventory:["InventoryMate","Beholdning og genbestilling","📦"],
  birthday:["BirthdayMate","Fødselsdage år efter år","🎂"],
  fun:["FunMate","Quiz og tegn og gæt","🎲"],
  memory:["MemoryMate","En fælles mindebog","📖"],
  energy:["EnergyMate","Sammenlign forbrug og besparelser","⚡"]
};
function birthday(date,today){
  let year=Number(today.slice(0,4));
  for(;;year++){
    const d=year+date.slice(4);
    if(d>=today&&d>=date&&new Date(d).toISOString().startsWith(d))return d;
  }
}
function drawGame(g,button){
  const words=["En søsyg robot","En kat på ski","En sur banan","En cyklende pingvin","Et flyvende hus","En sovende drage","En hund i rummet"];
  el(g,"h3","Tegn og gæt");
  const hint=el(g,"p","Lad tegneren kigge alene. Skjul ordet og tegn på papir.");
  let word="",end=0;
  button(g,"Træk et kort",()=>{word=words[Math.floor(Math.random()*words.length)];hint.textContent=word;end=0;});
  button(g,"Skjul og start",()=>{
    if(!word)return;
    end=Date.now()+60000;hint.textContent="Gæt inden ét minut!";
  });
  button(g,"Vis svar",()=>{
    if(word)hint.textContent=word+(end?(Date.now()<=end?" · Inden for tiden":" · Tiden er gået"):"");
  });
}
function energyAdvice(host,card,button){
  el(card,"h2","Hvornår er strømmen billigst?");
  el(card,"small","Sammenlign start nu med WattMates billigste tidspunkt. Ingen apparater startes.");
  const form=el(card,"form","","group");
  const duration=input(form,"Varighed i minutter","number",90,{min:1,max:5760,required:true});
  const usage=input(form,"Forventet forbrug i kWh","number",1,{min:0.01,max:1000,step:0.01,required:true});
  const runs=input(form,"Antal ens kørsler","number",1,{min:1,max:4,required:true});
  el(form,"small","Angiv tid og forbrug pr. kørsel. Vi regner med jævnt forbrug og lægger kørslerne lige efter hinanden.");
  const hours=input(form,"Skal være færdig inden for antal timer","number",24,{min:1,max:96,required:true});
  const submit=el(form,"button","Find billigste tidspunkt");
  const result=el(card,"p");result.setAttribute("role","status");
  const price=host.data.wattmate.price_entity;
  const unit=host.h.states[price]?.attributes.unit_of_measurement;
  let token=0;
  form.oninput=()=>{token++;submit.disabled=false;result.textContent="";};
  form.onsubmit=async e=>{
    e.preventDefault();
    const count=+runs.value, minutes=+duration.value;
    const data={minutes:minutes*count,kwh:Math.round(+usage.value*100)*count/100,within:+hours.value*60};
    if(data.kwh>1000){result.textContent="Det samlede forbrug må højst være 1.000 kWh.";return;}
    if(data.minutes>data.within){result.textContent="Fristen er kortere end varigheden.";return;}
    const id=++token;
    submit.disabled=true;result.textContent="Henter priser…";
    try{
      const estimate=await host.h.callWS({type:"mates/do",action:"energy_window",data});
      if(id!==token||!card.isConnected)return;
      const start=Date.parse(estimate?.start),end=Date.parse(estimate?.end);
      if(!(end-start>=data.minutes*60000)||!Number.isFinite(estimate.cost)){
        result.textContent="Ingen sammenhængende periode med kendte priser. Prøv en anden frist.";return;
      }
      const at=v=>new Date(v).toLocaleString("da-DK",{timeZone:host.h.config.time_zone,weekday:"short",hour:"2-digit",minute:"2-digit"});
      const currency=host.h.config.currency||"DKK";
      const money=n=>n.toLocaleString("da-DK",{minimumFractionDigits:2,maximumFractionDigits:2})+" "+(currency==="DKK"?"kr.":currency);
      const saving=estimate.now-estimate.cost;
      result.textContent=at(estimate.start)+" – "+at(estimate.end)+" · "+money(estimate.cost)+
        (!Number.isFinite(estimate.now)?" · Startpris ukendt":saving>=0.005?" · Spar ca. "+money(saving)+" i forhold til nu":" · Ingen besparelse ved at vente");
      if(count>1){
        for(let i=0;i<count;i++){
          const from=start+i*minutes*60000;
          el(result,"br");
          el(result,"span","Kørsel "+(i+1)+" · "+at(from)+" – "+at(from+minutes*60000));
        }
      }
    }catch{if(id===token)result.textContent="Tjek WattMate og din adgang til elpriser.";}
    finally{if(id===token)submit.disabled=false;}
  };
  if(host.can("automation")&&host.can("tasks")&&price&&unit&&host.data.postmate?.loaded&&host.appEnabled("automation")&&host.appEnabled("taskmate")){
    button(card,"Lav en opgave ved lav elpris",()=>host.show("automation",{source:price,unit}));
  }
}

export function organize({host,data,group,actions,button,view:k,today,load}){
  if(k==="energy"&&host.data.wattmate?.loaded)energyAdvice(host,group(),button);
  const g=group(),fields={};
  const text=(key,title,value="",type="text",attrs={})=>fields[key]=input(g,title,type,value,attrs);
  const number=(key,title,value=1)=>text(key,title,value,"number",{min:1,max:100000});
  const recurring=k==="clean"||k==="garden";
  const names={clean:"Rengøringsopgave",garden:"Haveopgave",travel:"Rejsemål",inventory:"Vare",
    birthday:"Fødselar",fun:"Quizspørgsmål",memory:"Overskrift",energy:"Tiltag eller periode"};
  if(k==="fun")drawGame(g,button);
  text("name",names[k]);
  if(!["inventory","fun"].includes(k))text("day",recurring?"Næste gang":k==="birthday"?"Fødselsdato":k==="travel"?"Afrejse":"Dato",today,"date");
  if(recurring){
    text("place",k==="clean"?"Rum":"Plante eller bed");number("interval","Dage mellem hver gang",7).max=365;
  }
  if(k==="inventory"){text("place","Placering");number("qty","Antal");number("minimum","Genbestil ved");}
  if(k==="travel")text("items","Pakkeliste · adskil med komma","Pas, oplader, tandbørste");
  if(k==="fun")text("answer","Facit","", "password");
  if(k==="memory"){
    fields.story=el(el(g,"label","Fortæl om dagen"),"textarea");
    fields.story.rows=5;fields.story.maxLength=1500;
  }
  if(k==="energy"){
    button(g,"Vis energimålere",()=>host.show("energyMeters"));
    el(g,"small","Brug sammenlignelige perioder og samme enhed.");
    number("before","Før · kWh",100);number("after","Efter · kWh",90);number("price","Pris · øre/kWh",200).max=5000;
  }
  button(g,"Tilføj",()=>load(k,Object.fromEntries(Object.entries(fields).map(([key,f])=>[key,f.type==="number"?+f.value:f.value]))),true);
  const rows=data.lists.filter(r=>r.type===k);
  if(k==="birthday")for(const r of rows)r.next=birthday(r.day,today);
  const order=r=>r.next||r.day||r.name;
  rows.sort((a,b)=>order(a).localeCompare(order(b),"da")*(k==="memory"?-1:1));
  if(k==="inventory"){
    const low=rows.filter(r=>r.qty<=r.minimum);
    if(low.length)el(g,"b","Køb snart · "+low.map(r=>r.name).join(", "),"flag");
  }
  for(const r of rows){
    const c=group(),id=r.id;
    el(c,"h2",r.name);
    if(r.place)el(c,"strong",r.place);
    if(r.day&&!r.next)el(c,"small",r.day);
    if(recurring){
      el(c,"p","Hver "+r.interval+". dag"+(r.by?" · Sidst "+r.last+" af "+r.by:""));
      if(r.day<=today)button(c,"Udført i dag",()=>load("finish",{id}),true);
    }
    if(k==="inventory"){
      el(c,"b",r.qty+" stk. · grænse "+r.minimum+(r.by?" · "+r.by+" "+r.last:""));
      const n=input(c,"Ændring","number",1,{min:1});
      const a=actions(c);
      for(const take of [false,true])button(a,take?"Tag ud":"Læg til",()=>load("stock",{id,take,qty:+n.value}));
    }
    if(k==="travel"){
      el(c,"b",Object.keys(r.packed).length+" / "+r.items.length+" pakket");
      r.items.forEach((v,i)=>{
        const who=r.packed[i+1];
        const box=input(c,v+(who?" · "+who:""),"checkbox",!!who);
        box.onchange=()=>load("pack",{id,index:i+1,packed:box.checked});
      });
    }
    if(k==="birthday"){
      const days=Math.round((Date.parse(r.next)-Date.parse(today))/86400000);
      el(c,"p",(days?days+" dage · "+r.next:"I dag 🎉")+" · "+(+r.next.slice(0,4)- +r.day.slice(0,4))+" år");
    }
    if(k==="fun"){
      if(r.answer)el(c,"b",(r.own?"Facit":r.correct?"Rigtigt":"Forkert")+" · "+r.answer);
      else{
        const answer=input(c,"Ét gæt","text");
        button(c,"Svar",()=>load("answer",{id,answer:answer.value}));
      }
      el(c,"small","Rigtige svar · "+(r.winners.join(", ")||"Ingen endnu"));
    }
    if(k==="memory")el(c,"p",r.story).style.whiteSpace="pre-wrap";
    if(k==="energy"){
      const diff=r.before-r.after;
      el(c,"strong",r.before+" → "+r.after+" kWh");
      el(c,"p",(diff>=0?"Sparet ":"Merforbrug ")+Math.abs(diff)+" kWh · "+(Math.abs(diff)*r.price/100).toLocaleString("da-DK")+" kr. · "+Math.round(Math.abs(diff)*100/r.before)+" %");
    }
    if(r.remove)button(c,"Fjern",()=>{if(confirm("Fjern "+r.name+"?"))load("erase",{id});});
  }
}
