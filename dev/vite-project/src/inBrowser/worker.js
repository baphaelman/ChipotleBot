// Loads Python (Pyodide), the chess library and this project's own Python files, then answers requests one at a time.
import app from '../../../../src/app.py?raw'
import MoveMaker from '../../../../src/MoveMaker.py?raw'
import Evaluator from '../../../../src/Evaluator.py?raw'
import piece_weights from '../../../../src/piece_weights.py?raw'
import openings_parser from '../../../../src/openings_parser.py?raw'
import openings from '../../../../src/openings.tsv?raw'
import speedups from '../../../../web/speedups.py?raw'
import browser_server from '../../../../web/browser_server.py?raw'

const PYTHON = 'https://cdn.jsdelivr.net/npm/pyodide@314.0.8/pyodide.mjs';
const CHESS = {
  url: 'https://files.pythonhosted.org/packages/bf/9f/21f94e62f427b3861cff277841239756a067fe6e6877abf7b3a17b9a1146/chess-2.0.0-py3-none-any.whl',
  integrity: 'sha256-k4DsZxoaMjTLve0WBTgfXn/zqXX98nayi/8fqnPGUDM=',
};
const FILES = {
  'app.py': app, 'MoveMaker.py': MoveMaker, 'Evaluator.py': Evaluator, 'piece_weights.py': piece_weights,
  'openings_parser.py': openings_parser, 'openings.tsv': openings, 'speedups.py': speedups, 'browser_server.py': browser_server,
};

async function load() {
  const library = fetch(CHESS.url, { integrity: CHESS.integrity }).then((response) => {
    if (!response.ok) throw new Error(`chess library: ${response.status}`);
    return response.arrayBuffer();
  });
  const { loadPyodide } = await import(/* @vite-ignore */ PYTHON);
  const python = await loadPyodide();
  python.unpackArchive(await library, 'wheel', { extractDir: '/bot' });
  for (const [name, text] of Object.entries(FILES)) python.FS.writeFile(`/bot/${name}`, text);
  python.runPython('import sys; sys.path.insert(0, "/bot"); import browser_server');
  return python.runPython('browser_server.handle');
}

const ready = load();
ready.catch((error) => postMessage({ error: String(error) }));

onmessage = async ({ data: { id, path, body } }) => {
  const handle = await ready;
  postMessage({ id, answer: handle(path, body) });
};
