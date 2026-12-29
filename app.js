const dataUrl='data.json';
const fallbackDataUrl='https://raw.githubusercontent.com/yogeshp05/ai-marketing-daily/main/data.json';

// Covers for stories without a usable source image. They are HTML, not pictures, so text is never cropped.
const coverStyles={
  'google ads':['#2f5d50','<path d="M4 10v4h3l8 4V6l-8 4H4zM18 9a4 4 0 0 1 0 6M7 14l1.500 5h2.500L9.700 15"/>'],
  'microsoft ads':['#2b5572','<rect x="3" y="4" width="18" height="12"/><path d="M12 16v4M8 20h8M7 12l3-3 2 2 4-4"/>'],
  'meta ads':['#8a3b2e','<path d="M3 4h13v9H9l-4 3v-3H3zM19 9h2v8h-2v3l-4-3H9"/>'],
  'amazon ads':['#7a5420','<path d="M3 8l9-4 9 4v9l-9 4-9-4zM3 8l9 4 9-4M12 12v9"/>'],
  'tiktok ads':['#6b3350','<rect x="6" y="2" width="12" height="20" rx="2"/><path d="M10.500 9v6l4.500-3z"/>'],
  'linkedin ads':['#34507d','<rect x="3" y="7" width="18" height="13"/><path d="M9 7V4h6v3M3 13h18M12 12v2"/>'],
  'search & seo':['#4f5a2c','<circle cx="10" cy="10" r="6"/><path d="M14.500 14.500L21 21"/>'],
  'analytics':['#2c5f66','<path d="M3 21h18M6 21v-7M11 21V9M16 21v-9M21 21V4"/>'],
  'ai & agents':['#514379','<path d="M11 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2zM19 16v5M16.500 18.500h5"/>'],
  'creative ai & design':['#7d3f5f','<path d="M4 20l1-5L16 4l4 4L9 19zM13.500 6.500l4 4"/>'],
  'martech & automation':['#4a5560','<circle cx="5" cy="12" r="2.500"/><circle cx="18" cy="5.500" r="2.500"/><circle cx="18" cy="18.500" r="2.500"/><path d="M7.300 11l8.400-4.300M7.300 13l8.400 4.300"/>'],
  'ecommerce':['#6d4a35','<path d="M2 4h3l3 11h10l3-8H6"/><circle cx="9" cy="19" r="1.500"/><circle cx="17" cy="19" r="1.500"/>']
};
const defaultCover=['#3f3b35','<path d="M3 4h14v16H5a2 2 0 0 1-2-2zM17 9h4v9a2 2 0 0 1-4 0M6 8h8M6 12h8M6 16h5"/>'];
const cover=(section,source,hidden=false)=>{
  const [color,icon]=coverStyles[String(section||'').toLowerCase()]||defaultCover;
  return '<div class="cover" style="--cover:'+color+'" aria-hidden="true"'+(hidden?' hidden':'')+'>'+
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round" stroke-linecap="round">'+icon+'</svg>'+
    '<span class="cover-name">'+safeText(section||'AI Marketing')+'</span>'+
    '<span class="cover-source">'+safeText(source||'Adzette')+'</span></div>';
};
// A source image that fails to load is swapped for the cover that follows it.
const storyArt=(src,alt,section,source)=>(src?'<img class="story-image" src="'+safeText(src)+'" alt="'+safeText(alt)+'" loading="lazy" onerror="this.hidden=true;this.nextElementSibling.hidden=false">':'')+cover(section,source,!!src);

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
      leadImage.insertAdjacentHTML('afterend',cover('Lead Story',d.lead.source));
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
  document.getElementById('sections').innerHTML=d.sections.map(s=>{const platform=sectionPlatform(s);return '<section class="section" id="'+slug(s.name)+'"><h3 class="section-heading">'+(platform?'<img class="platform-logo" src="'+platform.logo+'" alt="'+safeText(platform.name)+' logo" loading="lazy" onerror="this.hidden=true">':'')+'<span>'+safeText(s.name)+'</span></h3><div class="grid">'+((s.stories||[]).map(st=>story({...st,section:s.name})).join('')||'<p class="no-news">No relevant update found in the last 30 days.</p>')+'</div></section>'}).join('')+summarySection(d.summary);
}
function sectionPlatform(s){const n=String(s.name||'').toLowerCase();const all=(s.stories||[]).map(x=>[x.title,x.tool,x.source].join(' ')).join(' ').toLowerCase();const platforms=[{match:/google ads|google marketing|google.*api/,name:'Google Ads',logo:'https://cdn.simpleicons.org/googleads'},{match:/microsoft ads|microsoft advertising/,name:'Microsoft Advertising',logo:'https://cdn.simpleicons.org/microsoftadvertising'},{match:/meta ads|facebook|instagram|meta/,name:'Meta',logo:'https://cdn.simpleicons.org/meta'},{match:/amazon ads|amazon advertising/,name:'Amazon Ads',logo:'https://cdn.simpleicons.org/amazon'},{match:/tiktok/,name:'TikTok',logo:'https://cdn.simpleicons.org/tiktok'},{match:/linkedin/,name:'LinkedIn',logo:'https://cdn.simpleicons.org/linkedin'},{match:/shopify|ecommerce|commerce/,name:'Shopify',logo:'https://cdn.simpleicons.org/shopify'},{match:/seo|search/,name:'Google Search',logo:'https://cdn.simpleicons.org/googlesearch'},{match:/analytics|attribution/,name:'Google Analytics',logo:'https://cdn.simpleicons.org/googleanalytics'},{match:/martech|automation|agent|ai model|ai & agents/,name:'OpenAI',logo:'https://cdn.simpleicons.org/openai'}];let found=platforms.find(p=>p.match.test(n));if(!found)found=platforms.find(p=>p.match.test(all));return found||null;}
function safeText(v){ return String(v??'').replace(/[&<>"']/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m])); }
function summarySection(s){ if(!s||!(s.topics||[]).length) return ''; return '<section class="section summary-section" id="what-s-actually-new"><h3>'+safeText(s.title)+'</h3><p class="summary-intro">'+safeText(s.intro)+'</p>'+(s.topics||[]).map(t=>'<article class="story summary-topic"><div class="meta">'+safeText(t.status)+'</div><h4>'+safeText(t.topic)+'</h4><p><strong>Common context:</strong> '+safeText(t.common_context)+'</p><ul>'+(t.unique_points||[]).map(p=>{const item=typeof p==='string'?p:p.point||''; const source=typeof p==='object'&&p.source?p.source:''; const when=typeof p==='object'&&p.when?p.when:''; const url=typeof p==='object'&&p.url?p.url:''; return '<li>'+((source||when)?'<strong>'+safeText([source,when].filter(Boolean).join(' · '))+':</strong> ':'')+safeText(item)+(url?' <a href="'+url+'" target="_blank" rel="noopener">Source</a>':'')+'</li>';}).join('')+'</ul><p><strong>Bottom line:</strong> '+safeText(t.bottom_line)+'</p></article>').join('')+'</section>'; }
function story(s){
  const body=s.summary||s.what||'';
  const why=s.why||'';
  const use=s.use_case||'';
  const status=s.status||'';
  return '<article class="story">'+storyArt(s.image,s.title,s.section,s.source)+'<div class="meta">'+safeText(status?status+' · ':'')+safeText(s.source||'Adzette')+' · '+safeText(s.when||'')+'</div><h4><a href="'+(s.url||'#')+'" target="_blank" rel="noopener">'+safeText(s.title||'Untitled story')+'</a></h4><p><strong>What happened:</strong> '+safeText(body)+'</p>'+(why?'<p><strong>Why it matters:</strong> '+safeText(why)+'</p>':'')+(use?'<p><strong>Practical use case:</strong> '+safeText(use)+'</p>':'')+'</article>';
}
function slug(s){return s.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/(^-|-$)/g,'')}
init().catch(error=>{
  console.error('Adzette load error:',error);
  document.getElementById('leadTitle').textContent='Today\'s edition is temporarily unavailable.';
  document.getElementById('leadDeck').textContent='Please refresh in a moment while the daily edition finishes publishing.';
  document.getElementById('ticker').textContent='Edition refresh in progress…';
});