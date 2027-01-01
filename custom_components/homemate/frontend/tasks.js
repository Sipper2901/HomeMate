// Two HomeMate views, one PostMate subscription, permission model and reward ledger.
// Standalone panels, cards, service calls and old notification links keep working.
export function suitePanel(tasks){
  const tag=tasks?"homemate-task-panel":"homemate-post-panel";
  if(!customElements.get(tag)){
    const Panel=customElements.get("postmate-panel");
    class Mail extends Panel {
      taskCard(){return "";}
      gameCard(){return "";}
      watch(){}
      views(){
        return '<div class="tabs" role="group" aria-label="Vis">'+
          [["","Overblik"],["lists","Lister"]].map(([key,title])=>
            `<button data-act="view" data-id="${key}" aria-pressed="${(this.lane||"")===key}">${title}</button>`
          ).join("")+"</div>";
      }
      async settings(){
        await super.settings();
        // Keep values in FormData so saving postal settings preserves task settings.
        for(const key of ["tasks","task_hour","std_points"]){
          const field=this.dialog.querySelector('[name="'+key+'"]');
          const group=field?.closest("details") || field?.closest("label");
          if(group) group.style.display="none";
        }
      }
    }
    class Tasks extends Panel {
      constructor(){
        super();
        this.lane="1";
        this.scope="all";
        this.query="";
      }
      // PostMate's remembered hallway mode must never replace the task board.
      enter(){}
      follow(){}
      chosen(){
        const rows=super.chosen().filter(t=>[t.text,t.note].join(" ").toLowerCase().includes(this.query.trim().toLowerCase()));
        if(this.scope==="late") return rows.filter(t=>!t.done && t.day && this.isLate(t));
        if(this.scope==="today") return rows.filter(t=>!t.done && (t.day===this.data.today || t.time==="now"));
        return rows;
      }
      draw(){
        if(!this._hass) return;
        const data=this.data;
        let body;
        if(!data) body=this.t(this.failed?"off":"loading");
        else if(!data.settings.tasks) body="<p>Opgaver er slået fra. En administrator kan slå dem til under indstillinger.</p>";
        else {
          const mine=data.game?.[this.me()];
          const open=data.tasks.filter(t=>!t.done);
          const late=open.filter(t=>t.day && this.isLate(t)).length;
          const today=open.filter(t=>t.day===data.today||t.time==="now").length;
          const tab=(action,id,title,on)=>`<button data-act="${action}" data-id="${id}" aria-pressed="${on}">${title}</button>`;
          const stats=mine?`<button class="player" data-act="my-progress"><b>${this.avatarIcon||""} Mit niveau · ${this.num(mine.level)}</b>
            ${this.meter(mine.xp,mine.from,mine.to)}
            <span class="nums"><span>${this.num(mine.xp)} XP</span><span>⭐ ${this.num(mine.points)} point</span>
            <span>🏆 ${Object.keys(mine.won||{}).length} trofæer</span></span><span>${mine.level>=10?"Husets legende":mine.level>=5?"Hverdagshelt":mine.level>=2?"Hjælper":"Nybegynder"} · ${this.num(Math.max(0,mine.to-mine.xp))} XP til næste niveau</span></button>`:"";
          const tabs=`<div class="tabs" role="group" aria-label="TaskMate">
            ${tab("view","1","Opgaver",this.lane==="1")}
            ${tab("view","points","🏆 XP, trofæer og butik",this.lane==="points")}</div>`;
          const filters=`<div class="tabs" role="group" aria-label="Frist">
            ${tab("scope","all","Alle frister",this.scope==="all")}
            ${tab("scope","today","I dag ("+today+")",this.scope==="today")}
            ${tab("scope","late","Forsinkede ("+late+")",this.scope==="late")}</div>`;
          const search='<input type="search" aria-label="Søg i opgaver" placeholder="Søg i opgaver og noter" style="width:100%;margin-bottom:12px">';
          const setup=this.pays?'<div class="acts"><button class="btn" data-act="reward-settings">XP fra andre moduler</button></div>':"";
          const controls=data.rights?.some(r=>["tasks","xp"].includes(r))?'<div class="acts"><button class="btn" data-act="task-settings">Opgaver og bonusser</button></div>':"";
          const goal=data.daily_target??data.settings.daily_count,bonus=data.settings.daily_xp;
          const count=data.daily||0;
          const challenge=mine&&bonus&&goal?`<section class="card"><h2>Dagens udfordring</h2>
            <b>${this.num(count)} af ${this.num(goal)} forskellige opgaver · ${this.num(bonus)} XP</b>
            ${this.meter(Math.min(count,goal),0,goal)}<small>Kun afsluttede opgaver med XP eller point tæller.</small></section>`:"";
          const pending=data.waiting.filter(r=>this.mayApprove(r)).length;
          const queue=pending?`<button class="btn go" data-act="game">Til godkendelse · ${pending}</button>`:"";
          body=setup+controls+tabs+(this.lane==="points"?challenge+this.gameBoard():queue+stats+filters+search+'<div class="task-results">'+this.lanes()+'</div>');
        }
        const active=this.shadowRoot.activeElement;
        const cursor=active?.type==="search"?active.selectionStart:null;
        this.main.innerHTML=`<div class="page"><header><h1>${this.lane==="points"?"🏆 RewardMate":"☑️ TaskMate"}</h1>
          ${this.admin?'<button data-act="settings" aria-label="Indstillinger">⚙️</button>':""}</header>
          <main>${body}</main></div>`;
        const search=this.main.querySelector('input[type="search"]');
        if(search){
          search.value=this.query;
          search.oninput=()=>{
            this.query=search.value;
            this.main.querySelector(".task-results").innerHTML=this.lanes();
          };
          if(cursor!==null){
            search.focus({preventScroll:true});
            search.setSelectionRange(cursor,cursor);
          }
        }
      }
      act(action,data,el){
        if(action==="task-settings")return taskSettings(this);
        if(action==="reward-settings")return rewardSettings(this);
        if(action==="scope"){
          this.scope=data.id;
          this.draw();
          this.main.querySelector('[data-act="scope"][aria-pressed=true]')?.focus();
        } else if(action==="game"){
          this.lane="points";
          this.draw();
        } else if(action==="my-progress"){
          super.act("player",{id:this.me()},el);
        } else super.act(action,data,el);
      }
    }
    customElements.define(tag,tasks?Tasks:Mail);
  }
  return document.createElement(tag);
}

async function rewardSettings(panel){
  panel.open(panel.head("XP fra andre moduler")+'<div class="reward-form">Henter regler…</div>');
  const box=panel.dialog.querySelector(".reward-form");
  const call=change=>panel.hass.callWS({type:"homemate/activity",...change});
  const add=(parent,tag,text="")=>{
    const child=document.createElement(tag);
    child.textContent=text;parent.append(child);return child;
  };
  try{
    const {rules,labels}=await call({});
    if(!box.isConnected)return;
    box.replaceChildren();
    add(box,"p","Giv spillere XP og point for registrerede aktiviteter. Hver spiller kan få én belønning pr. kategori om dagen. Samme handling tæller kun én gang i hjemmet.");
    add(box,"small","Bruger MenuMate, FixMate og PostMates kæledyr og skole. Kræver de opdaterede HomeMate-moduler. Barnets normale krav om godkendelse gælder stadig.");
    const form=add(box,"form");
    const fields={};
    for(const [id,title] of Object.entries(labels)){
      const group=add(form,"fieldset");
      const label=add(group,"label",title);label.className="check";
      const enabled=document.createElement("input");enabled.type="checkbox";
      enabled.checked=!!rules[id];label.prepend(enabled);
      const pair=add(group,"div");pair.className="two";
      const amount=(text,key,max)=>{
        const field=add(add(pair,"label",text),"input");
        Object.assign(field,{type:"number",min:0,max,step:1,required:true,value:rules[id]?.[key]??10});
        return field;
      };
      const xp=amount("XP","xp",500),points=amount("Point","points",1000);
      enabled.onchange=()=>{xp.disabled=points.disabled=!enabled.checked;};
      enabled.onchange();
      fields[id]={enabled,xp,points};
    }
    const status=add(form,"p");status.setAttribute("role","status");
    const save=add(form,"button","Gem belønninger");save.className="btn go";save.type="submit";
    panel.onSave=async()=>{
      if(save.disabled)return;
      const next={};
      for(const [id,row] of Object.entries(fields)){
        if(row.enabled.checked)next[id]={xp:row.xp.valueAsNumber,points:row.points.valueAsNumber};
      }
      save.disabled=true;
      try{await call({rules:next});status.textContent="Belønninger gemt.";}
      catch{status.textContent="Reglerne kunne ikke gemmes. Kontrollér adgang og forbindelse.";}
      finally{save.disabled=false;}
    };
  }catch{box.textContent="Kunne ikke hente regler. Kontrollér din XP-rettighed i HomeMate.";}
}

function taskSettings(panel){
  const settings=panel.data.settings;
  panel.open(panel.head("Opgaver og bonusser")+'<form><p class="err" role="alert"></p><button class="btn go" type="submit">Gem valg</button></form>');
  const form=panel.dialog.querySelector("form");
  const add=(name,title,options,min,max)=>{
    const label=document.createElement("label");
    label.textContent=title;
    const field=document.createElement(options?"select":"input");
    if(options)for(const [id,text] of options)field.add(new Option(text,id));
    else Object.assign(field,{type:"number",min,max,required:true});
    field.name=name;
    field.value=String(settings[name]);
    label.append(field);
    form.insertBefore(label,form.querySelector(".err"));
  };
  if(panel.canDo("tasks")){
    add("owner_check","Når en anden løser opgaven",[["yes","Ejer godkender · billede valgfrit"],["photo","Ejer godkender · billede kræves"],["","Ingen ejergodkendelse"]]);
    add("star_check","Børns point",[["true","Kræv voksen med opgaverettighed"],["false","Ingen ekstra voksenkontrol"]]);
  }
  if(panel.canDo("xp")){
    add("std_xp","XP pr. ny opgave",null,0,500);
    add("std_points","Point pr. ny opgave",null,0,1000);
    add("daily_count","Opgaver pr. dag (0 for alle med frist til og med i dag)",null,0,50);
    add("daily_xp","Daglig bonus i XP (0 slår fra)",null,0,500);
    add("dare_points","Ugens udfordring i point",null,0,1000);
    add("team_points","Holdbonus i point",null,0,1000);
  }
  panel.onSave=async data=>{
    const values=Object.fromEntries(data);
    if("star_check" in values)values.star_check=values.star_check==="true";
    if(await panel.do("settings",{settings:values}))panel.dialog.close();
  };
}
