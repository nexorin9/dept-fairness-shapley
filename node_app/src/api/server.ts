import express, { Request, Response, NextFunction } from 'express';
import cors from 'cors';
import { spawn } from 'child_process';
import path from 'path';
import fs from 'fs';

const app = express();
app.use(cors());
app.use(express.json());

// 静态文件服务（public 目录）
const publicDir = path.resolve(__dirname, '../public');
if (fs.existsSync(publicDir)) {
  app.use(express.static(publicDir));
}

// 从环境变量或命令行参数读取配置
const port = parseInt(process.env.API_PORT || process.env.PORT || '3001', 10);
const host = process.env.API_HOST || process.env.HOST || '0.0.0.0';

interface DeptQueryParams {
  name?: string;
}

interface CompareQueryParams {
  depts?: string;
}

/**
 * 调用 Python CLI 并解析 JSON 输出
 */
function runPythonAnalysis(args: string[]): Promise<any> {
  return new Promise((resolve, reject) => {
    // Python CLI 位于 dept-fairness-shapley/src/cli/cli.py
    // 从 dist/api/server.js 的位置计算相对路径
    const workDir = path.resolve(__dirname, '../../../');
    // 使用 forward slashes (Windows spawn 兼容性)
    const pythonPath = path.normalize(path.resolve(__dirname, '../../../src/cli/cli.py')).replace(/\\/g, '/');

    const child = spawn('python', [pythonPath, ...args], {
      cwd: workDir,
      shell: true
    });

    let data = '';

    child.stdout.on('data', (chunk) => {
      data += chunk.toString();
    });

    child.stderr.on('data', (chunk) => {
      // 忽略日志输出
    });

    child.on('close', (code) => {
      if (code !== 0) {
        reject(new Error(`Python CLI exited with code ${code}`));
        return;
      }
      try {
        const jsonMatch = data.match(/\{[\s\S]*\}/);
        if (jsonMatch) {
          resolve(JSON.parse(jsonMatch[0]));
        } else {
          reject(new Error('No JSON found in output: ' + data));
        }
      } catch (e) {
        reject(new Error(`Failed to parse JSON: ${data}`));
      }
    });
  });
}

/**
 * Health Controller: GET /api/health
 */
app.get('/api/health', (_req: Request, res: Response) => {
  res.json({
    status: 'ok',
    timestamp: new Date().toISOString(),
    service: 'dept-fairness-shapley-api'
  });
});

/**
 * DeptController: GET /api/dept?name=xxx
 * Note: path param /api/dept/:name has encoding issues with Chinese chars on some Windows Node.js versions
 * Use query parameter instead: /api/dept?name=急诊科
 */
app.get('/api/dept', async (req: Request, res: Response, next: NextFunction) => {
  try {
    const deptName = req.query.name as string;
    if (!deptName) {
      res.status(400).json({ error: 'Missing department name (use /api/dept?name=科室名)' });
      return;
    }

    // Debug: log the raw values
    console.log('deptName:', deptName, 'type:', typeof deptName);
    console.log('Buffer.isBuffer:', Buffer.isBuffer(deptName));
    console.log('deptName hex:', Buffer.from(deptName, 'utf8').toString('hex'));

    const result = await runPythonAnalysis([
      '--baseline',
      '--dept', deptName,
      '--output', 'json'
    ]);
    res.json(result);
  } catch (error) {
    console.error('Dept API error:', error);
    res.status(500).json({
      error: 'Failed to fetch department data',
      message: error instanceof Error ? error.message : 'Unknown error'
    });
  }
});

/**
 * CompareController: GET /api/compare?depts=急诊科,骨科
 */
app.get('/api/compare', async (req: Request, res: Response, next: NextFunction) => {
  try {
    const deptsParam = req.query.depts as string;
    if (!deptsParam) {
      res.status(400).json({ error: 'Missing depts parameter' });
      return;
    }
    const depts = deptsParam.split(',').map(d => d.trim());

    const args = ['--baseline', '--compare', '--output', 'json'];
    for (const dept of depts) {
      args.push('--dept', dept);
    }

    const result = await runPythonAnalysis(args);
    res.json(result);
  } catch (error) {
    console.error('Compare API error:', error);
    res.status(500).json({
      error: 'Failed to fetch comparison data',
      message: error instanceof Error ? error.message : 'Unknown error'
    });
  }
});

/**
 * ErrorHandler: 统一错误处理
 */
app.use((err: Error, _req: Request, res: Response, _next: NextFunction) => {
  console.error('Unhandled error:', err);
  res.status(500).json({
    error: 'Internal server error',
    message: err.message
  });
});

/**
 * 静态文件路由 - 确保 index.html 可访问
 */
app.get('/', (_req: Request, res: Response) => {
  const indexPath = path.join(publicDir, 'index.html');
  if (fs.existsSync(indexPath)) {
    res.sendFile(indexPath);
  } else {
    res.status(404).json({ error: 'index.html not found' });
  }
});

/**
 * 启动服务器
 */
function startServer(port: number, host: string): void {
  app.listen(port, host, () => {
    console.log(`Dept Fairness Shapley API running at http://${host}:${port}`);
    console.log(`Health check: http://${host}:${port}/api/health`);
  });
}

// 启动服务器
startServer(port, host);

export { app, startServer };