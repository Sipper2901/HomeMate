import {zoo} from "./zoo.js";
import {el,input} from "./calendar.js";

export function familyPage(host,main){
  el(main,"h1","Familie");
  el(main,"p","Familiemedlemmer kan se hinandens profilnavne. Profiler ændrer ikke adgangen til enheder, kalendere eller personlige poster.");
  const status=el(main,"p","Henter profiler…");
  status.setAttribute("role","status");
  const content=el(main,"div");
  async function request(change){
    refresh.disabled=true;
    content.inert=true;
    try {
      const data=await host.h.callWS({type:"homemate/family",...(change?{change}:{})});
      if(!main.isConnected) return;
      content.replaceChildren();
      status.textContent=change?"Familien er opdateret.":"";
      if(!data.members.length) el(content,"p","Ingen synlige familieprofiler. En administrator kan tilføje medlemmer.");
      for(const member of data.members) el(content,"div",member.name+(member.me?" (dig)":""),"option");
      if(!data.accounts?.length) return;
      el(content,"h2","Administrer profiler");
      const select=el(el(content,"label","Home Assistant-konto"),"select");
      data.accounts.forEach(a=>select.add(new Option(a.label,a.id)));
      const field=input(content,"Profilnavn","text","",{maxLength:40});
      const actions=el(content,"div","","actions");
      const save=host.action(actions,"Gem profil",()=>request({account:select.value,name:field.value.trim()}));
      const remove=host.action(actions,"Fjern profil",()=>{
        if(confirm("Fjern profilen fra familien? Home Assistant-kontoen bevares.")) request({account:select.value,name:""});
      },"secondary");
      field.oninput=()=>{save.disabled=!field.value.trim();};
      const gift=el(content,"div","","group");
      el(gift,"strong","Giv et virtuelt kæledyr");
      el(gift,"small","Erstatter navn og dyreart på den valgte profil. Brugeren ser ændringen næste gang HomeMate åbnes.");
      const petName=input(gift,"Gavens navn","text","Milo",{maxLength:24});
      const species=el(el(gift,"label","Vælg dyr til profilen"),"select");
      for(const a of [...zoo].sort((a,b)=>a.name.localeCompare(b.name,"da")))
        species.add(new Option(a.icon+" "+a.name,a.name));
      const give=host.action(gift,"Giv kæledyr",async()=>{
        const account=select.value;
        const name=petName.value.trim()||"Milo";
        if(!confirm("Giv "+species.value+" med navnet "+name+" til "+select.selectedOptions[0].text+"?"))return;
        content.inert=true;
        try{
          await host.h.callWS({type:"homemate/pet",account,pet:{name,animal:species.value}});
          status.textContent="Kæledyret er givet.";
        }catch{status.textContent="Kæledyret kunne ikke gives.";}
        finally{content.inert=false;}
      });
      select.onchange=()=>{
        give.disabled=!data.accounts[select.selectedIndex].name;
        field.value=data.accounts[select.selectedIndex].name;
        remove.disabled=!field.value;
        field.oninput();
      };
      select.onchange();
    } catch {
      status.textContent="Kunne ikke opdatere familieprofilerne. Kontrollér forbindelsen og prøv igen.";
    } finally {content.inert=false;refresh.disabled=false;}
  }
  const refresh=host.action(main,"Opdater profiler",()=>request(),"secondary");
  host.action(main,"Til forsiden",()=>host.show("home"),"secondary");
  request();
  if(host.h.user.is_owner)accessPage(host,main);
}

function accessPage(host,main){
  el(main,"h2","Rettigheder");
  el(main,"p","Vælg en konto og giv adgang til de områder, personen må styre. En administrator i Home Assistant får ingen særrettigheder her. Kun ejerkontoen kan ændre listen.");
  const status=el(main,"p");
  status.setAttribute("role","status");
  const box=el(main,"div","","group");
  async function load(change={}){
    box.inert=true;
    try{
      const data=await host.h.callWS({type:"homemate/access",...change});
      if(!main.isConnected||!data.accounts)return;
      box.replaceChildren();
      const account=el(el(box,"label","Vælg konto til rettigheder"),"select");
      data.accounts.forEach(a=>account.add(new Option(a.name+(a.owner?" · ejer":"")+" · "+a.id.slice(-6),a.id)));
      if(change.account)account.value=change.account;
      const fields=Object.entries(data.labels).map(([id,title])=>[id,input(box,title,"checkbox")]);
      account.onchange=()=>{
        status.textContent="";
        const row=data.accounts[account.selectedIndex];
        for(const [id,field] of fields)field.checked=row.areas.includes(id);
      };
      account.onchange();
      host.action(box,"Gem rettigheder",()=>load({account:account.value,areas:fields.filter(([,field])=>field.checked).map(([id])=>id)}));
      if(change.account){
        status.textContent="Rettigheder gemt.";
        if(change.account===host.h.user.id){
          host.rights=change.areas;
        }
      }
    }catch{status.textContent="Kunne ikke hente eller gemme rettigheder. Kontrollér ejerkontoen.";}
    finally{box.inert=false;}
  }
  load();
}
