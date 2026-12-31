// Check the standalone page without network access or third-party dependencies.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const html = fs.readFileSync('demo.html', 'utf8');
const source = html.split('<script>')[1].split('</script>')[0];
new vm.Script(source);
const logic = source.split('function button(')[0];
const {data, counts, steps, diagnosis, search} = vm.runInNewContext(logic + `
({data, counts, steps, diagnosis, search: q=>{
 const query=norm(q);
 let best=0, id=null;
 for(const g of data) {
  const rating=score(g,query);
  if(rating>best) {best=rating;id=g.id}
 }
 return id
}})`, Object.create(null), {timeout: 2000});
assert.equal(data.length, 1000);
assert.deepEqual({...counts}, {linux:60, development:40, operations:65, engineering:70, studio:65, sysadmin:240, devlab:240, creator:220});
assert.equal(steps.length, 7);
assert.equal(steps[1].hits, 2);
assert.equal(steps[5].blocked, true);
assert.equal(steps[6].blocked, false);
assert.ok(diagnosis.error.includes('ENOSPC'));
assert.deepEqual(Array.from(diagnosis.cases, c => c.status), ['hypothesis','supported','supported','conflict']);
assert.deepEqual(Array.from(diagnosis.cases, c => c.id), ['disk-space','disk-space','inodes','disk-space']);
for(const c of diagnosis.cases) {
 assert.ok(data.some(g => g.id === c.id));
 assert.ok(c.tr && c.en && c.tr !== c.en);
}
assert.equal(diagnosis.cases[2].facts.inodes_free, 0);
let aliases = 0, examples = 0;
for(const [pack,total] of Object.entries(counts)) {
 const prompts = JSON.parse(fs.readFileSync('tests/'+pack+'_examples.json','utf8'));
 assert.equal(Object.keys(prompts).length, total);
 for (const g of data.filter(g => g.pack === pack)) {
  for(const q of g.terms) {
   assert.equal(search(q), g.id, q);
   aliases++;
  }
  assert.equal(search(prompts[g.id]), g.id, prompts[g.id]);
  examples++;
 }
}
assert.equal(search('xyzxyzabc'), null);
for(const {id,query:q} of JSON.parse(fs.readFileSync('tests/search_regressions.json','utf8'))) {
 assert.equal(search(q),id,q);
}
console.log({aliases, examples, packs:Object.keys(counts).length, diagnoses:diagnosis.cases.length});

// Exercise the page's interaction handlers with a small DOM double.
// These checks cover state, not layout or rendering.
class Control {
 constructor(markup='') {
  this.value = '';
  this.children = [];
  this.dataset = {};
  this.attributes = Object.fromEntries(Array.from(markup.matchAll(/([\w-]+)="([^"]*)"/g), m => [m[1],m[2]]));
  this.hidden = markup.includes(' hidden');
 }
 setAttribute(key,value){ this.attributes[key]=value }
 getAttribute(key){ return this.attributes[key] }
 replaceChildren(...children){ this.children=children }
 append(el){ this.children.push(el) }
 prepend(el){ this.children.unshift(el) }
 querySelector(selector){
  assert.equal(selector, '[aria-pressed=true]');
  return this.children.find(child => child.attributes['aria-pressed']==='true')
 }
 focus(){}
 scrollIntoView(){}
}
const nodes = Object.fromEntries(Array.from(html.split('<script>')[0].matchAll(/<[^>]*\bid="([^"]+)"[^>]*>/g),
  m => [m[1],new Control(m[0])]));
nodes.list.parentElement = new Control();
const document = {documentElement:{},getElementById:id=>nodes[id],createElement:()=>new Control()};
vm.runInNewContext(source,{document},{timeout:2000});
assert.equal(nodes.tabs.children.length,9);
assert.equal(nodes.list.children.length,1000);
for (const tab of nodes.tabs.children){
 tab.onclick();
 assert.equal(nodes.list.children.length, counts[tab.dataset.pack] || 1000);
 assert.equal(tab.getAttribute('aria-pressed'),'true');
}
nodes.tabs.children.find(b=>b.dataset.pack==='studio').onclick();
nodes.query.value='Godot FPS düşüyor';
nodes.query.oninput();
assert.match(nodes.category.textContent,/godot-frame/);
nodes.walk.onclick();
assert.equal(nodes.demoBody.hidden,false);
nodes.next.onclick();
assert.equal(nodes.stepCount.textContent,'2 / 7');
nodes.diagnosis.onclick();
assert.equal(nodes.demoBody.hidden,true);
assert.equal(nodes.diagnosisBody.hidden,false);
for(let i=0;i<4;i++){
 nodes.cases.children[i].onclick();
 assert.equal(nodes.caseExplanation.textContent,diagnosis.cases[i].tr);
}
nodes.cases.children[2].onclick();
nodes.lang.onclick();
assert.equal(nodes.caseExplanation.textContent,diagnosis.cases[2].en);
nodes.openGuide.onclick();
assert.equal(nodes.diagnosisBody.hidden,true);
assert.match(nodes.category.textContent,/inodes/);
assert.equal(nodes.title.textContent,data.find(g=>g.id==='inodes').title_en);
nodes.reset.onclick();
assert.equal(nodes.list.children.length,1000);
console.log('Guide filters, project tour, evidence selector and language toggle passed.');

// Compare the top three slots with the CLI snapshot for the published TR sample.
const rankings = vm.runInNewContext(logic + ' (q => data.map(g=>[g.id,score(g,norm(q))]).filter(x=>x[1]>0).sort((a,b)=>b[1]-a[1]).slice(0,3).map(x=>x[0]))', Object.create(null), {timeout: 3000});
const turkishQuestions = JSON.parse(fs.readFileSync('benchmarks/search-tr.json', 'utf8'));
for (const sample of turkishQuestions) {
  assert.deepEqual(Array.from(rankings(sample.query)), sample.release_050, sample.query);
}
console.log('Turkish sample · HTML matches all ' + turkishQuestions.length + ' recorded CLI rankings.');
