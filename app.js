const dataUrl='data.json';
const fallbackDataUrl='https://raw.githubusercontent.com/yogeshp05/ai-marketing-daily/main/data.json';

// Stories without a usable source image get an illustration drawn here from the headline.
// The same headline always gives the same drawing, so nothing has to be stored or maintained.
const sectionColors={
  'google ads':'#2f5d50','microsoft ads':'#2b5572','meta ads':'#8a3b2e','amazon ads':'#7a5420',
  'tiktok ads':'#6b3350','linkedin ads':'#34507d','search & seo':'#4f5a2c','analytics':'#2c5f66',
  'ai & agents':'#514379','creative ai & design':'#7d3f5f','martech & automation':'#4a5560','ecommerce':'#6d4a35'
};
const accents=['#e2a93f','#e07a5f','#8fc1b5','#e9c9a1'];
// Each scene: the headline words that call for it, and its drawing on a 320x180 canvas.
// Classes: p = paper, a = accent, d = dark, l = outline.
const scenes={
  policy:[/\b(bans?|banned|bars?|barred|block\w*|polic\w*|rules?|privacy|fraud\w*|alarm|scrambled|unapproved|exclusions?|fines?|sues?|lawsuit|accus\w*|injection|safety|locks?|clause|constitution|watchdog)\b/i,
    '<path class="p" d="M160 28l52 18v40c0 34-22 56-52 68-30-12-52-34-52-68V46z"/><path class="a" d="M160 42l39 14v31c0 26-16 43-39 53z"/><path class="l" d="M138 90l16 17 30-34" style="stroke:#1f1d1a;stroke-width:8"/>'],
  budget:[/\b(budgets?|spend\w*|costs?|pric\w*|revenue|sales?|money|paid|pay|dollars?|roi|bidding|growth|deals?)\b/i,
    '<g class="p"><rect x="86" y="118" width="60" height="14" rx="7"/><rect x="90" y="100" width="60" height="14" rx="7"/><rect x="84" y="82" width="60" height="14" rx="7"/></g><g class="a"><rect x="160" y="118" width="60" height="14" rx="7"/><rect x="164" y="100" width="60" height="14" rx="7"/><rect x="160" y="82" width="60" height="14" rx="7"/><rect x="163" y="64" width="60" height="14" rx="7"/><rect x="159" y="46" width="60" height="14" rx="7"/></g><path class="l" d="M92 66l28-26m0 0h-18m18 0v18"/>'],
  video:[/\b(videos?|tv|ctv|television|streaming|youtube|film|vizio|reels?|livestreams?)\b/i,
    '<path class="l" d="M140 22l20 20 22-24"/><rect class="p" x="92" y="42" width="136" height="88" rx="8"/><rect class="d" x="102" y="52" width="116" height="68" rx="3"/><path class="a" d="M147 66l34 20-34 20z"/><path class="l" d="M124 130l-10 16M196 130l10 16"/>'],
  agent:[/\b(agents?|agentic|robots?|bots?|automat\w*|autonomous|muse|symphony)\b/i,
    '<path class="l" d="M160 46V28"/><circle class="a" cx="160" cy="25" r="7"/><rect class="p" x="112" y="46" width="96" height="70" rx="16"/><circle class="d" cx="141" cy="78" r="9"/><circle class="d" cx="179" cy="78" r="9"/><circle class="a" cx="143" cy="76" r="3"/><circle class="a" cx="181" cy="76" r="3"/><rect class="d" x="143" y="97" width="34" height="6" rx="3"/><rect class="a" x="98" y="68" width="10" height="28" rx="5"/><rect class="a" x="212" y="68" width="10" height="28" rx="5"/><path class="p" d="M122 150c0-18 14-26 38-26s38 8 38 26z"/>'],
  shopping:[/\b(shop\w*|commerce|ecommerce|retail\w*|checkout|merchants?|products?|stores?|sellers?|carousels?|black friday)\b/i,
    '<path class="p" d="M96 62h128v84H96z"/><path class="a" d="M88 38h144l10 28H78z"/><path class="p" d="M110 38h24l-4 28h-26zM160 38h24l6 28h-30z"/><rect class="d" x="110" y="84" width="46" height="34"/><rect class="d" x="172" y="84" width="34" height="62"/><circle class="a" cx="199" cy="116" r="3"/>'],
  data:[/\b(analytics|data|measur\w*|reports?|reporting|attribution|conversions?|insights?|kpis?|tracking|trends?|study|studies|scores?|findings|count|credit|ranks?)\b/i,
    '<path class="l" d="M88 146h146"/><rect class="p" x="98" y="104" width="22" height="42"/><rect class="a" x="130" y="82" width="22" height="64"/><rect class="p" x="162" y="92" width="22" height="54"/><rect class="a" x="194" y="56" width="22" height="90"/><path class="l" d="M104 82l36-28 34 14 38-36"/><circle class="p" cx="212" cy="32" r="6"/>'],
  search:[/\b(search|seo|geo|ai overviews?|rankings?|visibility|queries|crawl\w*|index\w*|websites?|bing|traffic)\b/i,
    '<rect class="p" x="82" y="34" width="140" height="104" rx="5"/><rect class="d" x="94" y="46" width="116" height="14" rx="7"/><rect class="a" x="94" y="72" width="70" height="7"/><rect class="d" x="94" y="86" width="96" height="4"/><rect class="d" x="94" y="95" width="80" height="4"/><rect class="a" x="94" y="110" width="56" height="7"/><rect class="d" x="94" y="123" width="70" height="4"/><circle class="a" cx="206" cy="104" r="24"/><circle class="p" cx="206" cy="104" r="16"/><path class="l" d="M223 122l20 22" stroke-width="9"/>'],
  creative:[/\b(image\w*|creatives?|design\w*|visuals?|studio|art|photos?|animat\w*|worlds?)\b/i,
    '<rect class="p" x="94" y="34" width="118" height="106" rx="3"/><rect class="d" x="104" y="44" width="98" height="78"/><circle class="a" cx="178" cy="66" r="11"/><path class="p" d="M104 122l32-44 22 28 14-16 30 32z"/><path class="a" d="M236 34l12 8-46 72-14 8 2-16z"/>'],
  code:[/\b(apis?|sdk|mcp|developers?|integrations?|connect\w*|code|javascript|version|algorithm|open source)\b/i,
    '<rect class="p" x="84" y="36" width="152" height="108" rx="7"/><path class="d" d="M84 58h152v79a7 7 0 0 1-7 7H91a7 7 0 0 1-7-7z"/><circle class="a" cx="97" cy="47" r="4"/><circle class="d" cx="110" cy="47" r="4"/><circle class="d" cx="123" cy="47" r="4"/><path class="l" d="M130 82l-20 19 20 19M190 82l20 19-20 19M170 76l-20 50"/>'],
  message:[/\b(emails?|newsletters?|whatsapp|messag\w*|inbox|sms)\b/i,
    '<rect class="p" x="92" y="48" width="136" height="88" rx="5"/><path class="a" d="M92 52l68 50 68-50v-1a4 4 0 0 0-4-3H96a4 4 0 0 0-4 3z"/><path class="l" d="M98 130l40-38M222 130l-40-38" style="stroke:var(--cover)"/>'],
  chat:[/\b(chat\w*|gemini|claude|gpt\S*|openai|assistants?|copilot|ai models?|llms?|voice|prompt\w*)\b/i,
    '<path class="p" d="M84 36h108a8 8 0 0 1 8 8v50a8 8 0 0 1-8 8h-70l-22 20v-20H84a8 8 0 0 1-8-8V44a8 8 0 0 1 8-8z"/><path class="a" d="M150 84h86a8 8 0 0 1 8 8v36a8 8 0 0 1-8 8h-6v18l-20-18h-60a8 8 0 0 1-8-8V92a8 8 0 0 1 8-8z"/><path class="d" d="M118 46l5 14 14 5-14 5-5 14-5-14-14-5 14-5z"/><circle class="d" cx="174" cy="110" r="5"/><circle class="d" cx="193" cy="110" r="5"/><circle class="d" cx="212" cy="110" r="5"/>'],
  people:[/\b(creators?|brands?|audiences?|people|customers?|influencers?|b2b|agenc\w*|buyers?|users?|teens|consumers?|community)\b/i,
    '<circle class="p" cx="112" cy="76" r="17"/><path class="p" d="M80 144c0-28 12-42 32-42s32 14 32 42z"/><circle class="p" cx="208" cy="76" r="17"/><path class="p" d="M176 144c0-28 12-42 32-42s32 14 32 42z"/><circle class="a" cx="160" cy="60" r="22"/><path class="a" d="M118 144c0-36 16-54 42-54s42 18 42 54z"/>'],
  billboard:[/\b(ads?|advertis\w*|campaigns?|sponsored|marketing|marketers?|media|promot\w*)\b/i,
    '<path class="l" d="M124 112v36M196 112v36"/><rect class="p" x="82" y="36" width="156" height="80" rx="3"/><rect class="d" x="90" y="44" width="140" height="64"/><path class="a" d="M112 68v16h10l28 14V54l-28 14z"/><path class="l" d="M162 64c7 7 7 17 0 24M174 56c12 12 12 28 0 40"/><path class="p" d="M196 62h24v6h-24zM200 74h20v6h-20zM196 86h24v6h-24z"/>'],
  news:[/$^/,
    '<path class="p" d="M88 38h120v108H100a12 12 0 0 1-12-12z"/><path class="a" d="M208 62h24v72a12 12 0 0 1-24 0z"/><rect class="d" x="100" y="50" width="96" height="14"/><rect class="d" x="100" y="74" width="42" height="34"/><path class="d" d="M152 74h44v5h-44zM152 86h44v5h-44zM152 98h44v5h-44zM100 118h96v5h-96zM100 130h70v5h-70z"/>']
};
const backdrops=[
  '<circle class="s" cx="160" cy="92" r="78"/>',
  '<path class="s" d="M160 92L-40 20V-30L30-60zM160 92L90-60h90zM160 92L250-60l90 40zM160 92L380 40v90zM160 92l200 110H240zM160 92l20 130H70zM160 92L10 220-60 130z"/>',
  '<path class="s" d="M-20 110q60-40 120 0t120 0 120 0v90H-20z"/>',
  '<path class="s" d="M0 0h110L20 180H0zM190 0h60l-90 180h-60zM330 0h20v180H240z"/>'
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
  const scene=scenes[pickScene(String(title||''),used)][1];
  return '<div class="cover" style="--cover:'+color+';--accent-art:'+accents[h%4]+'" aria-hidden="true"'+(hidden?' hidden':'')+'>'+
    '<svg viewBox="0 0 320 180" preserveAspectRatio="xMidYMid slice">'+backdrops[(h>>>4)%4]+scene+'</svg>'+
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