import {el,choose,input} from "./calendar.js";

export function automationPage(host,main){
  el(main,"h1","AutomationMate");
  el(main,"p","Kør en scene, opret en opgave eller gør begge dele på et tidspunkt eller ved en ændring. Hver regel kan køre én gang i minuttet.");
  const status=el(main,"p");
  status.setAttribute("role","status");
  const list=el(main,"div");
  const editor=el(main,"details","","group");
  el(editor,"summary","Ny regel");
  const form=el(editor,"form","","group");
  const states=host.h.states;
  const title=id=>states[id]?.attributes?.friendly_name||id;
  const options=prefix=>Object.keys(states).filter(id=>id.startsWith(prefix))
    .sort((a,b)=>title(a).localeCompare(title(b),"da")).map(id=>[id,title(id)+" · "+id]);
  const name=input(form,"Reglens navn","text","",{required:true,maxLength:120});
  const entities=[["","Vælg enhed"],...options("")];
  const trigger=choose(form,"Start regel",[["state","Når en enhed ændres"],["time","På et tidspunkt"]]);
  const periods=[["all","Hver dag"],["week","Mandag til fredag"],["weekend","Lørdag og søndag"]];
  const days=choose(form,"Gentag",periods);
  const at=input(form,"Klokkeslæt i Home Assistant","time","08:00");
  at.defaultValue=at.value;
  const source=choose(form,"Når enhed",entities);
  source.required=true;
  const current=el(form,"small");
  source.onchange=()=>current.textContent=source.value?"Aktuel tilstand · "+states[source.value].state:"";
  const ops=[["is","skifter til"],["below","falder under"],["above","stiger over"]];
  const op=choose(form,"Ændring",ops);
  const value=input(form,"Tilstand eller grænse","text","",{required:true,placeholder:"Fx playing, off eller 0.75",maxLength:120});
  trigger.onchange=()=>{
    const timed=trigger.value==="time";
    current.hidden=timed;
    for(const field of [source,op,value,days,at]){
      field.disabled=field.parentElement.hidden=timed!==[days,at].includes(field);
      field.required=!field.disabled;
    }
  };
  trigger.onchange();
  const condition=choose(form,"Kun hvis",[["","Ingen ekstra betingelse"],...entities.slice(1)]);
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
  action.onchange();
  el(form,"button","Gem og aktivér regel").type="submit";
  form.onsubmit=e=>{
    e.preventDefault();
    const rule={name:name.value,...(source.disabled?{at:at.value,days:days.value}:{source:source.value,op:op.value,value:value.value}),
      ...(condition.value?{condition:condition.value,equals:equals.value}:{}),
      ...(task.disabled?{}:{task:task.value,person:person.value,review:review.value}),
      ...(scene.disabled?{}:{scene:scene.value})};
    update("add",{rule});
  };
  async function update(operation,data={}){
    main.inert=true;
    try{
      const rows=await host.h.callWS({type:"homemate/rules",action:operation,...data});
      if(!main.isConnected)return;
      if(operation==="add"){form.reset();trigger.onchange();condition.onchange();source.onchange();action.onchange();editor.open=false;}
      status.textContent=rows.length?rows.filter(r=>r.enabled).length+" aktive af "+rows.length+" regler":"Ingen regler endnu.";
      list.replaceChildren();
      for(const row of rows){
        const box=el(list,"section","","group");
        el(box,"h2",row.name);
        el(box,"p",(row.at?periods.find(([key])=>key===row.days)[1]+" kl. "+row.at:
          title(row.source)+" "+ops.find(([key])=>key===row.op)[1]+" "+row.value)+
          (row.condition?" og "+title(row.condition)+" er "+row.equals:""));
        if(row.scene)el(box,"strong","Aktivér "+title(row.scene));
        if(row.task)el(box,"strong",row.task+" · "+title(row.person));
        if(row.result)el(box,"small",row.result);
        const bar=el(box,"div","","actions");
        host.action(bar,row.enabled?"Sæt på pause":"Aktivér regel",()=>update("toggle",{key:row.id}),"secondary");
        host.action(bar,"Slet regel",()=>{if(confirm("Slet "+row.name+"?"))update("remove",{key:row.id});},"secondary");
      }
    }catch(error){status.textContent=error.message||"Kunne ikke hente eller gemme regler.";status.scrollIntoView();}
    finally{main.inert=false;}
  }
  host.action(main,"Opdater regler",()=>update("list"),"secondary");
  update("list");
}
