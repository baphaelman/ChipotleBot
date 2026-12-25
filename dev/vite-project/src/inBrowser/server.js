// The online version has no server. This answers the page's requests from a worker (a background thread) that runs
// src/app.py itself, so the page keeps working while the bot thinks. It plugs into axios, so App.jsx asks as usual.
import { AxiosError } from 'axios'

const waiting = new Map();
let lastId = 0;
let worker = null;
let broken = null;

if (import.meta.env.VITE_IN_BROWSER) { // starts loading as soon as the page opens
  worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' });
  worker.onmessage = ({ data: { id, answer, error } }) => {
    if (error) return fail(error);
    waiting.get(id).resolve(JSON.parse(answer));
    waiting.delete(id);
  };
  worker.onerror = (event) => fail(event.message || 'the worker stopped');
}

function fail(message) {
  broken = new Error(message);
  waiting.forEach(({ reject }) => reject(broken));
  waiting.clear();
}

export async function inBrowserServer(config) {
  if (broken) throw broken;
  const id = ++lastId;
  const { status, data } = await new Promise((resolve, reject) => {
    waiting.set(id, { resolve, reject });
    worker.postMessage({ id, path: config.url, body: config.data ?? '' });
  });
  const response = { status, data, statusText: '', headers: {}, config, request: null };
  if (status >= 400) throw new AxiosError(data.error, null, config, null, response);
  return response;
}
