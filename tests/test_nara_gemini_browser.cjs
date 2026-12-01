// Real Chrome E2E over CDP; Node built-ins only, clean temporary profile.
const fs = require('node:fs');
const path = require('node:path');
const {spawn} = require('node:child_process');
const assert = require('node:assert/strict');
const ROOT = path.resolve(__dirname, '..');
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
const report = {browser:'Chrome headless CDP', endpoint:'http://localhost:8000', responses:[], errors:[]};
let browser, ws;
(async () => {
  fs.mkdirSync(path.join(ROOT,'scratch'), {recursive:true});
  const profile = fs.mkdtempSync(path.join(ROOT,'scratch','nara-chrome-'));
  browser = spawn('C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    ['--headless=new','--remote-debugging-port=0',`--user-data-dir=${profile}`,'--no-first-run','about:blank'],
    {windowsHide:true,stdio:'ignore'});
  let port;
  for(let i=0;i<100;i++) {
    try {port = fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').split('\n')[0];break;} catch {}
    await delay(100);
  }
  assert(port, 'Chrome debugger did not start');
  const tabs = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  ws = new WebSocket(tabs.find(t=>t.type==='page').webSocketDebuggerUrl);
  await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
  let seq=0;
  const pending = new Map(), chatIds = new Set();
  const call = (method, params={}) => new Promise((resolve,reject)=>{
    const id=++seq;
    const timer=setTimeout(()=>{pending.delete(id);reject(new Error('CDP timeout '+method));},15000);
    pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}));
  });
  ws.onmessage=async event=>{
    const m=JSON.parse(event.data);
    if(m.id) {const p=pending.get(m.id);if(p){clearTimeout(p.timer);pending.delete(m.id);m.error?p.reject(new Error(m.error.message)):p.resolve(m.result);}return;}
    if(m.method==='Runtime.exceptionThrown') report.errors.push(m.params.exceptionDetails.text);
    if(m.method==='Network.responseReceived' && m.params.response.url.endsWith('/api/chat')) {
      chatIds.add(m.params.requestId);
      report.last_http_status=m.params.response.status;
    }
    if(m.method==='Network.loadingFinished' && chatIds.delete(m.params.requestId)) {
      try {
        const body=await call('Network.getResponseBody',{requestId:m.params.requestId});
        const r=JSON.parse(body.base64Encoded?Buffer.from(body.body,'base64').toString():body.body);
        report.responses.push({kind:r.kind,text:r.text,ids:r.hospitals.map(h=>h.id),state:r.state});
      } catch {report.errors.push('Unable to inspect chat response');}
    }
  };
  const evaluate=async expression=>(await call('Runtime.evaluate',{expression,returnByValue:true})).result.value;
  const until=async predicate=>{for(let i=0;i<150;i++){if(await predicate())return;await delay(100);}throw new Error('UI wait timed out');};
  await call('Page.enable');await call('Runtime.enable');await call('Network.enable');
  await call('Page.navigate',{url:report.endpoint});
  await until(()=>evaluate(`!!document.querySelector('[aria-label="Buka Tanya NARA"]')`));
  await evaluate(`document.querySelector('[aria-label="Buka Tanya NARA"]').click()`);
  const prompts=['Cari RS di Medan','Yang tadi nomor dua itu ada ICU sama CT Scan ga?','Nomor teleponnya?'];
  for(const [i,q] of prompts.entries()) {
    await until(()=>evaluate(`!!document.querySelector('[aria-label="Pesan untuk NARA"]')`));
    await evaluate(`document.querySelector('[aria-label="Pesan untuk NARA"]').focus()`);
    await call('Input.insertText',{text:q});
    await until(()=>evaluate(`!document.querySelector('[aria-label="Kirim pesan"]').disabled`));
    await evaluate(`document.querySelector('[aria-label="Kirim pesan"]').click()`);
    await until(()=>report.responses.length>i);
    assert.equal(report.last_http_status,200);
  }
  assert(report.responses[0].ids.length>=2);
  assert.equal(report.responses[1].kind,'detail');
  assert.deepEqual(report.responses[1].ids,[report.responses[0].ids[1]]);
  assert.equal(report.responses[2].kind,'contact');
  assert.deepEqual(report.responses[2].ids,report.responses[1].ids);
  assert.equal(report.errors.length,0);
  report.status='PASS';report.prompts=prompts;
  await call('Browser.close').catch(()=>{});
})().catch(error=>{report.status='FAIL';report.reason=error.message;process.exitCode=1;})
.finally(()=>{
  if(ws)ws.close();if(browser)browser.kill();
  fs.writeFileSync(path.join(ROOT,'docs/nara/NARA_GEMINI_BROWSER_RESULTS.json'),JSON.stringify(report,null,2));
  console.log(JSON.stringify({status:report.status,responses:report.responses.length,reason:report.reason}));
});
