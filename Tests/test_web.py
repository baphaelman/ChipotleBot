"""The web server: does it start the ways the README and Procfile say, and can it report the end of a game?"""
import contextlib
import importlib
import io
import os
import socket
import subprocess
import sys
import time
import unittest
import urllib.request

import chess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SRC = os.path.join(ROOT, 'src')
sys.path.insert(0, SRC)

server = importlib.import_module('app')


def free_port():
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        return probe.getsockname()[1]


class StartupTest(unittest.TestCase):
    """Starts the real server as a separate program, the way each set of instructions says."""

    def starts(self, args, folder, port):
        process = subprocess.Popen([sys.executable, *args], cwd=folder, env={**os.environ, 'PORT': str(port)},
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            for _ in range(100):
                if process.poll() is not None:
                    self.fail(process.stdout.read())
                try:
                    with urllib.request.urlopen(f'http://127.0.0.1:{port}/', timeout=5) as page:
                        self.assertEqual(page.read().decode(), 'Flask server is running!')
                        return
                except OSError:
                    time.sleep(0.1)
            self.fail('the server never answered')
        finally:
            process.terminate()
            process.communicate(timeout=10)

    def test_readme(self):
        self.starts(['src/app.py'], ROOT, free_port())

    def test_from_inside_src(self):
        self.starts(['app.py'], SRC, free_port())

    def test_procfile(self):
        with open(os.path.join(ROOT, 'Procfile')) as procfile:
            command = procfile.read().strip().removeprefix('web: gunicorn ')
        port = free_port()
        self.starts(['-m', 'gunicorn', '--bind', f'127.0.0.1:{port}', *command.split()], ROOT, port)


class GameTest(unittest.TestCase):
    def setUp(self):
        self.client = server.app.test_client()

    def post(self, path, **body):
        with contextlib.redirect_stdout(io.StringIO()):
            return self.client.post(path, json=body)

    def set_up(self, fen):
        """A game standing at this position (the server has no way to ask for one)."""
        self.assertEqual(self.post('/start_game').status_code, 200)
        server.board = chess.Board(fen)
        server.board_states = [server.board.copy()]
        server.moves = ['not', 'an', 'opening']

    def test_a_normal_move_has_no_outcome(self):
        self.post('/start_game')
        self.assertEqual(self.post('/make_player_move_dragging', move='e2e4').status_code, 200)
        reply = self.post('/make_computer_move')
        self.assertEqual(reply.status_code, 200)
        self.assertIsNone(reply.json['outcome'])
        self.assertTrue(reply.json['move_san'])

    def test_bot_mates_the_player(self):
        # The page's player is White and hangs the back rank; the bot answers as Black
        self.set_up('r5k1/5ppp/8/8/8/8/3N1PPP/6K1 w - - 0 1')
        self.assertEqual(self.post('/make_player_move_dragging', move='d2e4').status_code, 200)
        reply = self.post('/make_computer_move')
        self.assertEqual(reply.status_code, 200)
        self.assertEqual(reply.json['move_san'], 'Ra1#')
        self.assertEqual(reply.json['outcome'], {'winner': 'black', 'termination': 'checkmate', 'result': '0-1'})

    def test_player_mates_the_bot(self):
        self.set_up('6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1')
        self.assertEqual(self.post('/make_player_move_dragging', move='a1a8').status_code, 200)
        reply = self.post('/make_computer_move')
        self.assertEqual(reply.status_code, 200)
        self.assertIsNone(reply.json['move_san'])
        self.assertEqual(reply.json['outcome'], {'winner': 'white', 'termination': 'checkmate', 'result': '1-0'})

    def test_stalemate(self):
        self.set_up('7k/8/5QK1/8/8/8/8/8 w - - 0 1')
        self.assertEqual(self.post('/make_player_move_dragging', move='f6f7').status_code, 200)
        reply = self.post('/make_computer_move')
        self.assertEqual(reply.json['outcome'], {'winner': None, 'termination': 'stalemate', 'result': '1/2-1/2'})

    def test_a_pawn_promotes_when_dragged(self):
        self.set_up('7k/P7/8/8/8/8/8/K7 w - - 0 1')
        reply = self.post('/make_player_move_dragging', move='a7a8')
        self.assertEqual(reply.status_code, 200)
        self.assertEqual(reply.json['move'], 'a8=Q+')

    def test_undo_takes_back_only_my_move_when_it_ended_the_game(self):
        self.set_up('6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1')
        self.post('/make_player_move_dragging', move='a1a8')
        reply = self.post('/undo')
        self.assertEqual(reply.json['undone'], 1)
        self.assertEqual(reply.json['board'], '6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1')

    def test_undo_takes_back_both_moves_during_a_game(self):
        start = self.post('/start_game').json['board']
        self.post('/make_player_move_dragging', move='e2e4')
        self.post('/make_computer_move')
        reply = self.post('/undo')
        self.assertEqual((reply.json['undone'], reply.json['board']), (2, start))

    def test_looking_back_does_not_change_the_saved_boards(self):
        self.post('/start_game')
        self.post('/make_player_move_dragging', move='e2e4')
        after = self.post('/make_computer_move').json['board']
        self.post('/prev_board')
        self.assertEqual(self.post('/next_board').json['board'], after)
        self.post('/make_player_move_dragging', move='a2a3')
        self.assertEqual(self.post('/prev_board').json['board'], after)

    def test_which_pages_may_call_the_server(self):
        def allowed(origin):
            return self.client.get('/', headers={'Origin': origin}).headers.get('Access-Control-Allow-Origin') == origin
        self.assertTrue(allowed('http://localhost:5173')) # npm run dev
        self.assertTrue(allowed('https://chipotlebot.onrender.com'))
        self.assertFalse(allowed('https://example.com'))


if __name__ == '__main__':
    unittest.main()
