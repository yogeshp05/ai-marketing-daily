const dataUrl='data.json';
const fallbackDataUrl='https://raw.githubusercontent.com/yogeshp05/ai-marketing-daily/main/data.json';

// Stories without a usable source image get an illustration drawn here from the headline: one paper
// cut-out object with print dots and a hard shadow, on a flat color. The same headline always gives
// the same drawing, so nothing has to be stored or maintained.
const sectionColors={
  'google ads':'#1c6b4c','microsoft ads':'#1d4fae','meta ads':'#4338b0','amazon ads':'#b04e12',
  'tiktok ads':'#8a2466','linkedin ads':'#0f5f96','search & seo':'#4f6f1c','analytics':'#0d6f7c',
  'ai & agents':'#5b2fb0','creative ai & design':'#a82a62','martech & automation':'#2f5878','ecommerce':'#96411f'
};
// Each scene: the headline words that call for it, and its object on a 320x180 canvas.
// Fills: b = section color, t = its tint, w = paper, k = ink, a = accent, f = second accent.
// d1 and d2 = light and heavy print dots; the rest are line styles (see styles.css).
const scenes={
  policy:[/\b(bans?|banned|bars?|barred|block\w*|polic\w*|rules?|privacy|fraud\w*|alarm|scrambled|unapproved|exclusions?|fines?|sues?|lawsuit|accus\w*|injection|safety|locks?|clause|constitution|watchdog)\b/i,
    '<path class="t" d="M124 84V62a36 36 0 0 1 72 0v22h-15V63a21 21 0 0 0-42 0v21z"/><path class="d2" d="M181 84V63a21 21 0 0 0-21-21V26a36 36 0 0 1 36 36v22z"/><rect class="b" x="106" y="80" width="108" height="78" rx="9"/><path class="d2" d="M160 80h45a9 9 0 0 1 9 9v60a9 9 0 0 1-9 9h-45z"/><rect class="t" x="106" y="80" width="108" height="14" rx="0"/><rect class="st" x="114" y="102" width="92" height="48" rx="4"/><circle class="a" cx="160" cy="118" r="11"/><path class="a" d="M155 122h10l4 22h-18z"/><circle class="k" cx="160" cy="118" r="4"/>'],
  budget:[/\b(budgets?|spend\w*|costs?|pric\w*|revenue|sales?|money|paid|pay|dollars?|roi|bidding|growth|deals?)\b/i,
    '<path class="a" d="M112 30h96v60h-96z"/><rect class="st" x="118" y="36" width="84" height="48" rx="0"/><circle class="k" cx="160" cy="58" r="13"/><path class="ln" d="M160 49v18M155 53h8a3 3 0 0 1 0 5h-6a3 3 0 0 0 0 5h9"/><rect class="b" x="86" y="62" width="148" height="94" rx="9"/><path class="d1" d="M86 118h148v29a9 9 0 0 1-9 9H95a9 9 0 0 1-9-9z"/><path class="d2" d="M190 62h35a9 9 0 0 1 9 9v76a9 9 0 0 1-9 9h-35z"/><rect class="st" x="93" y="69" width="134" height="80" rx="5"/><path class="t" d="M192 94h48v32h-48a16 16 0 0 1 0-32z"/><circle class="w" cx="199" cy="110" r="6"/>'],
  video:[/\b(videos?|tv|ctv|television|streaming|youtube|film|vizio|reels?|livestreams?)\b/i,
    '<path class="an" d="M136 18l22 26 26-30"/><rect class="b" x="84" y="42" width="152" height="104" rx="12"/><rect class="d2" x="196" y="42" width="40" height="104" rx="12"/><rect class="w" x="94" y="52" width="100" height="84" rx="14"/><rect class="k" x="98" y="56" width="92" height="76" rx="11"/><path class="a" d="M130 74l38 20-38 20z"/><circle class="t" cx="215" cy="68" r="10"/><circle class="k" cx="215" cy="68" r="3"/><circle class="t" cx="215" cy="94" r="7"/><path class="ln" d="M203 112h24M203 119h24M203 126h24"/><path class="k" d="M106 146l-8 18h9l11-18zM214 146l8 18h-9l-11-18z"/>'],
  agent:[/\b(agents?|agentic|robots?|bots?|automat\w*|autonomous|muse|symphony)\b/i,
    '<path class="k" d="M157 34V18h6v16z"/><circle class="a" cx="160" cy="15" r="7"/><rect class="t" x="108" y="32" width="104" height="76" rx="15"/><path class="d1" d="M172 32h25a15 15 0 0 1 15 15v46a15 15 0 0 1-15 15h-25z"/><rect class="b" x="96" y="56" width="12" height="28" rx="3"/><rect class="b" x="212" y="56" width="12" height="28" rx="3"/><rect class="k" x="119" y="46" width="82" height="34" rx="9"/><circle class="w" cx="140" cy="63" r="10"/><circle class="w" cx="180" cy="63" r="10"/><circle class="k" cx="142" cy="63" r="4"/><circle class="k" cx="182" cy="63" r="4"/><rect class="w" x="132" y="89" width="56" height="9" rx="2"/><path class="kn" d="M143 89v9M154 89v9M165 89v9M176 89v9"/><path class="b" d="M100 162v-22a24 24 0 0 1 24-24h72a24 24 0 0 1 24 24v22z"/><path class="d2" d="M160 116h36a24 24 0 0 1 24 24v22h-60z"/><rect class="w" x="128" y="130" width="34" height="20" rx="3"/><path class="rn" d="M134 140h6l3-6 5 11 3-5h6"/>'],
  shopping:[/\b(shop\w*|commerce|ecommerce|retail\w*|checkout|merchants?|products?|stores?|sellers?|carousels?|black friday)\b/i,
    '<path class="hd" d="M132 64V44a28 28 0 0 1 56 0v20"/><path class="b" d="M100 58h120l10 106H90z"/><path class="d2" d="M190 58h30l10 106h-46z"/><path class="d1" d="M100 58h120l1.5 14H98.500z"/><path class="st" d="M108 80h104l6 74H102z"/><path class="a" d="M150 92l30-8 20 14-8 30-30 8z"/><circle class="k" cx="188" cy="96" r="4"/><path class="kn" d="M160 108l20-6M163 118l18-5"/>'],
  data:[/\b(analytics|data|measur\w*|reports?|reporting|attribution|conversions?|insights?|kpis?|tracking|trends?|study|studies|scores?|findings|count|credit|ranks?)\b/i,
    '<path class="w" d="M98 26h116l10 10v124H98z"/><path class="t" d="M214 26v10h10z"/><rect class="b" x="130" y="18" width="60" height="16" rx="4"/><circle class="k" cx="160" cy="20" r="5"/><rect class="k" x="108" y="46" width="64" height="7" rx="0"/><path class="gr" d="M108 128h106M108 108h106M108 88h106M108 68h106"/><rect class="b" x="114" y="98" width="17" height="30" rx="0"/><rect class="d2" x="123" y="98" width="8" height="30" rx="0"/><rect class="t" x="140" y="82" width="17" height="46" rx="0"/><rect class="d2" x="149" y="82" width="8" height="46" rx="0"/><rect class="b" x="166" y="90" width="17" height="38" rx="0"/><rect class="d2" x="175" y="90" width="8" height="38" rx="0"/><rect class="t" x="192" y="66" width="17" height="62" rx="0"/><rect class="d2" x="201" y="66" width="8" height="62" rx="0"/><path class="rn" d="M118 90l28-20 26 9 32-28"/><circle class="a" cx="204" cy="51" r="5"/><rect class="t" x="108" y="138" width="86" height="5" rx="0"/><rect class="t" x="108" y="147" width="54" height="5" rx="0"/>'],
  search:[/\b(search|seo|geo|ai overviews?|rankings?|visibility|queries|crawl\w*|index\w*|websites?|bing|traffic)\b/i,
    '<path class="b" d="M176 108l14-13 48 50a10 10 0 0 1-14 14z"/><path class="d2" d="M184 101l6-6 48 50a10 10 0 0 1 0 14z"/><circle class="t" cx="142" cy="76" r="56"/><path class="d2" d="M142 20a56 56 0 0 1 0 112z"/><circle class="w" cx="142" cy="76" r="43"/><rect class="k" x="112" y="56" width="60" height="9" rx="4"/><rect class="a" x="112" y="74" width="44" height="6" rx="0"/><rect class="b" x="112" y="85" width="56" height="4" rx="0"/><rect class="b" x="112" y="94" width="38" height="4" rx="0"/><path class="ln" d="M108 62a38 38 0 0 1 22-22"/>'],
  creative:[/\b(image\w*|creatives?|design\w*|visuals?|studio|art|photos?|animat\w*|worlds?)\b/i,
    '<path class="t" d="M158 34c46 0 78 26 78 60 0 24-20 26-38 24-14-2-20 8-14 20 4 10-6 18-26 18-42 0-74-26-74-61s32-61 74-61z"/><path class="d1" d="M84 95c0 35 32 61 74 61 20 0 30-8 26-18-4-8-2-14 3-17-50 4-90-10-103-26z"/><circle class="b" cx="118" cy="76" r="12"/><circle class="a" cx="150" cy="58" r="12"/><circle class="w" cx="188" cy="62" r="12"/><circle class="k" cx="212" cy="88" r="10"/><circle class="k" cx="114" cy="112" r="12"/><circle class="f" cx="156" cy="128" r="9"/><path class="b" d="M226 14l10 7-62 86-10-7z"/><path class="d2" d="M231 17l5 4-62 86-5-4z"/><path class="w" d="M164 100l10 7c-2 12-14 18-26 16 8-4 8-16 16-23z"/>'],
  code:[/\b(apis?|sdk|mcp|developers?|integrations?|connect\w*|code|javascript|version|algorithm|open source)\b/i,
    '<rect class="t" x="92" y="22" width="136" height="102" rx="9"/><path class="d2" d="M196 22h23a9 9 0 0 1 9 9v84a9 9 0 0 1-9 9h-23z"/><rect class="w" x="103" y="33" width="114" height="72" rx="9"/><rect class="k" x="107" y="37" width="106" height="64" rx="7"/><path class="wn" d="M140 54l-15 15 15 15M180 54l15 15-15 15"/><path class="rn" d="M166 50l-12 38"/><rect class="k" x="110" y="111" width="22" height="5" rx="0"/><circle class="a" cx="206" cy="114" r="3"/><rect class="b" x="136" y="124" width="48" height="10" rx="0"/><path class="b" d="M90 134h140l12 28H78z"/><path class="d1" d="M90 134h140l12 28H78z"/><path class="ds" d="M98 141h124M94 148h132M92 155h136"/>'],
  message:[/\b(emails?|newsletters?|whatsapp|messag\w*|inbox|sms)\b/i,
    '<path class="w" d="M104 28h112v80H104z"/><rect class="k" x="116" y="40" width="56" height="8" rx="0"/><rect class="t" x="116" y="54" width="88" height="4" rx="0"/><rect class="t" x="116" y="63" width="80" height="4" rx="0"/><rect class="t" x="116" y="72" width="88" height="4" rx="0"/><rect class="a" x="186" y="34" width="20" height="16" rx="0"/><path class="b" d="M82 70l78 52 78-52v84a6 6 0 0 1-6 6H88a6 6 0 0 1-6-6z"/><path class="d2" d="M160 122l78-52v84a6 6 0 0 1-6 6h-72z"/><path class="ln" d="M84 158l58-48M236 158l-58-48"/><circle class="a" cx="160" cy="126" r="13"/><path class="kn" d="M154 126l5 5 8-10"/>'],
  chat:[/\b(chat\w*|gemini|claude|gpt\S*|openai|assistants?|copilot|ai models?|llms?|voice|prompt\w*)\b/i,
    '<path class="b" d="M84 26h112a10 10 0 0 1 10 10v58a10 10 0 0 1-10 10h-66l-24 24v-24H84a10 10 0 0 1-10-10V36a10 10 0 0 1 10-10z"/><path class="d2" d="M170 26h26a10 10 0 0 1 10 10v58a10 10 0 0 1-10 10h-26z"/><circle class="w" cx="108" cy="66" r="8"/><circle class="w" cx="140" cy="66" r="8"/><circle class="w" cx="172" cy="66" r="8"/><path class="a" d="M142 86h94a9 9 0 0 1 9 9v36a9 9 0 0 1-9 9h-8v22l-22-22h-64a9 9 0 0 1-9-9V95a9 9 0 0 1 9-9z"/><path class="d1" d="M142 86h94a9 9 0 0 1 9 9v10H133V95a9 9 0 0 1 9-9z"/><rect class="k" x="148" y="102" width="74" height="6" rx="0"/><rect class="k" x="148" y="115" width="52" height="6" rx="0"/>'],
  people:[/\b(creators?|brands?|audiences?|people|customers?|influencers?|b2b|agenc\w*|buyers?|users?|teens|consumers?|community)\b/i,
    '<circle class="t" cx="108" cy="74" r="21"/><path class="t" d="M70 160c0-40 14-58 38-58s38 18 38 58z"/><path class="d1" d="M108 102c24 0 38 18 38 58h-38zM108 53a21 21 0 0 1 0 42z"/><circle class="t" cx="212" cy="74" r="21"/><path class="t" d="M174 160c0-40 14-58 38-58s38 18 38 58z"/><path class="d2" d="M212 102c24 0 38 18 38 58h-38zM212 53a21 21 0 0 1 0 42z"/><circle class="b" cx="160" cy="54" r="27"/><path class="b" d="M112 162c0-54 18-74 48-74s48 20 48 74z"/><path class="d2" d="M160 88c30 0 48 20 48 74h-48zM160 27a27 27 0 0 1 0 54z"/><path class="a" d="M152 90h16l-3 12 6 36-11 12-11-12 6-36z"/>'],
  billboard:[/\b(ads?|advertis\w*|campaigns?|sponsored|marketing|marketers?|media|promot\w*)\b/i,
    '<path class="t" d="M84 70h34v44H84a12 12 0 0 1-12-12V82a12 12 0 0 1 12-12z"/><path class="d1" d="M72 94h46v20H84a12 12 0 0 1-12-12z"/><path class="k" d="M96 112h22l12 44a5 5 0 0 1-5 6h-14a5 5 0 0 1-5-4z"/><path class="b" d="M118 70l84-44v132l-84-44z"/><path class="d2" d="M118 92h84v66l-84-44z"/><path class="ln" d="M118 74l84-44M118 110l84 44"/><ellipse class="w" cx="202" cy="92" rx="17" ry="66"/><ellipse class="k" cx="203" cy="92" rx="11" ry="55"/><ellipse class="a" cx="201" cy="92" rx="6" ry="16"/><path class="an" d="M230 60l22-14M234 92h26M230 124l22 14"/>'],
  news:[/$^/,
    '<path class="w" d="M92 26h118v136H104a12 12 0 0 1-12-12z"/><path class="t" d="M210 50h26v98a13 13 0 0 1-26 0z"/><path class="d2" d="M210 50h26v98a13 13 0 0 1-26 0z"/><rect class="k" x="104" y="38" width="94" height="17" rx="0"/><path class="ds" d="M112 46.500h78"/><rect class="b" x="104" y="63" width="50" height="42" rx="0"/><path class="w" d="M104 105l18-26 14 14 8-8 10 20z"/><circle class="a" cx="143" cy="74" r="5"/><path class="gk" d="M162 66h36M162 75h36M162 84h30M162 93h36M162 102h28M104 116h94M104 125h94M104 134h80M104 143h94M104 152h60"/>']
};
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
  const art=scenes[pickScene(String(title||''),used)][1];
  // Backgrounds rotate through a section, so that neighbors differ.
  const ground=(hash(section)+used.size)%4;
  const tilt=[-6,-3,3,6][(h>>>7)%4];
  return '<div class="cover ground'+ground+'" style="--cover:'+color+'" aria-hidden="true"'+(hidden?' hidden':'')+'>'+
    '<svg viewBox="0 0 320 180" preserveAspectRatio="xMidYMid slice"><g transform="rotate('+tilt+' 160 92)">'+art+'</g></svg>'+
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
  return '<article class="story">'+storyArt(s,used)+'<div class="meta">'+safeText(status?status+' · ':'')+safeText(s.source||'Adzette')+' · '+safeText(s.when||'')+'</div><h4><a href="'+(s.url||'#')+'" target="_blank" rel="noopener">'+safeText(s.title||'Untitled story')+'</a></h4><p>'+(body?safeText(body):'Only the headline was available to us. <a class="read-more" href="'+safeText(s.url||'#')+'" target="_blank" rel="noopener">Read the story at '+safeText(s.source||'the source')+' →</a>')+'</p>'+(why?'<p><strong>Why it matters:</strong> '+safeText(why)+'</p>':'')+(use?'<p><strong>Practical use case:</strong> '+safeText(use)+'</p>':'')+'</article>';
}
function slug(s){return s.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/(^-|-$)/g,'')}
init().catch(error=>{
  console.error('Adzette load error:',error);
  document.getElementById('leadTitle').textContent='Today\'s edition is temporarily unavailable.';
  document.getElementById('leadDeck').textContent='Please refresh in a moment while the daily edition finishes publishing.';
  document.getElementById('ticker').textContent='Edition refresh in progress…';
});