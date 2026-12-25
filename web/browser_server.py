"""Runs src/app.py inside the visitor's browser, so there is no server to host and everyone has their own game.

The page asks for the same addresses it would ask the Flask server for ('/start_game', '/make_computer_move'...). This
stands in for Flask just enough for app.py to load as it is, then passes each request to app.py's own functions.
"""
import contextlib
import io
import json
import sys
import time
import types

import chess
import speedups
from MoveMaker import MoveMaker

routes = {}
request = types.SimpleNamespace(json={})


class Flask:
    def __init__(self, name):
        pass

    def route(self, path, methods=None):
        def keep(function):
            routes[path] = function
            return function
        return keep


sys.modules['flask'] = types.SimpleNamespace(Flask=Flask, request=request, jsonify=lambda data: data)
sys.modules['flask_cors'] = types.SimpleNamespace(CORS=lambda *args, **kwargs: None)


# A browser runs Python a few times slower than a computer does, and the engine's full search can take over a minute.
# So it searches one move deep, then deeper, up to the depth the engine would have chosen, and plays the best move
# from the last search it finished in time. With enough time that's exactly the move the engine picks by itself.
THINKING_SECONDS = 10


class OutOfTime(Exception):
    pass


deadline = None
speedups.install()
_is_game_over = chess.Board.is_game_over
_make_move = MoveMaker.make_move
_full_depth = MoveMaker.depth_function_moves


def is_game_over(board, **options):
    if deadline is not None and time.monotonic() > deadline:
        raise OutOfTime
    return _is_game_over(board, **options)


def make_move(self, board, moves):
    global deadline
    if ' '.join(moves) in self.evaluator.openings_dict:
        return _make_move(self, board, moves)

    started = time.monotonic()
    full = min(_full_depth(self, board.legal_moves.count()), 5)
    best = None
    try:
        for depth in range(min(2, full), full + 1):
            search_started = time.monotonic()
            self.depth_function_moves = lambda num_moves, depth=depth: depth
            best = _make_move(self, board.copy(), moves)
            self.last_depth = depth
            deadline = started + THINKING_SECONDS # set after the first search, so there is always a move to play
            took = time.monotonic() - search_started
            if time.monotonic() + 4 * took > deadline: # going one deeper takes at least about four times longer
                break
    except OutOfTime:
        pass
    finally:
        deadline = None
        del self.depth_function_moves
    return best


chess.Board.is_game_over = is_game_over
MoveMaker.make_move = make_move

with contextlib.redirect_stdout(io.StringIO()):
    import app # registers its addresses in routes


def handle(path, body):
    """(path, JSON text) -> JSON text with the status and the data the Flask server would have sent."""
    request.json = json.loads(body or '{}')
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            answer = routes[path]()
        data, status = answer if isinstance(answer, tuple) else (answer, 200)
    except Exception as error:
        data, status = {'error': f'{type(error).__name__}: {error}'}, 500
    return json.dumps({'status': status, 'data': data})
