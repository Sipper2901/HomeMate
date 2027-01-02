import {el,choose,input} from "./calendar.js";

export function automationPage(host,main,draft){
  el(main,"h1","AutomationMate");
  el(main,"p","Kør en scene, opret en opgave eller gør begge dele på et tidspunkt eller ved en ændring. Hver regel kan køre én gang i minuttet.");
  const status=el(main,"p");
  status.setAttribute("role","status");
  const list=el(main,"div");
  const editor=el(main,"details","","group");
  el(editor,"summary","Ny regel");
  const title=id=>host.h.states[id]?.attributes?.friendly_name||id;
  const periods=[["all","Hver dag"],["week","Mandag til fredag"],["weekend","Lørdag og søndag"],
    ["mon","Hver mandag"],["tue","Hver tirsdag"],["wed","Hver onsdag"],["thu","Hver torsdag"],
    ["fri","Hver fredag"],["sat","Hver lørdag"],["sun","Hver søndag"]];
  const ops=[["is","skifter til"],["below","falder under"],["above","stiger over"]];
  let built=false;
  function openEditor(){
    if(!editor.open||built)return;
    buildEditor(host,editor,draft,periods,ops,title,update);
    built=true;
  }
  editor.ontoggle=openEditor;
  if(draft){
    editor.open=true;
    openEditor();
  }
  async function update(operation,data={}){
    if(main.inert)return;
    main.inert=true;
    let focus;
    try{
      const rows=await host.h.callWS({type:"homemate/rules",action:operation,...data});
      if(!main.isConnected)return;
      if(operation==="add"){
        focus=editor.querySelector("summary");
        editor.open=false;
        editor.replaceChildren(focus);
        draft=null;
        built=false;
      }
      status.textContent=rows.length?rows.filter(r=>r.enabled).length+" aktive af "+rows.length+" regler":"Ingen regler endnu.";
      list.replaceChildren();
      for(const row of rows){
        const box=el(list,"section","","group");
        el(box,"h2",row.name);
        el(box,"p",(row.stock?"Når en vare når genbestillingsgrænsen":row.at?periods.find(([key])=>key===row.days)[1]+" kl. "+row.at:
          title(row.source)+" "+ops.find(([key])=>key===row.op)[1]+" "+row.value)+
          (row.condition?" og "+title(row.condition)+" er "+row.equals:""));
        if(row.scene)el(box,"strong","Aktivér "+title(row.scene));
        if(row.task)el(box,"strong",row.task+" · "+title(row.person));
        if(row.result)el(box,"small",row.result);
        const bar=el(box,"div","","actions");
        const toggle=host.action(bar,row.enabled?"Sæt på pause":"Aktivér regel",()=>update(row.enabled?"pause":"enable",{key:row.id}),"secondary");
        if(row.id===data.key)focus=toggle;
        host.action(bar,"Slet regel",()=>{if(confirm("Slet "+row.name+"?"))update("remove",{key:row.id});},"secondary");
      }
    }catch(error){status.textContent=error.message||"Kunne ikke hente eller gemme regler.";status.scrollIntoView();}
    finally{
      main.inert=false;
      if(focus?.isConnected)focus.focus();
    }
  }
  host.action(main,"Opdater regler",()=>update("list"),"secondary");
  update("list");
}

function buildEditor(host,editor,draft,periods,ops,title,update){
  const states=host.h.states;
  const form=el(editor,"form","","group");
  const options=prefix=>Object.keys(states).filter(id=>id.startsWith(prefix))
    .sort((a,b)=>title(a).localeCompare(title(b),"da")).map(id=>[id,title(id)+" · "+id]);
  const name=input(form,"Reglens navn","text","",{required:true,maxLength:120});
  const entities=options("");
  const refresh=[];
  function entityField(label,empty,searchLabel,initial=""){
    const search=entities.length>100?input(form,searchLabel,"search","",{placeholder:"Navn eller entitets-ID"}):null;
    const field=choose(form,label,[["",empty]]);
    const count=search?el(form,"small"):null;
    if(count){
      count.setAttribute("role","status");
      count.style.overflowWrap="anywhere";
    }
    let summary="";
    function announce(){
      if(count)count.textContent=summary+(field.value?" Valgt · "+field.value:"");
    }
    field.addEventListener("change",announce);
    function filter(selected){
      const query=search?.value.trim().toLowerCase()||"";
      const matches=query?entities.filter(([,text])=>text.toLowerCase().includes(query)):entities;
      const rows=matches.slice(0,100);
      if(query&&Object.hasOwn(states,query)&&!rows.some(([id])=>id===query)){
        rows.pop();
        rows.unshift([query,title(query)+" · "+query]);
      }
      // A filter must never change the rule, including a preselected energy sensor.
      if(selected&&!rows.some(([id])=>id===selected))rows.unshift([selected,title(selected)+" · "+selected]);
      const fragment=document.createDocumentFragment();
      fragment.append(new Option(empty,""));
      for(const [id,text] of rows)fragment.append(new Option(text,id));
      field.replaceChildren(fragment);
      field.value=selected;
      summary=matches.length>100?"Viser 100 af "+matches.length+". Søg mere præcist.":
        matches.length?matches.length+" fundet.":"Ingen fund. Prøv et andet navn eller ID.";
      announce();
    }
    filter(initial);
    if(search){
      search.oninput=()=>filter(field.value);
      search.onkeydown=e=>{if(e.key==="Enter")e.preventDefault();};
      refresh.push(()=>filter(""));
    }
    return {field,search,count};
  }
  const trigger=choose(form,"Start regel",[["state","Når en enhed ændres"],["time","På et tidspunkt"]]);
  if(host.appEnabled("inventory")&&host.data.postmate?.loaded&&host.can("tasks")&&host.appEnabled("taskmate"))
    trigger.add(new Option("Når en vare når genbestillingsgrænsen","stock"));
  const days=choose(form,"Gentag",periods);
  const at=input(form,"Klokkeslæt i Home Assistant","time","08:00");
  at.defaultValue=at.value;
  const picker=entityField("Når enhed","Vælg enhed","Søg efter udløsende enhed",draft?.source&&states[draft.source]?draft.source:"");
  const source=picker.field;
  source.required=true;
  const current=el(form,"small");
  source.onchange=()=>current.textContent=source.value?"Aktuel tilstand · "+states[source.value].state:"";
  const op=choose(form,"Ændring",ops);
  const value=input(form,"Tilstand eller grænse","text","",{required:true,placeholder:"Fx playing, off eller 0.75",maxLength:120});
  trigger.onchange=()=>{
    const timed=trigger.value!=="state",stock=trigger.value==="stock";
    if(stock)action.value="task";
    action.disabled=stock;
    action.onchange();
    current.hidden=timed;
    if(picker.search)picker.search.disabled=picker.search.parentElement.hidden=picker.count.hidden=timed;
    for(const field of [source,op,value,days,at]){
      field.disabled=field.parentElement.hidden=stock||timed!==[days,at].includes(field);
      field.required=!field.disabled;
    }
  };
  const condition=entityField("Kun hvis","Ingen ekstra betingelse","Søg efter enhed til betingelse").field;
  const equals=input(form,"Skal være i tilstanden","text","",{maxLength:120,placeholder:"Fx home"});
  condition.onchange=()=>{
    equals.required=!!condition.value;
    equals.parentElement.hidden=!condition.value;
    equals.disabled=!condition.value;
  };
  condition.onchange();
  const action=choose(form,"Handling",[["scene","Aktivér scene"],["task","Opret opgave i TaskMate"],["both","Aktivér scene og opret opgave"]]);
  const scene=choose(form,"Scene",[["","Vælg scene"],...options("scene.")]);
  const task=input(form,"Opgavetitel","text","",{maxLength:120});
  const person=choose(form,"Opgaveløser",[["","Vælg person"],...options("person.")]);
  const review=choose(form,"Ejergodkendelse",[["default","Følg familiens indstilling"],["yes","Billede valgfrit"],["photo","Billede kræves"],["","Ingen ejergodkendelse"]]);
  const hint=el(form,"small","Du bliver ejer af opgaven. En tilsvarende åben opgave oprettes kun én gang.");
  action.onchange=()=>{
    for(const field of [scene,task,person,review]){
      const visible=action.value==="both"||(field===scene)===(action.value==="scene");
      field.parentElement.hidden=!visible;
      field.disabled=!visible;
      field.required=visible&&field!==review;
    }
    hint.hidden=action.value==="scene";
  };
  trigger.onchange();
  const advice=el(form,"small");
  const placeholder=value.placeholder;
  function reset(){
    form.reset();
    for(const clear of refresh)clear();
    advice.textContent="";
    value.placeholder=placeholder;
    trigger.onchange();condition.onchange();source.onchange();action.onchange();
  }
  const templates={
    leftovers:["Tjek rester","sun","16:00","Tjek udløbsdatoer og planlæg ugens mad med rester"],
    inventory:["Tjek beholdning","thu","17:00","Se varer med lav beholdning og opdatér indkøbslisten"],
    travel:["Klar til ferie","sun","18:00","Tjek kommende rejser, pakkelister og pasning af hjemmet"],
    birthday:["Forbered fødselsdage","sun","12:00","Se kommende fødselsdage og aftal forberedelser"],
    shopping:["Faste indkøb","fri","15:00","Tjek madplan og køb de manglende varer"],
    school:["Klar til skole","week","07:00","Tjek skoletaske, madpakke og drikkedunk"],
    week:["Forbered ugen","sun","17:00","Gennemgå ugens aftaler og fordel afhentning"],
    laundry:["Vasken er færdig",null,null,"Tøm vaskemaskinen"]
  };
  function apply(key){
    const [label,period,time,text]=templates[key];
    reset();
    name.value=label;
    action.value="task";action.onchange();
    task.value=text;
    if(period){
      trigger.value="time";trigger.onchange();
      days.value=period;at.value=time;
      advice.textContent="Vælg tidspunkt, gentagelse og opgaveløser."+(key==="shopping"?" Indkøbslisten bliver i madplanen.":"");
    }else{
      value.placeholder="Fx finished";
      advice.textContent="Vælg vaskemaskinens sensor, dens tilstand ved afsluttet vask og en opgaveløser.";
    }
  }
  if(host.data.postmate?.loaded&&host.can("tasks")&&host.appEnabled("taskmate")){
    const choices=el(editor,"div","","group");
    editor.insertBefore(choices,form);
    const select=choose(choices,"Opgaveskabelon",[["","Vælg en skabelon"],...Object.entries(templates).map(([id,t])=>[id,t[0]])]);
    const use=host.action(choices,"Brug som kladde",()=>{
      if(!select.value)return;
      if((dirty||name.value)&&!confirm("Erstat den nuværende kladde med den valgte skabelon?"))return;
      apply(select.value);
      dirty=true;
      preview();
      name.focus();
    },"secondary");
    use.disabled=true;
    select.onchange=()=>{use.disabled=!select.value;};
    el(choices,"small","Du kan rette alle felter. Reglen starter først, når du gemmer og aktiverer den.");
  }
  let dirty=false;
  form.oninput=()=>{dirty=true;};
  if(host.data.postmate?.loaded&&host.can("tasks")&&host.appEnabled("taskmate")){
    if(["inventory","travel","birthday"].includes(draft?.review)&&host.appEnabled(draft.review))apply(draft.review);
    if(draft?.low&&[...trigger.options].some(o=>o.value==="stock")){
      trigger.value="stock";trigger.onchange();
      name.value="Lav beholdning";task.value="Tjek lageret og opdatér indkøbslisten";
      advice.textContent="Gælder alle varer. Vælg en person. Ingen varenavne kopieres til opgaven.";
    }
    if(draft?.shopping)apply("shopping");
    if(draft?.leftovers)apply("leftovers");
  }
  if(draft?.source&&states[draft.source]){
    name.value="Vask ved lav elpris";
    source.value=draft.source;source.onchange();
    op.value="below";value.placeholder="Din prisgrænse i "+draft.unit;
    action.value="task";action.onchange();task.value="Sæt vasken over";
    advice.textContent="Angiv en grænse i "+draft.unit+" og vælg en person. Opgaven oprettes, når prisen falder under grænsen.";
  }
  const reviewBox=el(form,"section","","group");
  el(reviewBox,"strong","Det sker, når reglen er aktiv");
  const description=el(reviewBox,"p");
  const effect=el(reviewBox,"p");
  const label=field=>field.selectedOptions[0]?.text||"";
  function preview(){
    const when=trigger.value==="stock"?"Når en vare går fra over grænsen til på eller under den":
      trigger.value==="time"?label(days)+" kl. "+(at.value||"…"):
      "Når "+(source.value?title(source.value):"enheden")+" "+label(op)+" "+(value.value.trim()||"…");
    const conditionText=condition.value?" Kun hvis "+title(condition.value)+" er "+(equals.value.trim()||"…")+".":"";
    description.textContent=when+"."+conditionText;
    const actions=[];
    if(!scene.disabled)actions.push("Aktivér "+(scene.value?title(scene.value):"den valgte scene")+".");
    if(!task.disabled)actions.push("Opret “"+(task.value.trim()||"opgave")+"” til "+
      (person.value?title(person.value):"den valgte person")+". "+label(review)+".");
    effect.textContent=actions.join(" ");
  }
  form.addEventListener("input",preview);
  form.addEventListener("change",preview);
  preview();
  el(form,"button","Gem og aktivér regel").type="submit";
  form.onsubmit=e=>{
    e.preventDefault();
    const rule={name:name.value,...(trigger.value==="stock"?{stock:"low"}:source.disabled?{at:at.value,days:days.value}:{source:source.value,op:op.value,value:op.value==="is"?value.value:value.value.trim().replace(",",".")}),
      ...(condition.value?{condition:condition.value,equals:equals.value}:{}),
      ...(task.disabled?{}:{task:task.value,person:person.value,review:review.value}),
      ...(scene.disabled?{}:{scene:scene.value})};
    update("add",{rule});
  };
}
