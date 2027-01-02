import {choose,el,input,save,nextDay} from "./calendar.js";
import {dateParts} from "./dashboard.js";

const periods=[["morning","Morgen"],["evening","Aften"]];
const options=[["daily","Hver dag"],["week","Mandag til fredag"],["weekend","Lørdag og søndag"],
  ["1","Mandag"],["2","Tirsdag"],["3","Onsdag"],["4","Torsdag"],["5","Fredag"],["6","Lørdag"],["0","Søndag"]];
const ideas={
  morning:["Tjek dagens aftaler","Pak taske og drikkedunk","Se, om nogen mangler et lift"],
  evening:["Find tøj frem til i morgen","Gennemgå morgendagens ture","Tjek varer til aftensmad"]
};
const valid=r=>typeof r?.text==="string"&&r.text.trim()&&periods.some(([p])=>p===r.period)&&options.some(([k])=>k===r.repeat);
const list=host=>Array.isArray(host.prefs.routines)?host.prefs.routines.filter(valid):[];
function applies(r,day){
  const n=new Date(day+"T12:00Z").getUTCDay();
  return r.repeat==="daily"||r.repeat===String(n)||(r.repeat==="week"?n>0&&n<6:r.repeat==="weekend"&&(n===0||n===6));
}
export function routineWeek(host,start){
  if(host.wall||!host.prefs?.routineWeek)return [];
  const items=list(host),rows=[];
  for(let i=0;i<7;i++){
    const day=nextDay(start,i);
    for(const [period,label] of periods){
      const planned=items.filter(r=>r.period===period&&applies(r,day));
      if(!planned.length)continue;
      const left=planned.filter(r=>r.done!==day).length;
      rows.push({app:"lounge",day,routine:true,text:label+" · "+(left?left+(left===1?" huskepunkt tilbage":" huskepunkter tilbage"):"rutine klaret")});
    }
  }
  return rows;
}
export function routineStatus(host,stamp){
  const period=stamp.time<"12:00"?"morning":stamp.time>="17:00"?"evening":null;
  if(!period||host.wall)return "";
  const today=list(host).filter(r=>r.period===period&&applies(r,stamp.day));
  if(!today.length)return "";
  const remaining=today.filter(r=>r.done!==stamp.day).length;
  return (period==="morning"?"Morgen":"Aften")+" · "+(remaining?remaining+" tilbage i din rutine":"dagens rutine klaret");
}

export function routines(host,main,open){
  const section=el(main,"details","","group");
  const heading=el(section,"summary","Mine morgen- og aftenrutiner");
  el(section,"small","Personlig huskeliste på denne enhed. Milo viser antal før kl. 12 og fra kl. 17. Ingen beskeder eller automatisk styring.");
  const week=input(section,"Vis antal i Min dag og Ugen","checkbox",!!host.prefs.routineWeek);
  week.onchange=()=>save(host,{routineWeek:week.checked});
  const status=el(section,"p");
  status.setAttribute("role","status");
  const rows=el(section,"div");
  const form=el(section,"form","","group");
  const period=choose(form,"Tid på dagen",periods,dateParts(host.h).time>="17:00"?"evening":"morning");
  const repeat=choose(form,"Rutinen gælder",options);
  const text=input(form,"Huskepunkt","text","",{required:true,maxLength:90});
  el(form,"button","Tilføj huskepunkt").type="submit";
  const draft=el(section,"div","","actions");
  function suggestions(values){
    draft.replaceChildren();
    for(const value of values)host.action(draft,value,()=>{
      text.value=value;
      text.focus();
    },"secondary");
  }
  period.onchange=()=>suggestions(ideas[period.value]);
  period.onchange();
  el(section,"small","Vælg en idé for at redigere den. Først Tilføj huskepunkt gemmer den.");
  const stamp=()=>dateParts(host.h).day;
  function paint(focus){
    const today=stamp(),items=list(host);
    rows.replaceChildren();
    for(const [index,r] of items.entries()){
      const card=el(rows,"div","","group");
      const label=periods.find(([id])=>id===r.period)[1]+" · "+options.find(([id])=>id===r.repeat)[1];
      el(card,"small",label);
      if(applies(r,today)){
        const box=input(card,r.text,"checkbox",r.done===today);
        box.onchange=()=>{
          if(stamp()!==today){paint();status.textContent="Dagen er skiftet. Kontrollér listen igen.";return;}
          save(host,{routines:items.map(item=>item===r?{...r,done:box.checked?today:null}:item)});
          status.textContent=box.checked?"Klaret i dag.":"Markeringen er fjernet.";
          paint(index);
        };
        if(index===focus)box.focus();
      }else el(card,"span",r.text);
      host.action(card,"Fjern huskepunkt",()=>{
        if(!confirm("Fjern dette punkt fra din rutine?"))return;
        save(host,{routines:items.filter(item=>item!==r)});
        paint();
        heading.focus();
        status.textContent="Punktet er fjernet.";
      },"secondary");
    }
  }
  form.onsubmit=e=>{
    e.preventDefault();
    const items=list(host),value=text.value.trim();
    if(!value){status.textContent="Skriv et huskepunkt.";return;}
    if(items.length>=24){status.textContent="Du kan have 24 huskepunkter.";return;}
    if(items.some(r=>r.text.toLowerCase()===value.toLowerCase()&&r.period===period.value&&r.repeat===repeat.value)){
      status.textContent="Punktet findes allerede.";return;
    }
    save(host,{routines:[...items,{text:value,period:period.value,repeat:repeat.value}]});
    text.value="";
    status.textContent="Huskepunkt tilføjet.";
    paint();
  };
  section.ontoggle=()=>{
    if(!section.open)return;
    paint();
    if(section.querySelector(".routine-ai")||!host.h.services?.ai_task?.generate_data)return;
    const available=id=>id.startsWith("ai_task.")&&host.h.states[id]&&!["unknown","unavailable"].includes(host.h.states[id].state);
    const ids=Object.keys(host.h.states||{}).filter(available);
    if(!ids.length)return;
    const ai=el(section,"details","","group routine-ai");
    el(ai,"summary","Frivillige idéer med Home Assistant AI");
    const agent=choose(ai,"Vælg AI-opgave",[["","Vælg udbyder"],...ids.map(id=>[id,host.h.states[id].attributes?.friendly_name||id])]);
    el(ai,"small","Udbyderen kan være ekstern og koste penge. Kun teksten nedenfor sendes som instruktion. Ingen punkter eller familiedata vedlægges.");
    const prompt=el(ai,"p");
    const describe=()=>{prompt.textContent="Giv tre korte danske idéer til en "+(period.value==="morning"?"morgenrutine":"aftenrutine")+". Ét praktisk huskepunkt pr. linje, højst 90 tegn, uden numre, links eller navne.";};
    describe();
    period.addEventListener("change",describe);
    const get=host.action(ai,"Send vist instruktion og hent idéer",async()=>{
      const id=agent.value,question=prompt.textContent,account=host.h.user?.id,connection=host.h.connection;
      if(!available(id)||get.disabled)return;
      get.disabled=agent.disabled=period.disabled=true;
      status.textContent="Henter idéer …";
      let timer;
      try{
        const result=await Promise.race([
          host.h.callWS({type:"call_service",domain:"ai_task",service:"generate_data",return_response:true,
            service_data:{entity_id:id,task_name:"HomeMate",instructions:question}}),
          new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error()),20000);})
        ]);
        if(!section.isConnected||account!==host.h.user?.id||connection!==host.h.connection)return;
        if(!available(id)||typeof result?.response?.data!=="string")throw Error();
        const values=result.response.data.split(/\r?\n/).map(s=>s.trim()).filter(s=>s&&s.length<=90&&!/https?:|www\./i.test(s));
        if(!values.length)throw Error();
        suggestions([...new Set(values)].slice(0,3));
        status.textContent="AI-forslag · kontrollér teksten, før du tilføjer et punkt.";
      }catch{status.textContent="Ingen AI-idéer tilgængelige. Du kan stadig skrive dit eget punkt.";}
      finally{clearTimeout(timer);agent.disabled=period.disabled=false;get.disabled=!available(agent.value);}
    },"secondary");
    get.disabled=true;
    agent.onchange=()=>{get.disabled=!available(agent.value);};
  };
  if(open){
    section.open=true;
    requestAnimationFrame(()=>{if(section.isConnected)heading.focus();});
  }
}
