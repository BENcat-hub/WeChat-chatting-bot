const {fork} = require('child_process');
const fs = require('fs');
const path = require('path');
const wav = fs.readFileSync(process.argv[2]);
const worker = fork(path.resolve('weflow/dist-electron/transcribeWorker.js'), [], { serialization: 'advanced', stdio: ['ignore','ignore','inherit','ipc'] });
worker.on('message', m => { console.log(JSON.stringify(m)); worker.disconnect(); process.exit(0); });
worker.on('error', e => { console.error('ERR', e); process.exit(1); });
worker.on('exit', (c) => { if (c !== 0) console.error('exit', c); });
worker.send({
  modelPath: 'C:/Users/Administrator.DESKTOP-LD9CS9H/Documents/WeFlow/models/sensevoice/model.int8.onnx',
  tokensPath: 'C:/Users/Administrator.DESKTOP-LD9CS9H/Documents/WeFlow/models/sensevoice/tokens.txt',
  wavData: wav, sampleRate: 16000, languages: ['zh','yue']
});
setTimeout(()=>{ console.error('TIMEOUT'); process.exit(2); }, 60000);
