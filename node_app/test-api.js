const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

const workDir = 'C:/Users/i5/Desktop/Auto/XUNHUAN-MED-CC-AUTORESEARCH/projects/round_004_20260516_024319/dept-fairness-shapley';
const pythonPath = 'C:/Users/i5/Desktop/Auto/XUNHUAN-MED-CC-AUTORESEARCH/projects/round_004_20260516_024319/dept-fairness-shapley/src/cli/cli.py';

console.log('workDir exists:', fs.existsSync(workDir));
console.log('pythonPath exists:', fs.existsSync(pythonPath));

// Write a test script
const testArgs = ['--baseline', '--dept', '急诊科', '--output', 'json'];
const child = spawn('python', [pythonPath, ...testArgs], {
  cwd: workDir,
  shell: true
});

let data = '';
child.stdout.on('data', (chunk) => { data += chunk.toString(); });
child.stderr.on('data', (chunk) => { console.error('ERR:', chunk.toString()); });
child.on('close', (code) => {
  console.log('Exit code:', code);
  console.log('Data length:', data.length);
  console.log('Data:', data.substring(0, 300));
});