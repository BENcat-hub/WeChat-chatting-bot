// 用 WeFlow 自带的 SenseVoice 模型 (transcribeWorker.js) 做本地语音转写。
// 用法: node scripts/wf_transcribe_cli.cjs <16k mono wav>
// 输出: 一行 JSON，例如 {"type":"final","text":"..."}
const { fork } = require('child_process');
const fs = require('fs');

const wavPath = process.argv[2];
const workerPath = process.env.WEFLOW_ASR_WORKER || '';
const modelPath = process.env.WEFLOW_ASR_MODEL || '';
const tokensPath = process.env.WEFLOW_ASR_TOKENS || '';
const languages = (process.env.WEFLOW_ASR_LANGUAGES || 'zh,yue').split(',').filter(Boolean);

function fail(msg, code) {
  console.error(msg);
  process.exit(code || 1);
}
if (!wavPath || !workerPath || !modelPath || !tokensPath) {
  fail('missing args/env: ' + JSON.stringify({ wavPath, workerPath, modelPath, tokensPath }), 2);
}
for (const p of [wavPath, workerPath, modelPath, tokensPath]) {
  if (!fs.existsSync(p)) fail('file not found: ' + p, 2);
}

const wav = fs.readFileSync(wavPath);
const worker = fork(workerPath, [], {
  serialization: 'advanced',
  stdio: ['ignore', 'ignore', 'inherit', 'ipc'],
});
let done = false;
function finish(obj, code) {
  if (done) return;
  done = true;
  try { worker.kill(); } catch (e) {}
  process.stdout.write(JSON.stringify(obj) + '\n');
  process.exit(code || 0);
}
worker.on('message', (m) => finish(m, 0));
worker.on('error', (e) => finish({ type: 'error', error: String(e) }, 1));
worker.on('exit', (c) => {
  if (!done) finish({ type: 'error', error: 'worker exited ' + c }, c || 1);
});
worker.send({
  modelPath,
  tokensPath,
  wavData: wav,
  sampleRate: 16000,
  languages,
});
setTimeout(() => finish({ type: 'error', error: 'timeout' }, 1), 60000);
