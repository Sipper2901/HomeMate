import {el,input} from "./calendar.js";

const money=n=>(n/100).toLocaleString("da-DK",{style:"currency",currency:"DKK"});
const date=s=>s.slice(8)+"."+s.slice(5,7)+".";
function bar(parent,value,max,label){
  const progress=el(parent,"progress");
  progress.max=Math.max(1,max);
  progress.value=Math.min(value,progress.max);
  progress.setAttribute("aria-label",label);
}

export function sharedBudget(host,main){
  const card=el(main,"details","","group");
  el(card,"summary","Fælles husholdningsbudget · MenuMate");
  const body=el(card,"div");
  const status=el(card,"p");
  status.setAttribute("role","status");
  async function load(budget){
    body.inert=true;
    status.textContent="Henter budget …";
    try{
      const data=await host.h.callWS({type:"homemate/household",...(budget?{budget}:{})});
      if(!card.isConnected)return;
      body.replaceChildren();
      if(!data.budget){status.textContent="Du mangler adgang til fælles budget.";return;}
      status.textContent=budget?"Fælles budget gemt.":"";
      const {limit,fixed,revision}=data.budget;
      const month=data.months?.[0];
      if(month){
        const spent=fixed+month.total;
        el(body,"h2",month.month+" · "+money(spent));
        if(limit){
          el(body,"strong",money(Math.abs(limit-spent))+(spent>limit?" over budget":" tilbage"));
          bar(body,spent,limit,"Forbrug af månedens budget");
        }
        el(body,"p","Faste udgifter "+money(fixed)+" · Kvitteringer "+money(month.receipts)+" · Øvrige skøn "+money(month.estimates));
        el(body,"h3","Indkøb fra MenuMate");
        const peak=Math.max(...data.months.map(m=>m.total));
        for(const m of data.months){
          el(body,"div",m.month+" · "+money(m.total));
          bar(body,m.total,peak,m.month);
        }
      }else el(body,"p","Aktivér MenuMate for at se indkøb og restbeløb.");
      el(body,"p","Gælder hver måned for alle med budgetadgang. Udelad indkøb fra MenuMate i de faste udgifter. Dine personlige poster holdes adskilt.");
      const form=el(body,"form","","group");
      const field=(title,value)=>input(form,title,"number",value/100,{min:0,max:1000000,step:0.01,required:true});
      const cap=field("Månedsramme i kr. (0 slår grænsen fra)",limit);
      const costs=field("Faste udgifter i kr.",fixed);
      el(form,"button","Gem fælles budget").type="submit";
      form.onsubmit=e=>{
        e.preventDefault();
        load({revision,limit:Math.round(cap.valueAsNumber*100),fixed:Math.round(costs.valueAsNumber*100)});
      };
    }catch(error){status.textContent=error.message||"Kunne ikke hente eller gemme budgettet.";}
    finally{body.inert=false;}
  }
  host.action(card,"Hent budget igen",()=>load(),"secondary");
  card.ontoggle=()=>{if(card.open&&!body.childElementCount)load();};
}

export function tablet(host,main){
  main.className="wizard";
  main.style.maxWidth="1100px";
  el(main,"h1","Familiens uge");
  const status=el(main,"p");
  const grid=el(main,"div","","pair");
  const actions=el(main,"div","","actions");
  if(host.appEnabled("taskmate"))host.action(actions,"Åbn TaskMate",()=>host.show("taskmate"));
  if(host.appEnabled("rewardmate"))host.action(actions,"Åbn RewardMate",()=>host.show("rewardmate"),"secondary");
  if(main.requestFullscreen)host.action(actions,"Fuld skærm",async()=>{
    try{if(document.fullscreenElement)await document.exitFullscreen();else await main.requestFullscreen();}
    catch{status.textContent="Browseren tillader ikke fuld skærm.";}
  },"secondary");
  main.style.background="var(--primary-background-color)";
  main.style.overflow="auto";
  let request=0;
  host.refreshTablet=async()=>{
    const version=++request;
    try{
      const {activity}=await host.h.callWS({type:"homemate/household",tablet:true});
      if(!main.isConnected||request!==version)return;
      grid.replaceChildren();
      if(!activity){status.textContent="Kræver aktive opgaver og adgang til familiestatistik.";return;}
      status.textContent="Opdateret kl. "+new Date().toLocaleTimeString("da-DK",{hour:"2-digit",minute:"2-digit"});
      const {goal,weeks,scores}=activity;
      const team=el(grid,"section","","group");
      el(team,"h2","Ugens holdmål");
      if(goal){
        el(team,"strong",goal.title);
        el(team,"p",goal.won?"Klaret!":goal.count+" af "+goal.target+" · "+goal.missing+" mangler at bidrage");
        bar(team,goal.count,goal.target,"Fremskridt mod holdmålet");
        el(team,"small","Holdbonus · "+goal.points+" point pr. spiller");
      }else el(team,"p","Vælg mindst to spillere og en holdbonus i TaskMate.");
      const board=el(grid,"section","","group");
      el(board,"h2","Ugens opgaver");
      if(!scores.length)el(board,"p","Ingen registrerede opgaver endnu.");
      for(const row of scores){
        el(board,"strong",row.name+" · "+row.count);
        bar(board,row.count,scores[0].count,row.name);
      }
      const history=el(grid,"section","","group");
      el(history,"h2","De seneste fire uger");
      for(const row of [...weeks].reverse()){
        el(history,"div","Fra "+date(row.start)+" · "+row.count+" opgaver · "+row.xp+" XP");
        bar(history,row.count,Math.max(...weeks.map(w=>w.count)),date(row.start));
      }
      el(history,"small","Afsluttede opgaver i pointloggen. Ventende godkendelser tæller ikke.");
    }catch{if(version===request){grid.replaceChildren();status.textContent="Kunne ikke hente familiestatistik.";}}
  };
  host.refreshTablet();
}
