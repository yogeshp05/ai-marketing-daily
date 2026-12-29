// "Last 30 Days" tab: every platform's recent updates, each linked to its source.
// Uses safeText() from app.js.
const archiveUrl='archive.json';
const MONTH_HASH='#last-30-days';
const MONTH_PREVIEW=5;
const monthState={items:null,platform:'',query:'',official:false};
const byId=id=>document.getElementById(id);
const monthDate=iso=>new Date(iso+'T00:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});

async function loadMonth(){
  try{
    const r=await fetch(archiveUrl+'?v='+Date.now(),{cache:'no-store'});
    if(!r.ok) throw new Error('archive.json returned '+r.status);
    const d=await r.json();
    const cutoff=new Date(Date.now()-d.window_days*864e5).toISOString().slice(0,10);
    monthState.items=d.items.filter(i=>i.date>=cutoff&&/^https?:\/\//.test(i.url));
    byId('monthControls').hidden=false;
    renderMonth();
  }catch(error){
    console.error('Last 30 Days load error:',error);
    byId('monthIntro').textContent='The 30-day archive could not be loaded. Please refresh in a moment.';
  }
}
const monthRow=i=>'<li><time datetime="'+safeText(i.date)+'">'+monthDate(i.date)+'</time><div><a class="month-title" href="'+safeText(i.url)+'" target="_blank" rel="noopener">'+safeText(i.title)+'</a><div class="month-source">Source: <a href="'+safeText(i.url)+'" target="_blank" rel="noopener">'+safeText(i.source)+' ↗</a>'+(i.official?' <span class="official">Official</span>':'')+'</div></div></li>';

function renderMonth(){
  const s=monthState;
  const platforms=[...new Set(s.items.map(i=>i.platform))];
  const q=s.query.trim().toLowerCase();
  const matches=s.items.filter(i=>(!s.official||i.official)&&(!q||(i.title+' '+i.source).toLowerCase().includes(q)));
  const count=p=>matches.filter(i=>!p||i.platform===p).length;
  byId('monthChips').innerHTML=['',...platforms].map(p=>'<button type="button" data-platform="'+safeText(p)+'" aria-pressed="'+(p===s.platform)+'">'+safeText(p||'All platforms')+' <span>'+count(p)+'</span></button>').join('');
  const dates=s.items.map(i=>i.date).sort();
  byId('monthIntro').textContent=dates.length?s.items.length+' updates across '+platforms.length+' platforms and topics, '+monthDate(dates[0])+' to '+monthDate(dates[dates.length-1])+'. Every headline links to its source.':'No updates have been archived yet.';
  const shown=platforms.filter(p=>(!s.platform||p===s.platform)&&count(p));
  byId('monthList').innerHTML=shown.map(p=>{
    const all=matches.filter(i=>i.platform===p);
    const rows=s.platform?all:all.slice(0,MONTH_PREVIEW);
    return '<section class="month-group"><h3>'+safeText(p)+'</h3><ul>'+rows.map(monthRow).join('')+'</ul>'+(rows.length<all.length?'<button type="button" class="month-more" data-platform="'+safeText(p)+'">Show all '+all.length+' '+safeText(p)+' updates</button>':'')+'</section>';
  }).join('')||'<p>No updates match these filters.</p>';
}
function showView(){
  const month=location.hash===MONTH_HASH;
  byId('todayView').hidden=month;
  byId('nav').hidden=month;
  byId('monthView').hidden=!month;
  byId('tabToday').setAttribute('aria-current',month?'false':'page');
  byId('tabMonth').setAttribute('aria-current',month?'page':'false');
  if(month&&!monthState.items) loadMonth();
}
byId('monthView').addEventListener('click',e=>{
  const button=e.target.closest('button[data-platform]');
  if(!button) return;
  monthState.platform=button.dataset.platform;
  renderMonth();
  // Rendering replaces the clicked button, so restore keyboard focus to the active chip.
  const chip=byId('monthChips').querySelector('[aria-pressed="true"]');
  chip.focus({preventScroll:true});
  if(button.classList.contains('month-more')) byId('monthView').scrollIntoView();
});
byId('monthSearch').addEventListener('input',e=>{monthState.query=e.target.value;renderMonth();});
byId('monthOfficial').addEventListener('change',e=>{monthState.official=e.target.checked;renderMonth();});
window.addEventListener('hashchange',showView);
showView();
