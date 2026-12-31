from pathlib import Path
from playwright.sync_api import sync_playwright
import os
root=Path.cwd()
def full(name):
 return (root/name).resolve().as_uri()
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get("BROWSER_BIN"),headless=True,args=['--disable-dev-shm-usage'])
 for w,h in [(1280,900),(390,844),(320,700)]:
  page=browser.new_page(viewport={'width':w,'height':h}, device_scale_factor=1,has_touch=w<500)
  page.set_default_timeout(7000)
  errors=[]
  page.on('pageerror',lambda e: errors.append(str(e)[:200]))
  page.on('console',lambda m: errors.append(m.text[:180]) if m.type=='error' else None)
  page.goto(full('docs/index.html'))
  print('home',w,page.title(),page.evaluate('document.documentElement.scrollWidth'),errors,flush=True)
  assert page.evaluate('document.documentElement.scrollWidth')<=w
  page.click('#lang');assert page.locator('h1').inner_text().startswith("First")
  for name,selector in [('guide','#query'),('tokens','#focus'),('orchard','#start'),('studio','#works')]:
   page.locator('button[data-open="'+name+'"]').first.click()
   sub=page.frame_locator('#view')
   sub.locator(selector).wait_for()
   html=sub.locator("html")
   html_lang=html.get_attribute('lang')
   sw=html.evaluate("e=>e.scrollWidth")
   print('frame',name,sw,html_lang,errors,flush=True)
   assert sw<=w
   assert html_lang=="en"
   if name=="guide":
    assert sub.locator('#list button').count()==1000
    sub.locator('#query').fill('ubuntu güncelleme kilit bekliyor')
    assert 'apt-lock' in sub.locator('#category').text_content()
   if name=="tokens":
    assert '79.72' in sub.locator('#experiment').inner_text()
    sub.locator('#neighbors').click()
    assert '8/12' in sub.locator('#experiment').inner_text()
    sub.locator('#focus').click()
    sub.locator('#upload').set_input_files(str(root/'examples/usage-demo.csv'))
    sub.locator('#experiment').wait_for(state='hidden')
    sub.locator('#reset').click()
    assert '9/12' in sub.locator('#experiment').inner_text()
   if name=="orchard":
    sub.locator('#start').click()
    sub.locator('#pause').click()
    assert 'Resume' in sub.locator('#start').inner_text()
   if name=="studio":
    sub.locator('nav a[href="#works"]').click()
    sub.locator('nav a[href="#contact"]').click()
    sub.locator('footer a[href="#"]').click()
    sub.locator('[data-key="web"]').click()
    assert sub.locator('article:visible').count()==1
    sub.locator('[data-key="web"]').press('Escape')
    page.locator('#preview').wait_for(state='hidden')
   else:
    page.click('#close')
  page.click('#lang')
  for n,slug in enumerate(('apt-lock','gradle-jdk','dns')):
   page.locator('[data-search]').nth(n).click()
   frame=page.frame_locator('#view')
   frame.locator('#query').wait_for()
   assert slug in frame.locator('#category').text_content()
   page.click('#close')
  page.click('[data-case]')
  sub=page.frame_locator('#view')
  sub.locator('#caseExplanation').wait_for()
  assert 'inode' in sub.locator('#caseExplanation').inner_text()
  page.click('#close')
  page.click('#godot')
  assert 'godot' in page.locator('#codes').inner_text()
  for name,path in [('tokens','token-report.html'),('orchard','planfirst/starters/orchard/index.html'),('studio','planfirst/starters/studio/index.html'),('guide','demo.html')]:
   page.goto(full(path))
   assert page.evaluate('document.documentElement.scrollWidth')<=w,(name,w)
   if name=='orchard':
    page.click('#start')
    page.evaluate('''() => {fall=[{x:x,y:411,v:200}];step(.01);if(score!==1)throw Error("catch");for(let i=0;i<3;i++){fall=[{x:45,y:504,v:200}];step(.01)}if(mode!=="over")throw Error("end");}''')
    page.click('#start')
    assert page.evaluate("score===0&&best===1&&lives===3")
  print("OK",w,"page errors",errors,flush=True)
  assert not errors
  page.close()
 browser.close()
