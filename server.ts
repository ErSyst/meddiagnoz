import { spawn, type ChildProcess } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import express from 'express';

const PORT = 3000;
const PYTHON_PORT = 18000;
const PYTHON_HOST = '127.0.0.1';

let pythonProc: ChildProcess | null = null;

function resolvePythonExecutable(): string {
  const unixVenv = path.resolve(process.cwd(), '.venv', 'bin', 'python');
  if (fs.existsSync(unixVenv)) {
    return unixVenv;
  }
  const winVenv = path.resolve(process.cwd(), '.venv', 'Scripts', 'python.exe');
  if (fs.existsSync(winVenv)) {
    return winVenv;
  }
  return process.platform === 'win32' ? 'python' : 'python3';
}

function checkPythonReady(): Promise<boolean> {
  return new Promise((resolve) => {
    const req = http.get(
      {
        hostname: PYTHON_HOST,
        port: PYTHON_PORT,
        path: '/api/presets',
        timeout: 1000,
      },
      (res) => {
        res.resume();
        resolve(res.statusCode === 200);
      }
    );
    req.on('error', () => resolve(false));
    req.on('timeout', () => {
      req.destroy();
      resolve(false);
    });
  });
}

async function ensurePythonBackend(): Promise<void> {
  if (await checkPythonReady()) {
    return;
  }

  const pythonBin = resolvePythonExecutable();
  pythonProc = spawn(
    pythonBin,
    ['-m', 'uvicorn', 'app.main:app', '--host', PYTHON_HOST, '--port', String(PYTHON_PORT)],
    {
      stdio: 'inherit',
      env: process.env,
    }
  );

  pythonProc.on('exit', (code) => {
    if (code !== null && code !== 0) {
      console.error(`Python FastAPI exited with code ${code}`);
    }
  });

  for (let i = 0; i < 60; i += 1) {
    if (await checkPythonReady()) {
      return;
    }
    await new Promise((r) => setTimeout(r, 500));
  }
  throw new Error(`Timed out waiting for FastAPI backend on port ${PYTHON_PORT}`);
}

function cleanup() {
  if (pythonProc && !pythonProc.killed) {
    pythonProc.kill('SIGTERM');
  }
}

process.on('SIGINT', () => {
  cleanup();
  process.exit(0);
});
process.on('SIGTERM', () => {
  cleanup();
  process.exit(0);
});

async function main() {
  const readyPromise = ensurePythonBackend();
  const app = express();

  // Проксируем только /api/* на внутренний FastAPI Uvicorn (:18000)
  app.use('/api', async (req, res) => {
    try {
      await readyPromise;
    } catch (err) {
      if (!res.headersSent) {
        res.status(503).json({ detail: `Backend starting error: ${(err as Error).message}` });
      }
      return;
    }

    const proxyReq = http.request(
      {
        hostname: PYTHON_HOST,
        port: PYTHON_PORT,
        path: req.originalUrl,
        method: req.method,
        headers: {
          ...req.headers,
          host: `${PYTHON_HOST}:${PYTHON_PORT}`,
        },
      },
      (proxyRes) => {
        res.writeHead(proxyRes.statusCode || 502, proxyRes.headers);
        proxyRes.pipe(res, { end: true });
      }
    );

    proxyReq.on('error', (err) => {
      if (!res.headersSent) {
        res.status(502).json({ detail: `Proxy error: ${err.message}` });
      }
    });

    req.pipe(proxyReq, { end: true });
  });

  const distDir = path.resolve(process.cwd(), 'dist');
  const distIndex = path.resolve(distDir, 'index.html');
  const useProdStatic = process.env.NODE_ENV === 'production' && fs.existsSync(distIndex);

  if (useProdStatic) {
    app.use(express.static(distDir));
    app.get('*', (_req, res) => {
      res.sendFile(distIndex);
    });
  } else {
    const { createServer: createViteServer } = await import('vite');
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  }

  app.listen(PORT, '0.0.0.0', () => {
    console.log(
      `React + FastAPI server listening on http://0.0.0.0:${PORT} (/api -> :${PYTHON_PORT})`
    );
  });
}

main().catch((err) => {
  console.error(err);
  cleanup();
  process.exit(1);
});
