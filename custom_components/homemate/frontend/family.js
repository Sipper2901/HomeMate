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
      select.onchange=()=>{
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
}
