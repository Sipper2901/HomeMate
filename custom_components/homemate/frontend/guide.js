import {el, input, calendarSettings, busyRules, save, assess, dayStrip, nextDay, dayName} from "./calendar.js";
import {books} from "./books.js";
import {minuteOfDay} from "./dashboard.js";

const steps=["Velkommen","Vælg moduler","Kalendere","Travle dage","Personlige moduler","Forslag","Forside","Udseende"];
export function guide(host,main){
  const intro=el(main,"details","","group");
  el(intro,"summary","Kom i gang som familie");
  el(intro,"p","Opret en profil pr. konto i Familie. Vælg rettigheder til opgaver, XP og statistik. Hvert medlem kan åbne Udforsk og selv vælge widgets.");
  host.action(intro,"Åbn Udforsk",()=>host.show("discover"),"secondary");
  const progress=host.prefs.guide || {};
  const i=steps[progress.step]?progress.step:0;
  const skipped=new Set(progress.skipped || []);
  const reached=Math.max(progress.reached||0,progress.step||0);
  const remember=step=>save(host,{guide:{step,reached:Math.max(reached,step),
    skipped:[...skipped],done:step===steps.length && !skipped.size}});
  const jump=(step,mark)=>{
    if(!mark && step>i && i<steps.length){
      for(let n=reached;n<step;n++)skipped.add(n);
    }
    if(mark==="skip") skipped.add(i);
    if(mark==="done") skipped.delete(i);
    remember(step);
    host.show("guide");
    const heading=host.shadowRoot.querySelector("main h1");
    if(heading){
      heading.tabIndex=-1;
      heading.focus({preventScroll:true});
    }
  };
  if(progress.step===steps.length){
    el(main,"h1",skipped.size?"Fortsæt, når det passer dig":"Du er klar");
    el(main,"p",skipped.size?"Vælg et trin, du sprang over.":"Du kan altid åbne guiden igen og ændre dine valg.");
    const bar=el(main,"div","","actions");
    for(const n of skipped)host.action(bar,steps[n],()=>jump(n),"secondary");
    host.action(bar,"Start forfra uden at slette valg",()=>jump(0),"secondary");
    host.action(bar,"Til forsiden",()=>host.show("home"));
    return;
  }
  el(main,"small","Trin "+(i+1)+" af "+steps.length);
  const meter=el(main,"progress");meter.max=steps.length;meter.value=i+1;
  meter.setAttribute("aria-label","Trin i opsætningen");
  el(main,"h1",steps[i]);
  const top=el(main,"div","","actions");
  host.action(top,"Gem og luk",()=>{remember(i);host.show("home");},"secondary");
  host.action(top,"Spring over",()=>jump(i+1,"skip"),"secondary");
  const content=el(main,"div");
  function link(text,target){
    host.action(content,text,()=>{remember(i);host.show(target);},"secondary");
  }
  switch(i){
    case 0:
      el(content,"p","Brug kun det, du har brug for. Valgene gemmes i denne browser på din konto. Spring over for at vende tilbage senere.");
      host.action(content,"Prøv demo",()=>host.demo(),"secondary");
      break;
    case 1:
      el(content,"p","Efter første genstart kan du slå et modul til her. Vælg kun de funktioner, I har brug for. Data bevares, når du slår et modul fra.");
      for(const [id,d] of Object.entries(host.data)){
        const row=el(content,"div","","option");
        el(row,"b",host.nameFor(id));
        if(d.loaded) el(row,"span","Klar");
        else if(host.h.user.is_admin){
          el(row,"span","","detail");
          host.controls(row,id);
        }
      }
      break;
    case 2:
      calendarSettings(host,content,()=>host.show("guide"));break;
    case 3:
      busyRules(host,content,()=>jump(i+1,"done"));
      content.querySelector("form button").textContent="Gem og fortsæt";
      break;
    case 4:
      bookChoices(host,content);break;
    case 5:
      suggestionSettings(host,content);break;
    case 6:
      el(content,"p","Vælg vejr, lys og dine vigtigste genveje. Tryk på Gem, og fortsæt guiden fra forsiden.");
      link("Tilpas forsiden","personal");break;
    case 7:
      el(content,"p","Brug paletten foroven til farve, tema, kontrast og større tekst.");
      host.action(content,"Vælg udseende",()=>host.shadowRoot.querySelector(".palette").click(),"secondary");
  }
  const nav=el(main,"div","","actions");
  if(i)host.action(nav,"Tilbage",()=>jump(i-1),"secondary");
  if(i!==3)host.action(nav,i===steps.length-1?"Afslut":"Næste",()=>jump(i+1,"done"));
  const menu=el(main,"details","","guide");
  el(menu,"summary",skipped.size?"Alle trin · "+skipped.size+" sprunget over":"Alle trin");
  steps.forEach((text,n)=>host.action(el(menu,"div","","actions"),(n+1)+". "+text+(skipped.has(n)?" · Sprunget over":""),()=>jump(n),"secondary"));
}

export function bookChoices(host,main){
  el(main,"p","Slå dine egne moduler til her. Oplysninger gemmes under din Home Assistant-bruger. Du kan skjule et modul uden at slette indholdet.");
  for(const [id,[name,desc]] of Object.entries(books)){
    const row=el(main,"div","","option");
    const box=input(row,name+" · "+desc,"checkbox",host.prefs.enabled?.[id]);
    box.onchange=()=>save(host,{enabled:{...host.prefs.enabled,[id]:box.checked}});
  }
}
const tips={day:"Min dag · lad Milo prioritere opgaver og næste aftale",meal:"Hjælp med mad på travle dage",power:"Strøm og usædvanligt forbrug",post:"Pakker og huskeliste",home:"Vedligeholdelse og rum",clash:"Aftaler på samme tid"};
export function suggestionSettings(host,main){
  el(main,"p","Vælg forslag på din forside. De bruger lokale regler og starter ingen apparater. Slå dem til enkeltvis.");
  for(const [key,name] of Object.entries(tips)){
    const box=input(el(main,"div","","option"),name,"checkbox",host.prefs.tips?.[key]);
    box.onchange=()=>save(host,{tips:{...host.prefs.tips,[key]:box.checked}});
  }
}
// Kalenderen leverer lokale minutintervaller for de næste syv dage.
export function nextClash(rows,stamp){
  const now=minuteOfDay(stamp);
  const timed=rows.filter(r=>r.app==="calendar" && r.interval && r.day>=stamp.day &&
    r.interval[1]>r.interval[0] && (r.day!==stamp.day || r.interval[1]>now));
  timed.sort((a,b)=>a.day.localeCompare(b.day)||a.interval[0]-b.interval[0]);
  let day,end;
  for(const row of timed){
    const [start,stop]=row.interval;
    if(row.day===day && start<end)return {day,start,stop:Math.min(end,stop)};
    day=row.day;end=stop;
  }
  return null;
}

export function hints(host,box,data,stamp,clash){
  const prefs=host.prefs, tips=prefs.tips || {};
  const rows=data.week.filter(r=>r.app==="calendar");
  if(Object.keys(prefs.busy || {}).length || rows.length) dayStrip(host,box,rows,stamp,data.calendarError);
  const ready=id=>host.data[id]?.loaded;
  const items=[];
  for(const r of data.today){
    if(!ready(r.app))continue;
    if(tips.power && r.id==="wattmate:cheap")items.push(["Flyt en vask? "+r.text,r.app]);
    if(tips.power && r.id?.endsWith(":odd") && ready("fixmate"))items.push([r.text+" · Tjek service i FixMate","fixmate"]);
    if(tips.post && r.app==="postmate" && r.note)items.push([r.text+" · "+r.note,["☑️","⚡"].includes(r.icon)?"taskmate":"postmate"]);
    if(tips.home && ["fixmate","roommate"].includes(r.app) && r.level==="now")items.push([r.text,r.app]);
  }
  if(tips.meal && ready("menumate") && assess(prefs,stamp.day,rows).busy)
    items.unshift(["Travl dag · Se efter rester eller vælg en hurtig ret","menumate"]);
  if(tips.clash && clash){
    const when=clash.day===stamp.day?"i dag":clash.day===nextDay(stamp.day,1)?"i morgen":dayName(clash.day);
    const time=n=>String(Math.floor(n/60)).padStart(2,"0")+":"+String(n%60).padStart(2,"0");
    items.unshift(["Aftaler overlapper "+when+" kl. "+time(clash.start)+"–"+time(clash.stop)+" · Se dagen","days",clash.day]);
  }
  if(!items.length)return;
  const section=el(box,"div","","group");
  el(section,"h2","Forslag til dig");
  for(const [text,view,day=stamp.day] of items.slice(0,4))host.action(section,text,()=>{host.selectedDay=day;host.show(view);},"secondary");
}
