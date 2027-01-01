/** Øvelseshjemmet får hverken en Home Assistant-forbindelse eller adgang til brugerens data. */
import {dashboard,dateParts} from "./dashboard.js";

const dishes = [
  ["Tomatsuppe",["Tomater","Løg","Bouillon"],"Svits løget, tilsæt tomater og bouillon, og lad det simre i 20 minutter. Blend suppen."],
  ["Pasta med pesto",["Pasta","Pesto","Parmesan"],"Kog pastaen. Vend den med pesto og lidt kogevand. Riv parmesan over."],
  ["Grøntsagswraps",["Tortillas","Bønner","Avocado"],"Varm bønnerne og brødene. Skær avocadoen i skiver, fordel fyldet og rul sammen."]
];
const days = ["Søndag","Mandag","Tirsdag","Onsdag","Torsdag","Fredag","Lørdag"];
const initial = () => ({
  plan:[0,1,2,1,0,2,1], bought:[], drinks:0, lime:true, fixed:false, parcel:false, waste:false,
  fed:false,km:42000,expense:0,grams:320, printing:false, prints:0, lights:[true,false,false,true], cheap:false, meter:0,
  medals:0,pig:0,packed:[],hidden:[], color:"#116658", dark:false,
  moved:false,posted:false,read:false,discreet:true,favorite:false,room:"Stue",shopping:false
});

export function startDemo(root,catalog,exit) {
  let s=initial(), previous, view="home", day=0;
  const demo = document.createElement("div");
  demo.className="demo";
  root.append(demo);
  const stamp=dateParts({config:{}});
  const date = offset => {
    const d = new Date(stamp.day+"T12:00:00Z");
    d.setUTCDate(d.getUTCDate()+offset);
    return d;
  };
  const weekday = i => i ? days[date(i).getUTCDay()] : "I dag";
  const act = (box,label,run,cls="") => {
    const b=document.createElement("button");
    b.type="button"; b.className=cls; b.textContent=label; b.onclick=run;
    box.append(b);
    return b;
  };
  const go = id => {view=id; render(); root.host.scrollTop=0;};
  const host={
    h:{config:{},states:{price:{state:"1.84",attributes:{unit_of_measurement:"kr./kWh"}}}},
    action:act, show:go, icon:id=>catalog[id][2], nameFor:id=>catalog[id][0]
  };
  function change(fn) {
    previous=structuredClone(s);
    fn();
    const focus=demo.querySelectorAll("button");
    const index=[...focus].indexOf(root.activeElement);
    render();
    if(index>=0) demo.querySelectorAll("button")[index]?.focus({preventScroll:true});
  }
  function overview(main) {
    const today=[];
    function row(app,id,text,note,level="today") {
      today.push({app,id:app+":"+id,text,note,level});
    }
    if(!s.fixed) row("fixmate","filter","Skift filter i emhætten","Filteret ligger i skabet","now");
    if(!s.parcel) row("postmate","parcel","Hent pakken i kiosken","Senest kl. 18");
    if(!s.waste) row("postmate","waste","Stil pap ud","Hentes i morgen");
    row("menumate","dinner",dishes[s.plan[0]][0],"Start kl. 17.30");
    row("wattmate","cheap","Billigst kl. 22–23","0,84 kr./kWh","info");
    if(s.cheap) row("wattmate","wash","Vask planlagt til kl. 22","Sparer 2 kr.");
    if(s.printing) row("printmate","print","Dørknop printes","45 g filament","running");
    const week=s.plan.map((n,i)=>({app:"menumate",text:dishes[n][0],day:date(i).toISOString().slice(0,10),time:"18.00"}));
    week.push({app:"postmate",text:"Tandlæge",day:stamp.day,time:"14.00"});
    week.sort((a,b)=>(a.day+a.time).localeCompare(b.day+b.time));
    host.data=Object.fromEntries(Object.keys(catalog).map(id=>[id,{loaded:!s.hidden.includes(id),price_entity:"price"}]));
    main.innerHTML='<h1>Dit demohjem</h1><div class="overview"></div><h2>Prøv modulerne</h2><section></section>';
    dashboard(host,main.querySelector(".overview"),{today,week,saved:[
      {app:"wattmate",month:s.cheap?44:42,text:"El"},
      {app:"menumate",month:135,text:"Tilbud"}
    ]},stamp);
    for(const [id,[name,desc,icon,tone]] of Object.entries(catalog)){
      if(s.hidden.includes(id)) continue;
      const b=act(main.querySelector("section"),"",()=>go(id),"tile");
      b.style.setProperty("--tone",tone);
      b.innerHTML=`<ha-icon icon="mdi:${icon}"></ha-icon><span><strong>${name}</strong><small>${desc}</small></span>`;
    }
    if(s.hidden.length===Object.keys(catalog).length) act(main,"Vis moduler",()=>go("options"));
  }
  function render() {
    demo.style.setProperty("--accent",s.color);
    demo.style.setProperty("--highlight",s.color);
    demo.classList.toggle("night",s.dark);
    demo.innerHTML=`<div class="practice"><strong>DEMO · Fiktivt hjem</strong><button class="leave">Afslut demo</button></div>
      <main><div class="actions"></div><div class="scene"></div></main>`;
    demo.querySelector(".leave").onclick=exit;
    const actions=demo.querySelector(".actions");
    act(actions,"Demohjem",()=>go("home"),"secondary");
    act(actions,"Prøv 0.9",()=>go("familyDemo"),"secondary");
    act(actions,"Familiens dag",()=>go("dayDemo"),"secondary");
    act(actions,"Tilpas demo",()=>go("options"),"secondary");
    act(actions,"Fortryd",()=>{s=previous; previous=null; render();},"secondary").disabled=!previous;
    act(actions,"Nulstil",()=>{previous=s;s=initial();day=0;host.period="today";host.all=false;go("home");},"secondary");
    const main=demo.querySelector(".scene");
    if(view==="home") return overview(main);
    const title=document.createElement("h1");
    title.textContent=view==="familyDemo"?"Familieliv · HomeMate 0.9":catalog[view]?.[0] || "Tilpas demo";
    main.append(title);
    const text=(value,tag="p")=>{
      const el=document.createElement(tag);el.textContent=value;main.append(el);
      return el;
    };
    const choices=()=>text("","div");
    const button=(label,fn,box=main)=>act(box,label,()=>change(fn));
    const toggle=(label,yes,fn,box=main)=>{
      const b=button(label+" · "+(yes?"Til":"Fra"),fn,box);
      b.setAttribute("aria-pressed",yes);
      b.className=yes?"":"secondary";
    };
    switch(view) {
      case "dayDemo":{
        title.textContent="Familiens dag";
        text("Milo · "+(s.moved?"Der er plads til begge aftaler.":"To aftaler overlapper i morgen kl. 16:30–17:00."),"h2");
        text("Fodbold kl. 16:00–17:00 · Indkøb kl. "+(s.moved?"17:15–17:45":"16:30–17:00"));
        button(s.moved?"Flyt indkøb tilbage":"Flyt indkøb til 17:15",()=>s.moved=!s.moved);
        text("Aftensmad i morgen · "+dishes[s.plan[1]][0],"h2");
        text(dishes[s.plan[1]][1].filter(item=>!s.bought.includes(item)).join(", ")||"Alt er købt");
        act(main,"Åbn morgendagens indkøb",()=>{day=1;go("menumate");});
        toggle("Fast indkøbsopgave",s.shopping,()=>s.shopping=!s.shopping);
        if(s.shopping)text("TaskMate · Tjek madplan og køb de manglende varer hver fredag kl. 15:00.");
        text("NotifyMate · Familien","h2");
        button("Simulér et opslag fra Liv",()=>{s.posted=true;s.read=false;});
        if(s.posted){
          text((s.read?"Læst":"Ny")+" · Nyt indlæg på familietavlen.");
          if(!s.read)button("Markér læst",()=>s.read=true);
        }else text("Ingen nye indlæg");
        text("WallMate · I morgen","h2");
        toggle("Diskret visning",s.discreet,()=>s.discreet=!s.discreet);
        text(s.discreet?"2 aftaler · 1 måltid":"Fodbold, indkøb og "+dishes[s.plan[1]][0]);
        text("MusicMate · "+s.room,"h2");
        text("En stille morgen · Simuleret afspiller");
        button("Flyt til "+(s.room==="Stue"?"Køkken":"Stue"),()=>s.room=s.room==="Stue"?"Køkken":"Stue");
        toggle("Favorit",s.favorite,()=>s.favorite=!s.favorite);
        text("EnergyMate · Spar 2,00 kr. ved at flytte en vask til kl. 22.","h2");
        act(main,"Se strømpriser og planlæg vask",()=>go("wattmate"));
        break;
      }
      case "familyDemo":
        text("🐾 Milo · Skal vi gøre klar til weekendturen?","h2");
        text("Holdånd · pak tre ting sammen og optjen 30 XP.");
        for(const item of ["Badetøj","Tandbørste","Milos bold"]){
          const packed=s.packed.includes(item);
          button((packed?"✓ ":"Pak ")+item,()=>{
            s.packed.push(item);
            if(s.packed.length===3)s.medals=30;
          }).disabled=packed;
        }
        text(s.packed.length+"/3 pakket"+(s.packed.length===3?" · 🏅 Rejseholdet":""));
        text("MoneyMate · "+s.medals+" XP · "+s.pig+" kr.","h2");
        button("Godkend 10 XP til 1 kr.",()=>{s.medals-=10;s.pig++;}).disabled=s.medals<10;
        text("MenuMate · madroulette","h2");
        text(dishes[s.plan[0]][0]+" · "+dishes[s.plan[0]][1].join(", "));
        button("Drej og opdatér indkøbslisten",()=>{s.plan[0]=(s.plan[0]+1+Math.floor(Math.random()*2))%3;});
        break;
      case "options":
        text("Ændringer gælder kun demoen. Luk den for at vende tilbage til dit hjem.");
        toggle("Mørkt tema",s.dark,()=>s.dark=!s.dark);
        for(const [name,color] of [["Hav","#116658"],["Blomme","#734083"],["Tegl","#a04330"]]){
          button(name,()=>s.color=color).setAttribute("aria-pressed",s.color===color);
        }
        text("Vælg moduler","h2");
        for(const [id,[name]] of Object.entries(catalog)) toggle(name,!s.hidden.includes(id),()=>{
          s.hidden=s.hidden.includes(id)?s.hidden.filter(x=>x!==id):[...s.hidden,id];
        });
        break;
      case "menumate": {
        text("Vælg en dag og byt retten. Indkøbslisten følger med.");
        const dates=choices();
        s.plan.forEach((_,i)=>act(dates,weekday(i),()=>{day=i;render();},i===day?"":"secondary"));
        const [name,items,recipe]=dishes[s.plan[day]];
        text(name,"h2");text(recipe);
        button("Byt ret",()=>s.plan[day]=(s.plan[day]+1)%dishes.length);
        text("Indkøb til retten","h2");
        items.forEach(item=>button((s.bought.includes(item)?"✓ ":"")+item,()=>{
          s.bought=s.bought.includes(item)?s.bought.filter(x=>x!==item):[...s.bought,item];
        }).setAttribute("aria-pressed",s.bought.includes(item)));
        break;
      }
      case "barmate":
        text("I baren · Hyldeblomst, danskvand og is");
        toggle("Lime på lager",s.lime,()=>s.lime=!s.lime);
        text(s.lime?"Hyldeblomst med lime":"Hyldeblomstbrus","h2");
        text("Hæld 3 cl hyldeblomstsaft over is. Tilsæt 12 cl danskvand."+(s.lime?" Pres en halv lime i.":""));
        text("Serveret i dag · "+s.drinks);
        button("Servér en alkoholfri drink",()=>s.drinks++);
        break;
      case "fixmate":
        text("Emhætte · Købt for 8 måneder siden · 16 måneders garanti tilbage");
        text(s.fixed?"Næste filterskift om 90 dage":"Filteret skal skiftes i dag","h2");
        button(s.fixed?"Markér som ugjort":"Filter skiftet",()=>s.fixed=!s.fixed);
        break;
      case "postmate":
        text("Pakkeshop · Kiosken på Torvet · Åben til kl. 18");
        button(s.parcel?"Pakken er hentet ✓":"Markér pakken som hentet",()=>s.parcel=!s.parcel);
        text("Pap hentes i morgen kl. 7");
        button(s.waste?"Pap er sat ud ✓":"Pap er sat ud",()=>s.waste=!s.waste);
        text("Aftaler · Tandlæge i dag kl. 14");
        break;
      case "printmate":
        text("Dørknop · 45 g PLA · 1 time og 20 minutter");
        text("På rullen · "+s.grams+" g","h2");
        text("Færdige print · "+s.prints);
        if(s.grams<45) button("Sæt ny rulle på",()=>s.grams=1000);
        else button(s.printing?"Afslut print":"Start prøveprint",()=>{
          if(s.printing){s.grams-=45;s.prints++;}
          s.printing=!s.printing;
        });
        break;
      case "roommate": {
        text("Tryk på et rum for at tænde eller slukke lyset.");
        const plan=text("","div");plan.className="floor";
        ["Stue · Sofa","Køkken · Bord","Værelse · Seng","Entré · Skab"].forEach((room,i)=>{
          const b=button(room+(s.lights[i]?" · Lys tændt":" · Slukket"),()=>s.lights[i]=!s.lights[i],plan);
          b.setAttribute("aria-pressed",s.lights[i]);
        });
        button("Sluk alt lys",()=>s.lights.fill(false));
        break;
      }
      case "petmate":
        text("Luna · Aftensmad kl. 18","h2");
        button(s.fed?"Fodret ✓":"Giv Luna mad",()=>s.fed=!s.fed);
        break;
      case "carmate":
        text("Kilometertæller · "+s.km+" km","h2");
        text(s.km>=42500?"Tid til service":"Næste service ved 42.500 km");
        button("Kør 100 km",()=>s.km+=100);
        break;
      case "budgetmate":
        text("Tilbage i månedens budget · "+(3000-s.expense)+" kr.","h2");
        button("Registrér 100 kr. til indkøb",()=>s.expense+=100);
        break;
      case "wattmate":
        text("Forbrug i dag","h2");
        text("El · "+(9+s.meter*2)+" kWh    ·    Vand · "+(185+s.meter*45)+" liter    ·    Varme · 12 kWh");
        text("En vask bruger 2 kWh og 45 liter vand. Strømmen koster 3,68 kr. nu eller 1,68 kr. kl. 22.");
        button(s.cheap?"Annuller vask kl. 22":"Planlæg vask kl. 22",()=>s.cheap=!s.cheap);
        button("Simulér en vask nu",()=>s.meter++);
        break;
    }
  }
  render();
}
