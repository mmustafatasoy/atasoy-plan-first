// Offline regression checks for the token dashboard. No browser or npm packages required.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { TextDecoder } = require('node:util');

const root = path.join(__dirname, '..');
const read = file => fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n');
const template = read(path.join(root, 'planfirst/dashboard.html'));
const csv = read(path.join(root, 'examples/usage-demo.csv'));
assert.ok(process.argv.length <= 3, 'Usage: node tools/check_dashboard.cjs [demo-dashboard.html]');
const demo = process.argv[2] && read(process.argv[2]);

// Independently calculated from the fixture. Compare by model and task, not file order.
const expected = [
  ['Demo-A', 'Android', 2, 0, 2, 10800, 5400, 5400, 2, 11400, 5700, 5700, -5.56],
  ['Demo-A', 'Python', 3, 0, 3, 18300, 6200, 6100, 3, 13100, 4400, 4366.67, 29.03],
  ['Demo-B', 'Godot', 3, 1, 3, 10920, 3620, 3640, 2, 10030, 3580, 5015, 1.10],
];
function summary(groups) {
  return Array.from(groups, g => {
    const numbers = mode => [mode.wins, mode.total, mode.median, mode.per_success];
    return [g.model, g.task, g.pairs, g.regressions, ...numbers(g.baseline),
            ...numbers(g.planfirst), g.median_saving_pct];
  }).sort((a,b) => a[0].localeCompare(b[0]) || a[1].localeCompare(b[1]));
}

function extract(page) {
  const scripts = [...page.matchAll(/<script>([\s\S]*?)<\/script>/gi)];
  assert.equal(scripts.length, 1, 'Expected a single inline dashboard script');
  return scripts[0][1];
}

// Only the checked-in template is trusted. A supplied file must have identical
// JavaScript apart from the two generated JSON literals before entering the VM.
const source = extract(template);
let preloaded = [];
if (demo) {
  const candidate = extract(demo);
  const match = /const initial=(\[[^\n]*\]), sample=(true|false);/.exec(candidate);
  assert.ok(match, 'Expected embedded groups in a generated token dashboard');
  assert.equal(match[2], 'true', 'Demo must explicitly identify fictional numbers');
  preloaded = JSON.parse(match[1]);
  assert.deepEqual(summary(preloaded), expected);
  assert.equal(candidate, source.replace('__GROUPS__', () => match[1]).replace('__DEMO__', 'true'));
}

// DOM surface used by draw(). Text always stays text, including uploaded labels.
class Element {
  constructor(tag) {
    this.tag = tag;
    this.children = [];
    this.style = {};
    this.value = this.className = this.textContent = '';
  }
  appendChild(child) { this.children.push(child); return child; }
  replaceChildren() { this.children = []; }
  get text() { return [this.textContent, ...this.children.map(c => c.text)].join(' '); }
  set innerHTML(_) { throw Error('Dashboard content must use text nodes'); }
}
const page = demo || template;
const ids = new Map([...page.matchAll(/<(\w+)[^>]*\bid="([^"]+)"/g)]
  .map(([,tag,id]) => [id, new Element(tag)]));
function get(id) { assert.ok(ids.has(id), 'Missing dashboard element: ' + id); return ids.get(id); }
const document = { documentElement: {}, getElementById: get, createElement: tag => new Element(tag) };
const script = source.replace('__GROUPS__', () => JSON.stringify(preloaded)).replace('__DEMO__', 'true');
const api = vm.runInNewContext(script + '\n({parseCSV, state: () => groups})', {document,TextDecoder},
  {timeout: 3000, filename: 'planfirst/dashboard.html'});

const header = 'model,task,run,mode,total_tokens,success\n';
const before = 'm,t,1,baseline,100,1\n';
const after = 'm,t,1,planfirst,50,0\n';
const pair = before + after;
const text = header + pair + 'm,t,2,planfirst,60,1\nm,t,2,baseline,80,1\n';
assert.deepEqual(summary(api.parseCSV(csv)), expected);
for(const [n,delta] of [[31,3.13],[33,-3.13]]) {
  assert.equal(api.parseCSV(header+'m,t,1,baseline,32,1\nm,t,1,planfirst,'+n+',1\n')[0].median_saving_pct,delta);
}
assert.deepEqual(summary(api.parseCSV(text)), [
  ['m', 't', 2, 1, 2, 180, 90, 90, 1, 110, 55, 110, 38.89]
]);
assert.deepEqual(summary(api.parseCSV(header + pair)), [
  ['m', 't', 1, 1, 1, 100, 100, 100, 0, 50, 50, null, 50]
]);
const quoted = '\uFEFF' + (header + pair.replaceAll('m,t,', '"M,1","a ""quote""",')).replaceAll('\n','\r\n');
const [quotedGroup] = api.parseCSV(quoted);
assert.equal(quotedGroup.model, 'M,1');
assert.equal(quotedGroup.task, 'a "quote"');
// At the row limit there are 10,000 whole pairs. An additional valid pair
// must be rejected for its size, not as a duplicate or an incomplete trial.
const runs = n => 'm,t,'+n+',baseline,1,1\nm,t,'+n+',planfirst,2,1\n';
const full = header + Array.from({length:10000}, (_,n)=>runs(n)).join('');
assert.equal(api.parseCSV(full)[0].pairs, 10000);
assert.throws(() => api.parseCSV(full + runs(10000)), /limit/);
assert.throws(() => api.parseCSV(header + pair + before), /duplicate/);
assert.throws(() => api.parseCSV(header + before), /pairs/);
const invalid = [
  '', header, 'wrong\n' + pair, header + before, header + pair + before,
  header + before + after.replace('m,', 'other,'), header + before + after.replace(',1,', ',2,'),
  header + before + after.replace(',t,', ',u,'), header + 'm,t,1,baseline,10,1,extra',
  header + 'm,t,1,baseline,10', header + '"unfinished', header + '"m"bad,t,1,baseline,1,1',
  header + pair.replace('baseline','unknown'), header + pair.replace('100','0'),
  header + pair.replace('100','-1'), header + pair.replace('100','1.5'),
  header + pair.replace('100','100000000000'), header + pair.replace('50,0','50,2'),
  header + pair.replace('m,t,','m,,'),
  header + pair.replaceAll('m,t,','m,'+'x'.repeat(101)+','),
  header + pair.replaceAll('m,t,','m,t\u0001,'),
  header + 'x'.repeat(1025),
  header + Array.from({length:251}, (_,i)=>pair.replaceAll('m,t,','m,t'+i+',')).join(''),
  header + pair.replace('50,0','50,TRUE')
];
for (const [i, input] of invalid.entries()) {
  assert.throws(() => api.parseCSV(input), /header|columns|invalid|quote|pairs|duplicate|limit/,
    'Invalid CSV case ' + i + ' was accepted');
}

const cards = () => get('cards').children;
const metric = n => get('metrics').children[n].children[0].textContent;
const upload = async (bytes, size = bytes.byteLength) => {
  const file = {size, arrayBuffer: async () => bytes};
  const target = {value:'input.csv', files:[file]};
  await get('upload').onchange({target});
  assert.equal(target.value, '', 'Same file should be selectable again');
};

async function checkBrowser() {
  assert.equal(document.documentElement.lang, 'tr');
  assert.equal(get('reset').disabled, true);
  assert.match(get('mode').text, /Örnek veri/);
  assert.equal(cards().length, preloaded.length);
  await upload(Buffer.from(csv));
  assert.equal(get('error').hidden, true);
  assert.equal(get('reset').disabled, false);
  assert.equal(cards().length, 3);
  assert.equal(get('models').children.length, 3);
  assert.equal(metric(0), '8');
  assert.equal(metric(2), '1');
  assert.match(get('mode').text, /Yerel rapor/);
  get('lang').onclick();
  assert.equal(document.documentElement.lang, 'en');
  assert.equal(metric(1), '34,530');
  assert.match(get('cards').text, /Fewer than three/);
  assert.match(get('cards').text, /previously successful/);
  assert.match(get('cards').text, /\+5\.56%/);
  assert.match(get('cards').text, /−29\.03%/);
  get('models').value = 'Demo-B';
  get('models').onchange();
  assert.equal(cards().length, 1);
  assert.match(cards()[0].text, /Godot/);
  assert.equal(metric(0),'3');
  assert.equal(metric(1),'10,030');
  assert.equal(metric(2),'1');
  for (const args of [[Buffer.from(header + before)], [Buffer.from([0xff])],
                      [Buffer.from(csv),4194305]]) {
    const previous = api.state();
    await upload(...args);
    assert.equal(get('error').hidden, false);
    assert.match(get('error').text, /Previous data/);
    assert.equal(api.state(), previous, 'Bad input must leave previous data intact');
    assert.equal(get('models').value, 'Demo-B');
  }
  await upload(Buffer.from(header + pair.replaceAll('m,t,','M,<b>label</b>,')));
  assert.equal(get('error').hidden,true);
  assert.equal(get('models').value,'');
  assert.match(get('cards').text, /<b>label<\/b>/);
  assert.match(get('cards').text, /→ —/);
  get('reset').onclick();
  assert.ok(get('reset').disabled);
  assert.match(get('mode').text,/Sample data/);
  assert.deepEqual(summary(api.state()),summary(preloaded));
  get('lang').onclick();
  assert.equal(document.documentElement.lang,'tr');
  console.log('Dashboard OK · ' + (demo ? 'generated demo' : 'template') +
    ' · 3 groups, 8 paired trials, ' + invalid.length + ' malformed CSV cases · import/filter/language/reset');
}

checkBrowser().catch(error => { console.error(error); process.exitCode = 1; });
