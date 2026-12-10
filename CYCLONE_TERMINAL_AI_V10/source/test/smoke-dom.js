
/**
 * Headless DOM smoke test for CYCLONE V10.
 * Requires jsdom (devDependency): npm install
 * Verifies boot rendering, workspace list, split panes, tab routing,
 * history/recall, completion and absence of page errors.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('jsdom');

const source = path.join(__dirname, '..');
const html = fs.readFileSync(path.join(source, 'index.html'), 'utf8');
const config = fs.readFileSync(path.join(source, 'config.js'), 'utf8');
const app = fs.readFileSync(path.join(source, 'app.js'), 'utf8');

let doc = html
  .replace('<script src="config.js"></script>', () => `<script>${config}</script>`)
  .replace('<script src="app.js"></script>', () => `<script>${app}</script>`)
  .replace('if("serviceWorker" in navigator)', 'if(false&&"serviceWorker" in navigator)');

const errors = [];
const dom = new JSDOM(doc, {
  url: 'http://localhost/',
  runScripts: 'dangerously',
  pretendToBeVisual: true,
  beforeParse(window) {
    window.fetch = async (url) => {
      const u = String(url);
      if (u.includes('/api/health')) return { ok: true, status: 200, json: async () => ({ ok: true, node: 'test', uptime: 1 }) };
      if (u.includes('/api/metrics')) return { ok: true, status: 200, json: async () => ({
        ok: true, at: 'x', node: 'test', uptime: 1,
        process: { pid: 1, rssMb: 10, heapUsedMb: 5, heapTotalMb: 10, cpuPercent: 3 },
        system: { usedPercent: 40, freeMb: 1, totalMb: 2, loadAvg: [0, 0, 0] },
        eventLoopLagMs: 1, workflows: 0, approvals: 0, rollbackSnapshots: 0 }) };
      return { ok: false, status: 404, json: async () => ({ error: 'not found' }) };
    };
    window.addEventListener('error', (e) => errors.push(String(e.error && e.error.message || e.message)));
  }
});

const { window } = dom;
const { document } = window;
let failed = 0;
const assert = (cond, msg) => {
  if (cond) console.log('PASS:', msg);
  else { console.error('FAIL:', msg); failed++; }
};
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  await wait(100);
  const out = document.getElementById('terminalOutput');
  assert(out && out.children.length > 0, 'boot prints into terminal output');
  assert(out.textContent.includes('CYCLONE'), 'boot banner contains CYCLONE');
  assert(window.getComputedStyle(out).display !== 'none', 'terminal output is visible (CSS display:none fixed)');
  const wt = document.getElementById('workspaceTools');
  assert(wt && !wt.hidden && wt.textContent.includes('SESSION WORKSPACES'), 'workspace menu renders on boot (listWorkspaces fixed)');

  document.getElementById('splitToggle').click();
  await wait(30);
  const sv = document.getElementById('splitView');
  const bar = document.getElementById('splitBar');
  const out2 = document.getElementById('terminalOutput');
  assert(sv && sv.hidden === false, 'split view opens');
  assert(bar && bar.hidden === false, 'split bar opens');
  assert(out2.hidden === true, 'main stream hidden while split active');

  document.getElementById('switchBottom').click();
  const inp = document.getElementById('commandInput2');
  inp.value = 'echo split-ok';
  document.getElementById('splitRun').click();
  await wait(30);
  assert(document.getElementById('splitBottom').textContent.includes('split-ok'), 'split bottom pane executes real command');
  assert(document.getElementById('splitTop').hidden === true, 'inactive split pane hidden');

  document.getElementById('switchTop').click();
  assert(document.getElementById('splitTop').hidden === false, 'panel tab switches to top');

  const tabs = [...document.querySelectorAll('.terminal-tab')];
  tabs[1].click();
  assert(document.getElementById('panelAi').hidden === false, 'AI tab switches to AI panel');
  assert(document.getElementById('panelMain').hidden === true, 'main panel hidden on AI tab');

  document.getElementById('splitToggle').click();
  await wait(30);
  const form = document.getElementById('commandForm');
  const main = document.getElementById('commandInput');
  main.value = 'history';
  form.dispatchEvent(new window.Event('submit', { bubbles: true, cancelable: true }));
  await wait(30);
  assert(document.getElementById('terminalOutput').textContent.includes('history'), 'history command runs');

  main.value = 'sk';
  main.dispatchEvent(new window.KeyboardEvent('keydown', { key: 'Tab', bubbles: true, cancelable: true }));
  assert(/^skill/.test(main.value), 'Tab completion cycles candidates (got: ' + main.value + ')');

  main.value = '!1';
  form.dispatchEvent(new window.Event('submit', { bubbles: true, cancelable: true }));
  await wait(30);
  assert(errors.length === 0, 'no runtime errors (got: ' + errors.slice(0, 2).join(' | ') + ')');
  console.log(errors.length ? 'ERRORS: ' + errors.join(' | ') : 'NO PAGE ERRORS');
  console.log(failed ? 'SMOKE FAILURES' : 'SMOKE OK');
  process.exit(failed ? 1 : 0);
})();
