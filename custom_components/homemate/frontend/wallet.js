import {el,input,choose} from "./calendar.js";

const kinds={exchange:"Ombyt hold-XP",spend:"Udbetaling",allowance:"Lommepenge"};
export function wallet({view,group,data,button,actions,load}){
  const g=group();
  if(view==="wishes"){
    const name=input(g,"Dit ønske","text","",{maxLength:80});
    button(g,"Tilføj ønske",()=>load("wish",{name:name.value}),true);
    el(g,"small","Alle i familien kan se ønskerne. Dine egne reservationer på andres ønsker er skjult for modtageren.");
    for(const w of data.wishes){
      const card=group(),id=w.id;
      el(card,"small",w.owner);el(card,"h2",w.name);
      if(w.own)button(card,"Fjern ønske",()=>load("unwish",{id}));
      else if(w.taken&&!w.reserved)el(card,"p","Reserveret");
      else button(card,w.reserved?"Frigiv":"Reservér hemmeligt",()=>load("reserve",{id,cancel:w.reserved}),true);
    }
    return;
  }
  el(g,"small","Virtuel sparegris · ingen rigtige betalinger");
  el(g,"h2",data.balance+" kr. · "+data.points+" hold-XP");
  if(data.goal){
    el(g,"strong",data.goal.name+" · "+Math.max(0,data.goal.amount-data.balance)+" kr. tilbage");
    const bar=el(g,"progress");bar.max=data.goal.amount;bar.value=data.balance;
  }
  const amount=node=>input(node,"Hele kroner","number",1,{min:1,max:10000});
  const goal=input(g,"Opsparingsmål","text",data.goal?.name||"");
  const sum=amount(g);sum.value=data.goal?.amount||100;
  button(g,"Gem mål",()=>load("goal",{name:goal.value,amount:+sum.value}));
  if(!data.pending.some(p=>p.own)){
    const ask=group();
    el(ask,"h3","Bed om godkendelse");
    el(ask,"p","10 XP fra Holdånd giver 1 kr. PostMate-point påvirkes ikke.");
    const value=amount(ask),buttons=actions(ask);
    for(const op of ["exchange","spend"])button(buttons,kinds[op],()=>load(op,{amount:+value.value}));
  }
  for(const p of data.pending){
    const row=group();
    el(row,"strong",p.name+" · "+kinds[p.type]+" · "+p.amount+" kr.");
    if(p.own)el(row,"p","Venter på godkendelse");
    else{
      button(row,"Godkend",()=>load("approve",{id:p.id}),true);
      button(row,"Afvis",()=>load("reject",{id:p.id}));
    }
  }
  if(data.accounts.length){
    const grant=group();
    const account=choose(grant,"Giv lommepenge til",data.accounts),value=amount(grant);
    button(grant,"Giv lommepenge",()=>{
      if(confirm("Giv "+value.value+" kr. til "+account.selectedOptions[0].text+"?"))
        load("allowance",{account:account.value,amount:+value.value});
    },true);
  }
  if(data.ledger.length){
    const history=group();el(history,"h3","Bevægelser");
    for(const r of data.ledger)el(history,"p",[r.day,kinds[r.type],r.amount+" kr.",r.by].join(" · "));
  }
}
