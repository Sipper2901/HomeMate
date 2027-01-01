import {el} from "./calendar.js";
import {dateParts} from "./dashboard.js";

const badges=["","🎀","🏅","💎"];
const prices=[0,1,3,7];
export function mood(host,node,stamp){
  const state=host.play;
  const done=state?.day===stamp.day?state.done:[];
  const hour=parseInt(stamp.time);
  const weather=host.h.states?.[host.prefs.weather]?.state;
  const label=hour>=22||hour<6?"Søvnig 💤":done.length===3?"Lykkelig 💕":
    done.includes("pairs")?"Stolt 🌟":done.length?"Glad ❤️":
    ["rainy","pouring"].includes(weather)?"Klar til indendørs leg ☔":"Legesyg 🐾";
  const svg=node.querySelector("svg");
  if(svg&&state?.badge){
    const text=document.createElementNS(svg.namespaceURI,"text");
    text.setAttribute("x","50");
    text.setAttribute("y",svg.viewBox.baseVal.height+svg.viewBox.baseVal.y-2);
    text.setAttribute("text-anchor","middle");
    text.setAttribute("font-size","23");
    text.textContent=badges[state.badge];
    svg.append(text);
  }
  return label;
}

export function playroom(host,group,cuddle,draw){
  const progress=el(group,"strong");
  const hint=el(group,"small");
  const actions=el(group,"div","","actions");
  actions.append(cuddle);
  const game=el(group,"div");
  const status=el(group,"small");
  status.setAttribute("role","status");
  const gear=el(el(group,"label","Tilbehør"),"select");
  gear.setAttribute("aria-label","Tilbehør");
  function paint(){
    const {hearts=0,badge=0,done=[],day}=host.play||{};
    progress.textContent="Venskab · "+hearts+" ❤️";
    const today=day===dateParts(host.h).day?done:[];
    hint.textContent="Ét hjerte pr. aktivitet om dagen · "+["Kæl","Vendespil","Godbid"].map((name,i)=>
      (today.includes(["cuddle","pairs","treat"][i])?"✓ ":"○ ")+name).join(" · ");
    gear.replaceChildren();
    ["Intet","Sløjfe","Medalje","Diamant"].forEach((name,i)=>{
      const option=new Option(badges[i]+" "+name+(prices[i]>hearts?" · 🔒 "+prices[i]+" hjerter":""),i);
      option.disabled=prices[i]>hearts;
      gear.add(option);
    });
    gear.value=badge;
  }
  let pending=Promise.resolve();
  function record(patch,feedback){
    pending=pending.then(async()=>{
      if(!group.isConnected)return;
      try{
        const before=host.play?.hearts||0;
        const state=await host.h.callWS({type:"homemate/play",...patch});
        if(!group.isConnected)return;
        if(!Array.isArray(state?.done))throw Error();
        host.play=state;
        paint();
        draw();
        status.textContent=feedback+(state.hearts>before?" · +1 ❤️":"");
      }catch{
        paint();
        status.textContent="Kunne ikke gemme venskab. Prøv igen.";
      }
    });
  }
  gear.onchange=()=>record({badge:Number(gear.value)},"Tilbehør gemt");
  host.action(actions,"Giv virtuel godbid",()=>record({action:"treat"},"Mums! 🍎"),"secondary");
  const start=host.action(actions,"Spil vendespil",()=>{
    if(game.childElementCount){
      game.replaceChildren();
      start.textContent="Spil vendespil";
      return;
    }
    start.textContent="Luk vendespil";
    el(game,"p","Find tre par. Vend to kort ad gangen.");
    const grid=el(game,"div");
    grid.style.cssText="display:grid;grid-template-columns:repeat(3,1fr);gap:8px";
    const deck=["🍎","🌙","⭐","🍎","🌙","⭐"];
    for(let i=deck.length-1;i>0;i--){
      const j=Math.floor(Math.random()*(i+1));
      [deck[i],deck[j]]=[deck[j],deck[i]];
    }
    let first=null,pairs=0,turns=0,waiting=false;
    deck.forEach((face,i)=>{
      const card=host.action(grid,"?",()=>{
        if(waiting||first===card||card.disabled)return;
        card.textContent=face;
        card.setAttribute("aria-label","Kort "+(i+1)+" "+face);
        if(!first){first=card;return;}
        turns++;
        const other=first;
        first=null;
        if(other.textContent===face){
          other.disabled=card.disabled=true;
          status.textContent=++pairs+" af 3 par";
          if(pairs===3){
            game.replaceChildren();
            start.textContent="Spil vendespil";
            record({action:"pairs"},"Alle tre par på "+turns+" forsøg!");
          }
        }else{
          waiting=true;
          setTimeout(()=>{
            for(const tile of [other,card]){
              tile.textContent="?";
              tile.setAttribute("aria-label","Kort "+([...grid.children].indexOf(tile)+1));
            }
            waiting=false;
          },850);
        }
      });
      card.style.cssText="font-size:24px;padding:8px;min-width:0;min-height:60px";
      card.setAttribute("aria-label","Kort "+(i+1));
    });
  },"secondary");
  paint();
  return sound=>record({action:"cuddle"},sound+" ❤️");
}
