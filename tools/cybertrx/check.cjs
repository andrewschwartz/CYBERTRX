const fs=require('fs'),vm=require('vm'),assert=require('assert')
const html=fs.readFileSync('MadMax.html','utf8')
const controls={}
for(const [,id] of html.matchAll(/id=(\w+)/g))controls[id]={style:{}}
const canvas=new Proxy({}, {get:()=>()=>{}})
Object.assign(controls.plot,{clientWidth:380,getContext:()=>canvas})
controls.sc.value='combined';controls.h.value='2.0';controls.l.value='0.45'
controls.timeline.value=0;controls.traffic.add=function(o){this.value??=o.value};const ctx={Option:function(t,v){this.value=v},clearInterval:()=>{},document:{getElementById:id=>controls[id],querySelectorAll:()=>[controls.h,controls.l,controls.sc]},devicePixelRatio:1,window:{}}
vm.runInNewContext(html.split('<script>').slice(1).map(x=>x.split('</script>')[0]).join('\n'),ctx)
console.log(controls.result.textContent)
let count=0
for (const h of ['1.25','1.45','1.5','2.0','3.0'])for(const l of ['0.2','0.45','0.8'])for(const s of ['combined','cruise','cut-in','planner dropout','hard brake']){
 controls.sc.value=s;controls.h.value=h;controls.l.value=l;controls.sc.onchange()
 for (const v of [0,50,controls.cursor.max]){
 controls.cursor.value=v;controls.cursor.oninput()
 assert(!controls.read.textContent.includes('NaN'))
 }
 if(s==='cruise')assert.equal(controls.result.textContent,'No contact')
 count++
}
console.log(count,'combinations passed')
for(const [scenario,phase] of [['Cut-in during pass entry','Unresolved'],['Cut-in during return','Unresolved'],['Coverage lost during return','Unresolved'],['Open passing lane','Complete'],['Unknown coverage','Follow'],['Blocked ahead','Follow'],['Fast car from behind','Complete'],['Delayed return','Complete'],['No slower vehicle','Follow'],['Rear coverage lost during check','Follow']]){
 controls.traffic.value=scenario;controls.traffic.onchange()
 controls.timeline.value=controls.timeline.max;controls.timeline.oninput()
 assert(controls.phase.textContent.includes(phase))
}
console.log('Passing scenarios passed')
