import {el,input,choose} from "./calendar.js";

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
function appliancePlan(host,card,at,money){
  const details=el(card,"details");
  const summary=el(details,"summary","Planlæg flere apparater");
  summary.style.cssText="cursor:pointer;padding:14px 0;font-weight:600";
  el(details,"p","To til fire apparater, ét ad gangen. Vi springer optagne kvarterer i WattMate over. Planen er kun et forslag.");
  const form=el(details,"form","","group");
  const count=choose(form,"Antal apparater",[[2,"2"],[3,"3"],[4,"4"]],2);
  const fields=[];
  const sources=[["","Eget skøn"]];
  const hint=el(form,"small");
  hint.setAttribute("role","status");
  details.ontoggle=async()=>{
    if(!details.open)return;
    details.ontoggle=null;
    hint.textContent="Henter ledige apparater fra WattMate…";
    try{
      const data=await host.h.callWS({type:"homemate/energy_appliances"});
      if(!details.isConnected)return;
      if(!Array.isArray(data))throw Error();
      for(const row of data)sources.push([row.id,row.name]);
      for(const {machine} of fields){
        for(const row of data)machine.add(new Option(row.name,row.id));
        machine.parentElement.hidden=!data.length;
      }
      hint.textContent=data.length?"Vælg et ledigt apparat for at bruge WattMates normale program, forbrug, stilleperioder og frister.":"Ingen ledige apparater i WattMate. Brug egne skøn.";
    }catch{hint.textContent="Kunne ikke hente apparater. Du kan stadig bruge egne skøn.";}
  };
  const rows=el(form,"div");
  rows.style.cssText="display:grid;align-items:start;grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));gap:12px";
  function resize(){
    while(fields.length>+count.value)fields.pop().box.remove();
    while(fields.length<+count.value){
      const i=fields.length;
      const box=el(rows,"fieldset");
      box.style.margin="0";
      el(box,"legend","Apparat "+(i+1));
      const machine=choose(box,"Apparat fra WattMate",sources);
      machine.parentElement.hidden=sources.length===1;
      const name=input(box,"Navn","text",["Vaskemaskine","Opvaskemaskine","Tørretumbler","Elbil"][i],{required:true,maxLength:40});
      const minutes=input(box,"Minutter i trin på 15","number",90,{min:15,max:1440,step:15,required:true});
      const kwh=input(box,"Forbrug i kWh","number",1,{min:0.01,max:1000,step:0.01,required:true});
      const after=input(box,"Tidligst om timer","number",0,{min:0,max:95.75,step:0.25,required:true});
      const hours=input(box,"Færdig inden for timer","number",24,{min:0.25,max:96,step:0.25,required:true});
      const profile=choose(box,"Forbrug undervejs",[["flat","Jævnt"],["early","Højest i starten"],["late","Højest til sidst"]]);
      machine.onchange=()=>{
        for(const field of [name,minutes,kwh,profile]){
          field.disabled=!!machine.value;
          field.parentElement.hidden=field.disabled;
        }
      };
      fields.push({box,machine,name,minutes,kwh,after,hours,profile});
    }
  }
  resize();
  count.onchange=resize;
  el(form,"small","Begge tider regnes fra nu. Skriv fx 1,5 for halvanden time. Vi runder starten op til et helt kvarter. Ved egne skøn stiger eller falder en skæv profil jævnt.");
  const submit=el(form,"button","Beregn fælles plan");
  const result=el(details,"div");
  result.setAttribute("role","status");
  result.style.cssText="display:grid;gap:6px;overflow-wrap:anywhere";
  let token=0;
  form.oninput=()=>{token++;submit.disabled=false;result.replaceChildren();};
  form.onsubmit=async event=>{
    event.preventDefault();
    const jobs=fields.map(f=>{
      const times={after:+f.after.value*60,within:+f.hours.value*60};
      return f.machine.value?{...times,machine:f.machine.value}:
        {...times,minutes:+f.minutes.value,kwh:+f.kwh.value,profile:f.profile.value};
    });
    const keys=jobs.map(j=>j.machine).filter(Boolean);
    if(new Set(keys).size!==keys.length){result.textContent="Vælg hvert WattMate-apparat højst én gang.";return;}
    if(jobs.some(j=>j.after>0&&j.after+(j.minutes||15)>j.within)){
      result.textContent="Der er for kort tid mellem tidligste start og fristen.";return;
    }
    if(jobs.some(j=>j.minutes>j.within)){result.textContent="Et apparat tager længere tid end fristen tillader.";return;}
    const id=++token;
    submit.disabled=true;result.textContent="Sammenligner mulige tider…";
    try{
      const plan=await host.h.callWS({type:"homemate/energy_plan",jobs});
      if(id!==token||!card.isConnected)return;
      if(!plan?.runs?.length){result.textContent="Ingen samlet plan med kendte priser. Tjek starttider, frister, stilleperioder, reservationer og effektgrænse.";return;}
      result.replaceChildren();
      el(result,"h3","Samlet pris · "+money(plan.cost));
      const showRuns=(parent,runs)=>{
        for(const row of runs){
          const field=fields[row.index];
          const title=field.machine.value?field.machine.selectedOptions[0].text:field.name.value;
          const item=el(parent,"div","","group");
          item.style.cssText="margin:0;gap:4px";
          el(item,"strong",title+" · "+money(row.cost));
          el(item,"span",at(row.start)+" – "+at(row.end));
          if(Number.isFinite(row.kwh))el(item,"small",row.minutes+" min. · "+row.kwh.toLocaleString("da-DK",{maximumFractionDigits:3})+" kWh");
        }
      };
      showRuns(result,plan.runs);
      const saving=plan.earliest-plan.cost;
      el(result,"p",saving>=0.005?"Den plan, der bliver først færdig, koster "+money(plan.earliest)+". Besparelse ca. "+money(saving):
        "Den hurtigste plan er også blandt de billigste. Du sparer ikke noget ved at vente.");
      if(plan.comparison?.length){
        const compare=el(result,"details");
        el(compare,"summary","Se planen, der bliver først færdig");
        showRuns(compare,plan.comparison);
      }
      el(result,"small","Vi ganger forbruget i hvert kvarter med WattMates pris og tager højde for kendt soloverskud.");
    }catch{if(id===token)result.textContent="Tjek adgang til elpriser og ledige apparater i WattMate. Åbn EnergyMate igen for at hente listen.";}
    finally{if(id===token)submit.disabled=false;}
  };
}

function chargePlan(host,card,money){
  const details=el(card,"details");
  el(details,"summary","Fleksibel opladning · elbil eller batteri");
  el(details,"p","Brug kun skønnet, hvis du kan holde pauser og vælge ladeeffekt. Brug energibehovet ved stikket inklusive ladetab. Planen starter eller reserverer intet.");
  const form=el(details,"form","","group");
  const kwh=input(form,"Behov ved stikket i kWh","number",10,{min:0.01,max:1000,step:0.01,required:true});
  const kw=input(form,"Højeste ladeeffekt i kW","number",3.6,{min:0.01,max:350,step:0.01,required:true});
  const after=input(form,"Ventetid før opladning i timer","number",0,{min:0,max:95.75,step:0.25,required:true});
  const within=input(form,"Ladefrist i timer fra nu","number",12,{min:0.25,max:96,step:0.25,required:true});
  const hours=Array.from({length:24},(_,i)=>[String(i),String(i).padStart(2,"0")+":00"]);
  const quiet=choose(form,"Hold pause fra",hours,"0");
  const resume=choose(form,"Genoptag fra",hours,"0");
  el(form,"small","Ens klokkeslæt betyder ingen pause. WattMates priser, eventuelt soloverskud, reservationer og effektgrænse bruges. Kun tariffer i priskilden tæller. Apparatregler indgår ikke i dette frie skøn.");
  const submit=el(form,"button","Sammenlign opladning");
  const result=el(details,"div");
  result.setAttribute("role","status");
  const time=v=>new Date(v).toLocaleString("da-DK",{timeZone:host.h.config.time_zone,weekday:"short",hour:"2-digit",minute:"2-digit",timeZoneName:"shortOffset"});
  let version=0;
  form.oninput=()=>{version++;submit.disabled=false;result.replaceChildren();};
  form.onsubmit=async e=>{
    e.preventDefault();
    const request={type:"homemate/energy_charge",kwh:+kwh.value,kw:+kw.value,
      after:+after.value*60,within:+within.value*60,quiet:+quiet.value,resume:+resume.value};
    if(request.after>=request.within){result.textContent="Starten skal være før fristen.";return;}
    const token=++version;
    submit.disabled=true;
    result.textContent="Beregner opladning …";
    try{
      const data=await host.h.callWS(request);
      if(!details.isConnected||token!==version)return;
      if(!data?.runs?.length){result.textContent="For få ledige kvarterer med kendte priser. Kontrollér effekt, pause og frist.";return;}
      result.replaceChildren();
      el(result,"h3","Fleksibel pris · "+money(data.cost));
      el(result,"p","Spar ca. "+money(Math.max(0,data.earliest-data.cost))+" i forhold til de første ledige kvarterer med kendt pris ("+money(data.earliest)+").");
      el(result,"small","Samme effekt i alle valgte kvarterer · ca. "+data.kw.toLocaleString("da-DK",{maximumFractionDigits:3})+" kW.");
      if(data.missing)el(result,"p","Kvarterer uden kendt pris er udeladt · "+data.missing);
      const show=(parent,rows)=>rows.forEach(row=>el(parent,"p",time(row.start)+" – "+time(row.end)+" · "+money(row.cost)));
      show(result,data.runs);
      const comparison=el(result,"details");
      el(comparison,"summary","Se de første ledige kvarterer");
      show(comparison,data.comparison);
    }catch{if(token===version)result.textContent="Kunne ikke hente planen. Kontrollér adgang til WattMate.";}
    finally{if(token===version)submit.disabled=false;}
  };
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
  const at=v=>new Date(v).toLocaleString("da-DK",{timeZone:host.h.config.time_zone,weekday:"short",hour:"2-digit",minute:"2-digit"});
  const currency=host.h.config.currency||"DKK";
  const money=n=>n.toLocaleString("da-DK",{minimumFractionDigits:2,maximumFractionDigits:2})+" "+(currency==="DKK"?"kr.":currency);
  if(host.data.wattmate.planning){
    appliancePlan(host,card,at,money);
    chargePlan(host,card,money);
  }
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
  if(["inventory","travel","birthday"].includes(k)&&host.can("automation")&&host.can("tasks")&&
     host.data.postmate?.loaded&&host.appEnabled("automation")&&host.appEnabled("taskmate")){
    if(k==="inventory")button(g,"Lav opgave ved lav beholdning",()=>host.show("automation",{low:true}));
    button(g,"Planlæg ugentlig gennemgang",()=>host.show("automation",{review:k}));
  }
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
