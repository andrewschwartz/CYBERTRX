<section style="margin:22px 0 36px">
<div class=flex><label>Passing scenario<select id=traffic></select></label><button id=play style="border:none;border-radius:5px;background:#d6ff39;padding:14px 26px;font-weight:bold;margin-top:20px;cursor:pointer">Play 2×</button></div>
<p id=phase style="min-height:2.6em;margin-bottom:0"></p>
<svg viewBox="0 0 720 164" width="100%" role="img" aria-label="Simulated overhead view. Travel is toward the right. The TRX is lime.">
<rect width="720" height="164" rx="8" fill="#232b2d"/>
<path d="M0 23H720 M0 141H720" stroke="#95a4a6" stroke-width="2"/>
<path d="M0 82H720" stroke="#95a4a6" stroke-width="2" stroke-dasharray="22 16"/>
<g font-family="monospace" fill="#bccacb" font-size="13"><text x="10" y="16">PASSING LANE →</text><text x="10" y="157">TRAVEL LANE →</text><text x="590" y="157">SCHEMATIC</text></g>
<g id=cars></g></svg>
<input type=range min=0 max=400 value=0 id=timeline aria-label="Passing time">
<div id=trafficInfo style="font:14px monospace;color:#d6ff39"></div>
<p>Scripted traffic only. The TRX waits for a slower lead and a clear left lane, passes at up to 60 mph, then checks the return gap. Unknown coverage blocks a pass. A failed mid-move check ends the trace at the unresolved conflict. Vehicle sizes are exaggerated.</p></section>
<header>Longitudinal stress tests</header>
<script>
(()=>{
const traces=PASS_DATA, by=id=>document.getElementById(id), menu=by('traffic'),scrub=by('timeline'),btn=by('play');
for(const key of Object.keys(traces))menu.add(new Option(key,key));
let timer;
function paint(){
scrub.max=traces[menu.value].length-1;
const [t,phase,why,y,v,cars]=traces[menu.value][+scrub.value];
by('phase').textContent=t.toFixed(1)+' s   /   '+phase+(why?'  ·  '+why:'');
by('trafficInfo').textContent='TRX '+(v*2.23694).toFixed(1)+' mph   /   Lead '+Math.abs(cars[0][1]).toFixed(1)+' m '+(cars[0][1]>=0?'ahead':'behind');
by('cars').innerHTML=[...cars,['TRX',0,y]].map(([k,d,l])=>{
const x=300+2.1*d, color=k==='TRX'?'#d6ff39':'#70c8ff';
return '<g transform="translate('+x+' '+(112-60*l)+')"><rect x="-18" y="-9" width="36" height="18" rx="5" fill="'+color+'"/><path d="M-6 -7H8L11 0L8 7H-6Z" fill="#16212a"/><text fill="'+color+'" font-size="12" font-family="monospace" text-anchor="middle" y="-13">'+k+'</text></g>'}).join('')
}
function pause(){clearInterval(timer);timer=null;btn.textContent='Play 2×'}
btn.onclick=()=>{if(timer)return pause();if(+scrub.value>=+scrub.max)scrub.value=0;btn.textContent='Pause';timer=setInterval(()=>{scrub.value=+scrub.value+1;paint();if(+scrub.value>=+scrub.max)pause()},50)};
scrub.oninput=()=>{pause();paint()};menu.onchange=()=>{pause();scrub.value=0;paint()};paint()
})();
</script>
