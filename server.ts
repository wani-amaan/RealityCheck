import express, {type Request, type Response} from 'express';
import {spawn, type ChildProcess} from 'child_process';
import fs from 'fs';
import http from 'http';
import path from 'path';
import {createServer as createViteServer} from 'vite';

const PORT = Number(process.env.PORT || 3000);
const BACKEND_HOST = '127.0.0.1';
const BACKEND_PORT = 8001;

let backendProcess: ChildProcess | null = null;
let isShuttingDown = false;

let restartTimer: ReturnType<typeof setTimeout> | null = null;

function resolvePythonBin(): string {
  const candidates = [
    path.resolve('backend/.venv/bin/python'),
    path.resolve('backend/.venv/Scripts/python.exe'),
  ];
  for (const candidate of candidates) {
    if (fs.existsSync(candidate)) {
      return candidate;
    }
  }
  return 'python3';
}

function startBackend(): void {
  if (isShuttingDown || backendProcess) {
    return;
  }
  const pythonBin = resolvePythonBin();
  backendProcess = spawn(
    pythonBin,
    [
      '-m',
      'uvicorn',
      'app.main:app',
      '--app-dir',
      'backend',
      '--host',
      BACKEND_HOST,
      '--port',
      String(BACKEND_PORT),
    ],
    {
      env: {...process.env},
      stdio: 'inherit',
    },
  );

  backendProcess.on('error', (err) => {
    console.error('Failed to spawn FastAPI backend:', err.message);
  });

  backendProcess.on('exit', (code) => {
    backendProcess = null;
    if (!isShuttingDown) {
      console.error(`Backend process exited unexpectedly with code ${code}; restarting in 1500ms`);
      if (!restartTimer) {
        restartTimer = setTimeout(() => {
          restartTimer = null;
          startBackend();
        }, 1500);
      }
    }
  });
}

function stopBackend(): void {
  isShuttingDown = true;
  if (restartTimer) {
    clearTimeout(restartTimer);
    restartTimer = null;
  }
  if (backendProcess && !backendProcess.killed) {
    backendProcess.kill('SIGTERM');
  }
}

async function waitForBackendReady(timeoutMs = 15000): Promise<boolean> {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    const ok = await new Promise<boolean>((resolve) => {
      const req = http.get(
        {hostname: BACKEND_HOST, port: BACKEND_PORT, path: '/api/health', timeout: 800},
        (res) => {
          res.resume();
          resolve(res.statusCode === 200);
        },
      );
      req.on('error', () => resolve(false));
      req.on('timeout', () => {
        req.destroy();
        resolve(false);
      });
    });
    if (ok) {
      return true;
    }
    await new Promise((r) => setTimeout(r, 250));
  }
  return false;
}

function proxyApiRequest(req: Request, res: Response): void {
  const headers: http.OutgoingHttpHeaders = {
    ...req.headers,
    host: `${BACKEND_HOST}:${BACKEND_PORT}`,
  };

  const proxyReq = http.request(
    {
      hostname: BACKEND_HOST,
      port: BACKEND_PORT,
      path: req.originalUrl,
      method: req.method,
      headers,
    },
    (proxyRes) => {
      res.status(proxyRes.statusCode || 500);
      Object.entries(proxyRes.headers).forEach(([key, value]) => {
        if (value !== undefined) {
          res.setHeader(key, value);
        }
      });
      proxyRes.pipe(res);
    },
  );

  proxyReq.on('error', (err) => {
    console.error('API proxy error:', err.message);
    if (!res.headersSent) {
      res.status(424).json({
        detail: 'Backend service is temporarily unavailable. Please retry in a moment.',
      });
    }
  });

  req.pipe(proxyReq);
}

async function main(): Promise<void> {
  startBackend();
  await waitForBackendReady();

  const app = express();

  // Forward all /api requests directly to FastAPI before Vite/static middleware
  app.use('/api', proxyApiRequest);

  if (process.env.NODE_ENV === 'production') {
    const distDir = path.resolve('dist');
    app.use(express.static(distDir));
    app.get('*', (_req, res) => {
      res.sendFile(path.join(distDir, 'index.html'));
    });
  } else {
    const vite = await createViteServer({
      server: {middlewareMode: true},
      appType: 'spa',
    });
    app.use(vite.middlewares);
  }

  const server = app.listen(PORT, '0.0.0.0', () => {
    console.log(`RealityCheck dev gateway running on http://0.0.0.0:${PORT}`);
  });

  const shutdown = () => {
    stopBackend();
    server.close(() => process.exit(0));
  };

  process.on('SIGTERM', shutdown);
  process.on('SIGINT', shutdown);
  process.on('exit', stopBackend);
}

main().catch((err) => {
  console.error('Failed to start server:', err);
  stopBackend();
  process.exit(1);
});
