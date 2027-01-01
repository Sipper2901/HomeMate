// The five original pets keep their drawings and legacy numeric preferences.
const groups=[
  ["Hjem og gård","Nus nus!",[
    ["Kat","🐱"],["Hund","🐶"],["Kanin","🐰"],["Hamster","🐹"],["Mus","🐭"],["Rotte","🐀"],["Puddel","🐩"],["Sort kat","🐈‍⬛"],["Hest","🐴"],["Æsel","🫏"],["Ko","🐮"],["Tyr","🐂"],["Gris","🐷"],["Ged","🐐"],["Får","🐑"],["Vædder","🐏"],["Lama","🦙"]
  ]],
  ["Skov og fjeld","Snif snif!",[
    ["Bjørn","🐻"],["Ræv","🦊"],["Ulv","🐺"],["Hjort","🦌"],["Elg","🫎"],["Pindsvin","🦔"],["Egern","🐿️"],["Bæver","🦫"],["Odder","🦦"],["Grævling","🦡"],["Vaskebjørn","🦝"],["Stinkdyr","🦨"],["Vildsvin","🐗"],["Flagermus","🦇"],["Isbjørn","🐻‍❄️"],["Bison","🦬"]
  ]],
  ["Savanne og ørken","Sikke en dejlig dag!",[
    ["Løve","🦁"],["Leopard","🐆"],["Elefant","🐘"],["Giraf","🦒"],["Zebra","🦓"],["Næsehorn","🦏"],["Flodhest","🦛"],["Kamel","🐫"],["Dromedar","🐪"],["Vandbøffel","🐃"]
  ]],
  ["Jungle og fjerne egne","Mere, tak!",[
    ["Tiger","🐯"],["Panda","🐼"],["Koala","🐨"],["Kænguru","🦘"],["Abe","🐵"],["Gorilla","🦍"],["Orangutang","🦧"],["Dovendyr","🦥"]
  ]],
  ["Fugle","Pip pip!",[
    ["Høne","🐔"],["Hane","🐓"],["Kylling","🐥"],["And","🦆"],["Gås","🪿"],["Svane","🦢"],["Due","🕊️"],["Ugle","🦉"],["Ørn","🦅"],["Påfugl","🦚"],["Papegøje","🦜"],["Flamingo","🦩"],["Pingvin","🐧"],["Kalkun","🦃"],["Dronte","🦤"],["Sangfugl","🐦"]
  ]],
  ["Hav og sø","Plask!",[
    ["Hval","🐋"],["Delfin","🐬"],["Sæl","🦭"],["Haj","🦈"],["Fisk","🐟"],["Tropisk fisk","🐠"],["Kuglefisk","🐡"],["Blæksprutte","🐙"],["Tiarmet blæksprutte","🦑"],["Vandmand","🪼"],["Krabbe","🦀"],["Hummer","🦞"],["Reje","🦐"],["Østers","🦪"]
  ]],
  ["Krybdyr og padder","Sol og kæl!",[
    ["Frø","🐸"],["Slange","🐍"],["Firben","🦎"],["Skildpadde","🐢"],["Krokodille","🐊"]
  ]],
  ["Smådyr","Kilde kilde!",[
    ["Bi","🐝"],["Sommerfugl","🦋"],["Mariehøne","🐞"],["Snegl","🐌"],["Myre","🐜"],["Bille","🪲"],["Larve","🐛"],["Fårekylling","🦗"],["Edderkop","🕷️"],["Skorpion","🦂"],["Myg","🦟"],["Flue","🪰"],["Kakerlak","🪳"],["Regnorm","🪱"]
  ]],
  ["Fortid og fantasi","Magisk!",[
    ["Mammut","🦣"],["Tyrannosaurus rex","🦖","t-rex dinosaur"],["Langhals","🦕","dinosaur"],["Drage","🐲"],["Enhjørning","🦄"],["Føniks","🐦‍🔥"]
  ]]
];

export const zoo=groups.flatMap(([group,sound,rows])=>rows.map(([name,icon,alias=""])=>({name,icon,group,sound,alias})));

export function animalPicker(parent,selected,change,el,input){
  const search=input(parent,"Søg efter dyr","search","",{placeholder:"Fx pingvin eller dinosaur"});
  const category=el(el(parent,"label","Dyregruppe"),"select");
  category.add(new Option("Alle dyr ("+zoo.length+")",""));
  for(const [name] of groups)category.add(new Option(name,name));
  const species=el(el(parent,"label","Dyreart"),"select");
  const status=el(parent,"small");
  status.setAttribute("role","status");
  function filter(){
    const term=search.value.trim().toLocaleLowerCase("da");
    const matches=zoo.filter(a=>(!category.value||category.value===a.group)&&
      (a.name+" "+a.alias+" "+a.icon).toLocaleLowerCase("da").includes(term))
      .sort((a,b)=>a.name.localeCompare(b.name,"da"));
    species.replaceChildren();
    const placeholder=new Option("Vælg dyr","");
    placeholder.disabled=true;
    species.add(placeholder);
    for(const a of matches)species.add(new Option(a.name,a.name));
    species.value=matches.some(a=>a.name===selected)?selected:"";
    species.disabled=!matches.length;
    status.textContent=matches.length?matches.length+" dyr · Valgt: "+selected:"Ingen dyr fundet. Prøv en anden søgning eller gruppe.";
  }
  species.onchange=()=>{
    selected=species.value;
    change(selected);
    filter();
  };
  category.onchange=search.oninput=filter;
  filter();
}
