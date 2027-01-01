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
          const stats=mine?`<button class="player" data-act="my-progress"><b>Mit niveau · ${this.num(mine.level)}</b>
            ${this.meter(mine.xp,mine.from,mine.to)}
            <span class="nums"><span>${this.num(mine.xp)} XP</span><span>⭐ ${this.num(mine.points)} point</span>
            <span>🏆 ${Object.keys(mine.won||{}).length} trofæer</span></span></button>`:"";
          const tabs=`<div class="tabs" role="group" aria-label="TaskMate">
            ${tab("view","1","Opgaver",this.lane==="1")}
            ${tab("view","points","🏆 XP, trofæer og butik",this.lane==="points")}</div>`;
          const filters=`<div class="tabs" role="group" aria-label="Frist">
            ${tab("scope","all","Alle frister",this.scope==="all")}
            ${tab("scope","today","I dag ("+today+")",this.scope==="today")}
            ${tab("scope","late","Forsinkede ("+late+")",this.scope==="late")}</div>`;
          const search='<input type="search" aria-label="Søg i opgaver" placeholder="Søg i opgaver og noter" style="width:100%;margin-bottom:12px">';
          body=tabs+(this.lane==="points"?this.gameBoard():stats+filters+search+'<div class="task-results">'+this.lanes()+'</div>');
        }
        const active=this.shadowRoot.activeElement;
        const cursor=active?.type==="search"?active.selectionStart:null;
        this.main.innerHTML=`<div class="page"><header><h1>☑️ TaskMate</h1>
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
