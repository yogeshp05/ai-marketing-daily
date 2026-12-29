const dataUrl='data.json';
const fallbackDataUrl='https://raw.githubusercontent.com/yogeshp05/ai-marketing-daily/main/data.json';

// Stories without a usable source image get an illustration drawn here from the headline: oversized
// objects, long shadows and tiny figures in a few flat colors. The same headline always gives the
// same drawing, so nothing has to be stored or maintained.
const sectionColors={
  'google ads':'#1f6b52','microsoft ads':'#1f4fa3','meta ads':'#3b3f9c','amazon ads':'#a8641a',
  'tiktok ads':'#7a2f63','linkedin ads':'#1d5f8f','search & seo':'#58702a','analytics':'#14707a',
  'ai & agents':'#5a3d9a','creative ai & design':'#96386b','martech & automation':'#345a7c','ecommerce':'#8a4a24'
};
// Drawing helpers for a 320x180 canvas. Colors: m = section color, c = cream, r = red, o = ochre, k = ink,
// sh = shaded face, hl = lit face, sd = cast shadow. Light falls from the upper left.
const poly=(points,color)=>'<polygon class="'+color+'" points="'+points.join(' ')+'"/>';
const dot=(x,y,r,color)=>'<circle class="'+color+'" cx="'+x+'" cy="'+y+'" r="'+r+'"/>';
const line=(x1,y1,x2,y2,color,width)=>'<path class="ln '+color+'" style="stroke-width:'+width+'" d="M'+x1+' '+y1+'L'+x2+' '+y2+'"/>';
const shadow=points=>poly(points,'sd');
// A block at (x, y), its front-bottom-left corner, with depth d running back to the right.
// Raised blocks cast no shadow of their own on the ground.
const box=(x,y,w,h,d,color,raised=false)=>{
  const u=d/2,sx=h*.8,sy=h*.24,top=[x,y-h,x+d,y-h-u,x+w+d,y-h-u,x+w,y-h],side=[x+w,y,x+w+d,y-u,x+w+d,y-h-u,x+w,y-h];
  return (raised?'':shadow([x,y,x+sx,y+sy,x+w+sx,y+sy,x+w+d+sx,y-u+sy,x+w+d,y-u]))+poly([x,y,x+w,y,x+w,y-h,x,y-h],color)+
    poly(side,color)+poly(side,'sh')+poly(top,color)+poly(top,'hl');
};
const person=(x,y,k,color='k')=>'<g transform="translate('+x+' '+y+') scale('+k+')">'+
  '<path class="sd" d="M-2 0L10 4.5 13 3.2 2 0z"/><path class="'+color+'" d="M-2.3 0l.5-6-.9-.3.4-5.200Q0-13 2.3-11.500l.4 5.2-.9.3.5 6H.5L0-5-.5 0z"/>'+
  '<circle class="'+color+'" cx="0" cy="-14" r="1.9"/></g>';
const coins=(x,y,r,count,color)=>{
  const h=count*7;
  let out=shadow([x-r,y,x-r+h*.8,y+h*.24+6,x+r+h*.8,y+h*.24+6,x+r,y]);
  for(let i=0;i<count;i++){
    const t=y-i*7;
    out+='<path class="'+color+'" d="M'+(x-r)+' '+(t-6)+'v6a'+r+' 7 0 0 0 '+2*r+' 0v-6z"/><path class="sh" d="M'+x+' '+(t-6)+'v13a'+r+' 7 0 0 0 '+r+' -7v-6z"/>'+
      '<ellipse class="'+color+'" cx="'+x+'" cy="'+(t-6)+'" rx="'+r+'" ry="7"/><ellipse class="hl" cx="'+x+'" cy="'+(t-6)+'" rx="'+r+'" ry="7"/>';
  }
  return out;
};
const flag=(x,y)=>line(x,y,x,y-24,'k',2)+poly([x,y-24,x+16,y-19,x,y-13],'r');
const wall=(x,y,w)=>poly([x,y,x+w,y-14,x+w,y-44,x,y-34],'m')+poly([x,y,x+w,y-14,x+w,y-44,x,y-34],'sh');
const stripes=(x,y,w)=>poly([x,y,x+w,y-6,x+w,y,x,y+7],'c')+[0,2,4,6].map(i=>{
  const s=w/8,p=x+i*s,f=n=>y-6*(n-x)/w;
  return poly([p,f(p),p+s,f(p+s),p+s,f(p+s)+6.5,p,f(p)+6.8],'r');
}).join('');
const slab=(x,y,w,h,raised)=>box(x,y,w,h,7,'c',raised)+poly([x+6,y-h+7,x+w-6,y-h+7,x+w-6,y-h+16,x+6,y-h+16],'m')+
  [0,1,2,3].map(i=>y-h+23+i*8).filter(t=>t<y-6).map((t,i)=>poly([x+6,t,x+w-(i%2?16:6),t,x+w-(i%2?16:6),t+3,x+6,t+3],'k')).join('');
// Each scene: the headline words that call for it, and its drawing.
const scenes={
  policy:[/\b(bans?|banned|bars?|barred|block\w*|polic\w*|rules?|privacy|fraud\w*|alarm|scrambled|unapproved|exclusions?|fines?|sues?|lawsuit|accus\w*|injection|safety|locks?|clause|constitution|watchdog)\b/i,
    ()=>wall(40,96,240)+box(60,132,34,58,18,'m')+poly([66,88,88,88,88,106,66,106],'k')+shadow([104,134,250,134,262,140,116,140])+box(98,136,8,30,5,'r')+stripes(104,108,146)+box(212,152,34,24,16,'r')+person(150,156,1.2)],
  budget:[/\b(budgets?|spend\w*|costs?|pric\w*|revenue|sales?|money|paid|pay|dollars?|roi|bidding|growth|deals?)\b/i,
    ()=>coins(74,146,20,3,'o')+coins(124,140,20,6,'m')+coins(176,134,20,10,'o')+coins(230,142,20,5,'m')+flag(176,64)+person(186,63,.9)+person(44,140,1.2)],
  video:[/\b(videos?|tv|ctv|television|streaming|youtube|film|vizio|reels?|livestreams?)\b/i,
    ()=>box(84,132,140,86,20,'m')+poly([93,55,215,55,215,123,93,123],'k')+poly([140,70,178,89,140,108],'r')+box(98,142,14,10,8,'o')+box(196,142,14,10,8,'o')+person(56,138,1.4)+person(72,146,1.4)],
  agent:[/\b(agents?|agentic|robots?|bots?|automat\w*|autonomous|muse|symphony)\b/i,
    ()=>shadow([128,146,176,166,262,166,196,140])+box(128,146,20,30,10,'k',true)+box(164,146,20,30,10,'k',true)+box(118,118,74,46,22,'m',true)+box(128,68,54,36,18,'m',true)+dot(145,50,6,'c')+dot(167,50,6,'c')+dot(146,50,2.5,'k')+dot(168,50,2.5,'k')+line(155,32,155,20,'k',3)+dot(155,17,4.5,'r')+poly([118,80,110,80,84,110,92,116,118,94],'m')+poly([110,80,84,110,92,116,96,111],'sh')+box(70,120,22,18,12,'r',true)+person(58,146,1.4)+dot(155,95,8,'o')],
  shopping:[/\b(shop\w*|commerce|ecommerce|retail\w*|checkout|merchants?|products?|stores?|sellers?|carousels?|black friday)\b/i,
    ()=>box(92,142,84,84,28,'r')+poly([120,142,120,112,146,112,146,142],'k')+'<path class="ln k" d="M112 66c0-40 40-40 40 0"/>'+box(208,150,40,42,16,'m')+'<path class="ln k" d="M218 114c0-20 20-20 20 0"/>'+person(133,142,1.2,'c')+person(70,146,1.3)],
  data:[/\b(analytics|data|measur\w*|reports?|reporting|attribution|conversions?|insights?|kpis?|tracking|trends?|study|studies|scores?|findings|count|credit|ranks?)\b/i,
    ()=>box(66,146,34,26,16,'o')+box(110,142,34,50,16,'m')+box(154,138,34,72,16,'o')+box(198,134,34,92,16,'m')+flag(224,37)+person(90,117,1)+person(212,40,.9)],
  search:[/\b(search|seo|geo|ai overviews?|rankings?|visibility|queries|crawl\w*|index\w*|websites?|bing|traffic)\b/i,
    ()=>slab(66,134,46,66)+slab(118,128,46,66)+shadow([176,146,262,170,276,166,200,136])+'<path class="ln k" style="stroke-width:9" d="M206 98l38 48"/>'+dot(184,72,36,'r')+dot(184,72,27,'lens')+'<path class="hl" d="M166 72a20 20 0 0 1 18-19l3 7a14 14 0 0 0-14 13z"/>'+person(100,160,1.4)],
  creative:[/\b(image\w*|creatives?|design\w*|visuals?|studio|art|photos?|animat\w*|worlds?)\b/i,
    ()=>shadow([88,138,196,138,268,164,140,164])+line(110,130,94,150,'k',4)+line(196,130,210,150,'k',4)+box(88,132,128,96,10,'c',true)+poly([96,44,208,44,208,124,96,124],'m')+dot(182,66,11,'o')+poly([96,124,132,78,156,104,172,88,208,124],'k')+poly([132,78,146,124,96,124],'sh')+shadow([236,150,286,164,290,160,246,146])+poly([238,54,250,58,240,138,232,150,228,136],'r')+poly([250,58,240,138,234,137,244,56],'sh')+poly([228,136,240,138,232,150],'c')+person(70,146,1.4)],
  code:[/\b(apis?|sdk|mcp|developers?|integrations?|connect\w*|code|javascript|version|algorithm|open source)\b/i,
    ()=>box(52,142,60,74,22,'m')+box(206,142,56,74,22,'o')+shadow([134,150,206,150,226,158,150,158])+box(112,104,94,9,22,'r',true)+'<path class="ln c" d="M76 88l-10 13 10 13M90 88l10 13-10 13"/>'+poly([220,86,246,86,246,94,220,94],'k')+poly([220,102,246,102,246,110,220,110],'k')+person(160,97,1.2)+person(150,164,1.3)],
  message:[/\b(emails?|newsletters?|whatsapp|messag\w*|inbox|sms)\b/i,
    ()=>box(84,140,136,82,24,'c')+poly([84,58,152,108,220,58],'m')+poly([152,108,220,58,220,63,152,114,84,63,84,58],'sh')+dot(152,104,11,'r')+line(84,140,132,96,'m',2)+line(220,140,172,96,'m',2)+person(64,146,1.4)+box(250,160,14,14,8,'r')],
  chat:[/\b(chat\w*|gemini|claude|gpt\S*|openai|assistants?|copilot|ai models?|llms?|voice|prompt\w*)\b/i,
    ()=>shadow([92,134,170,134,196,146,120,146])+box(62,104,108,64,16,'m',true)+poly([84,104,108,104,84,128],'m')+dot(94,72,6,'c')+dot(116,72,6,'c')+dot(138,72,6,'c')+box(176,138,78,46,14,'r')+poly([226,138,240,138,240,156],'r')+poly([188,104,240,104,240,110,188,110],'c')+poly([188,118,224,118,224,124,188,124],'c')+person(146,160,1.4)],
  people:[/\b(creators?|brands?|audiences?|people|customers?|influencers?|b2b|agenc\w*|buyers?|users?|teens|consumers?|community)\b/i,
    ()=>[[70,120],[104,112],[142,118],[182,110],[222,118],[250,130]].map(p=>person(p[0],p[1],2.2)).join('')+person(88,152,3)+person(206,154,3)+person(148,160,4,'r')],
  billboard:[/\b(ads?|advertis\w*|campaigns?|sponsored|marketing|marketers?|media|promot\w*)\b/i,
    ()=>line(110,100,110,148,'k',6)+line(206,100,206,142,'k',6)+shadow([106,148,206,142,272,160,170,168])+box(78,112,150,76,14,'m',true)+poly([86,44,220,44,220,104,86,104],'c')+poly([108,66,124,66,152,50,152,98,124,82,108,82],'r')+poly([108,74,152,74,152,98,124,82,108,82],'sh')+'<path class="ln k" style="stroke-width:4" d="M164 62c8 7 8 17 0 24M176 54c14 12 14 28 0 40"/>'+line(240,150,228,82,'o',3)+line(248,150,236,82,'o',3)+[0,1,2,3,4,5].map(i=>line(238-i*1.9,140-i*11,247-i*1.9,140-i*11,'o',2)).join('')+person(238,108,1.1)+person(74,146,1.3)],
  news:[/$^/,
    ()=>box(92,144,120,20,34,'m')+box(98,124,112,14,32,'c',true)+box(90,110,122,16,34,'o',true)+box(100,94,110,14,32,'c',true)+poly([152,76,216,76,226,71,206,71],'sd')+slab(148,76,54,50,true)+person(130,76,1.2)+person(70,146,1.4)]
};
const backdrops=[
  '<path class="sky1" d="M0 0h320v98L0 112z"/>',
  '<path class="sky2" d="M0 0h320v110L0 92z"/>',
  '<path class="sky1" d="M0 0h320v104H0z"/><circle class="o" cx="262" cy="36" r="17"/>',
  '<path class="sky2" d="M0 0h320v96L0 110z"/><path class="m" opacity=".3" d="M0 70l70-7v41L0 110zM250 58l70-10v48l-70 3z"/>'
];
const hash=text=>[...String(text)].reduce((h,c)=>Math.imul(h^c.charCodeAt(0),16777619)>>>0,2166136261);
// Prefers a scene that the section has not used yet, so that neighbors look different.
const pickScene=(title,used)=>{
  const matches=Object.keys(scenes).filter(name=>scenes[name][0].test(title));
  const name=matches.find(m=>!used.has(m))||['news','billboard','people','data'].find(n=>!used.has(n))||matches[0]||'news';
  used.add(name);
  return name;
};
const cover=(title,section,used=new Set(),hidden=false)=>{
  const h=hash(title);
  const color=sectionColors[String(section||'').toLowerCase()]||'#3f3b35';
  const name=pickScene(String(title||''),used);
  const flip=name!=='video'&&(h>>>7)%2;
  return '<div class="cover" style="--cover:'+color+'" aria-hidden="true"'+(hidden?' hidden':'')+'>'+
    '<svg viewBox="0 0 320 180" preserveAspectRatio="xMidYMid slice">'+'<g'+(flip?' transform="matrix(-1 0 0 1 320 0)"':'')+'>'+backdrops[(h>>>4)%4]+scenes[name][1]()+'</g></svg>'+
    '<span class="cover-label">Illustration</span></div>';
};
// A source image that fails to load is swapped for the illustration that follows it.
const storyArt=(s,used)=>(s.image?'<img class="story-image" src="'+safeText(s.image)+'" alt="'+safeText(s.title)+'" loading="lazy" onerror="this.hidden=true;this.nextElementSibling.hidden=false">':'')+cover(s.title,s.section,s.image?undefined:used,!!s.image);

async function loadData(){
  try{
    const r=await fetch(dataUrl+'?v='+Date.now(),{cache:'no-store'});
    if(!r.ok) throw new Error('Local data.json returned '+r.status);
    return await r.json();
  }catch(localError){
    const r=await fetch(fallbackDataUrl+'?v='+Date.now(),{cache:'no-store'});
    if(!r.ok) throw new Error('Fallback data.json returned '+r.status);
    return await r.json();
  }
}
async function init(){
  const d=await loadData();
  document.getElementById('editionDate').textContent=d.date;
  document.getElementById('authorName').textContent=d.author||'Yogesh Raghupati';
  document.getElementById('leadTitle').textContent=d.lead.title;
  document.getElementById('leadDeck').textContent=d.lead.deck;
  document.getElementById('leadLink').href=d.lead.url;
  const leadImage=document.getElementById('leadImage');
  if(leadImage){
    const caption=leadImage.parentElement.querySelector('figcaption');
    const showCover=()=>{
      leadImage.hidden=true;
      leadImage.insertAdjacentHTML('afterend',cover(d.lead.title,''));
      if(caption) caption.hidden=true;
    };
    if(d.lead.image){
      leadImage.onerror=()=>{leadImage.onerror=null;showCover();};
      leadImage.alt=d.lead.title;
      leadImage.src=d.lead.image;
      leadImage.hidden=false;
    }else showCover();
  }
  document.getElementById('note').textContent=d.note;
  document.getElementById('nav').innerHTML=d.sections.map(s=>'<a href="#'+slug(s.name)+'">'+s.name+'</a>').join('');
  document.getElementById('ticker').textContent=d.ticker.join(' • ');
  document.getElementById('sections').innerHTML=d.sections.map(s=>{const platform=sectionPlatform(s),used=new Set();return '<section class="section" id="'+slug(s.name)+'"><h3 class="section-heading">'+(platform?'<img class="platform-logo" src="'+platform.logo+'" alt="'+safeText(platform.name)+' logo" loading="lazy" onerror="this.hidden=true">':'')+'<span>'+safeText(s.name)+'</span></h3><div class="grid">'+((s.stories||[]).map(st=>story({...st,section:s.name},used)).join('')||'<p class="no-news">No relevant update found in the last 30 days.</p>')+'</div></section>'}).join('')+summarySection(d.summary);
}
function sectionPlatform(s){const n=String(s.name||'').toLowerCase();const all=(s.stories||[]).map(x=>[x.title,x.tool,x.source].join(' ')).join(' ').toLowerCase();const platforms=[{match:/google ads|google marketing|google.*api/,name:'Google Ads',logo:'https://cdn.simpleicons.org/googleads'},{match:/microsoft ads|microsoft advertising/,name:'Microsoft Advertising',logo:'https://cdn.simpleicons.org/microsoftadvertising'},{match:/meta ads|facebook|instagram|meta/,name:'Meta',logo:'https://cdn.simpleicons.org/meta'},{match:/amazon ads|amazon advertising/,name:'Amazon Ads',logo:'https://cdn.simpleicons.org/amazon'},{match:/tiktok/,name:'TikTok',logo:'https://cdn.simpleicons.org/tiktok'},{match:/linkedin/,name:'LinkedIn',logo:'https://cdn.simpleicons.org/linkedin'},{match:/shopify|ecommerce|commerce/,name:'Shopify',logo:'https://cdn.simpleicons.org/shopify'},{match:/seo|search/,name:'Google Search',logo:'https://cdn.simpleicons.org/googlesearch'},{match:/analytics|attribution/,name:'Google Analytics',logo:'https://cdn.simpleicons.org/googleanalytics'},{match:/martech|automation|agent|ai model|ai & agents/,name:'OpenAI',logo:'https://cdn.simpleicons.org/openai'}];let found=platforms.find(p=>p.match.test(n));if(!found)found=platforms.find(p=>p.match.test(all));return found||null;}
function safeText(v){ return String(v??'').replace(/[&<>"']/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m])); }
function summarySection(s){ if(!s||!(s.topics||[]).length) return ''; return '<section class="section summary-section" id="what-s-actually-new"><h3>'+safeText(s.title)+'</h3><p class="summary-intro">'+safeText(s.intro)+'</p>'+(s.topics||[]).map(t=>'<article class="story summary-topic"><div class="meta">'+safeText(t.status)+'</div><h4>'+safeText(t.topic)+'</h4><p><strong>Common context:</strong> '+safeText(t.common_context)+'</p><ul>'+(t.unique_points||[]).map(p=>{const item=typeof p==='string'?p:p.point||''; const source=typeof p==='object'&&p.source?p.source:''; const when=typeof p==='object'&&p.when?p.when:''; const url=typeof p==='object'&&p.url?p.url:''; return '<li>'+((source||when)?'<strong>'+safeText([source,when].filter(Boolean).join(' · '))+':</strong> ':'')+safeText(item)+(url?' <a href="'+url+'" target="_blank" rel="noopener">Source</a>':'')+'</li>';}).join('')+'</ul><p><strong>Bottom line:</strong> '+safeText(t.bottom_line)+'</p></article>').join('')+'</section>'; }
function story(s,used){
  const body=s.summary||s.what||'';
  const why=s.why||'';
  const use=s.use_case||'';
  const status=s.status||'';
  return '<article class="story">'+storyArt(s,used)+'<div class="meta">'+safeText(status?status+' · ':'')+safeText(s.source||'Adzette')+' · '+safeText(s.when||'')+'</div><h4><a href="'+(s.url||'#')+'" target="_blank" rel="noopener">'+safeText(s.title||'Untitled story')+'</a></h4>'+(body?'<p>'+safeText(body)+'</p>':'')+(why?'<p><strong>Why it matters:</strong> '+safeText(why)+'</p>':'')+(use?'<p><strong>Practical use case:</strong> '+safeText(use)+'</p>':'')+'</article>';
}
function slug(s){return s.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/(^-|-$)/g,'')}
init().catch(error=>{
  console.error('Adzette load error:',error);
  document.getElementById('leadTitle').textContent='Today\'s edition is temporarily unavailable.';
  document.getElementById('leadDeck').textContent='Please refresh in a moment while the daily edition finishes publishing.';
  document.getElementById('ticker').textContent='Edition refresh in progress…';
});