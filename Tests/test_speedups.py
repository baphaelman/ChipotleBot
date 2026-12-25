"""The browser version swaps in faster functions (web/speedups.py). They have to agree with the engine's own."""
import contextlib
import io
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, 'src'), os.path.join(ROOT, 'web')]

import chess
import speedups
from Evaluator import Evaluator
from MoveMaker import MoveMaker

ORIGINALS = (chess.Board.gives_check, chess.Board.is_game_over, Evaluator.evaluate, MoveMaker.order_moves)


def restore():
    chess.Board.gives_check, chess.Board.is_game_over, Evaluator.evaluate, MoveMaker.order_moves = ORIGINALS


def positions(games, seed):
    """Every position from random games, some of them from sparse endgames with promotions, castling and en passant."""
    starts = [chess.STARTING_FEN, 'r3k2r/pppq1ppp/8/3pP3/8/8/PPPQ1PPP/R3K2R w KQkq d6 0 1', '8/P1k5/8/8/8/8/5K1p/8 w - - 0 1',
              '4k3/8/8/2pP4/8/8/8/R3K2R w KQ c6 0 1', '8/4k3/8/8/3NB3/4K3/8/8 w - - 0 1']
    rng = random.Random(seed)
    for n in range(games):
        board = chess.Board(starts[n % len(starts)])
        for _ in range(90):
            yield board
            legal = list(board.legal_moves)
            if not legal:
                break
            board.push(rng.choice(legal))


class SameAnswers(unittest.TestCase):
    def test_every_function_agrees(self):
        gives_check, is_game_over, evaluate, order_moves = ORIGINALS
        maker = MoveMaker()
        checked = 0
        for board in positions(60, seed=5):
            fen = board.fen()
            moves = list(board.legal_moves)
            self.assertEqual(is_game_over(board), speedups.is_game_over(board), fen)
            self.assertEqual(evaluate(maker.evaluator, board), speedups.evaluate(maker.evaluator, board), fen)
            for move in moves:
                self.assertEqual(gives_check(board, move), speedups.gives_check(board, move), f'{fen} {move}')
            self.assertEqual(order_moves(maker, moves, board), speedups.order_moves(maker, moves, board), fen)
            self.assertEqual(fen, board.fen())
            checked += 1
        self.assertGreater(checked, 2500)

    def test_same_move_from_a_full_search(self):
        for fen in ('8/5pk1/6p1/8/3R4/6PK/5P2/2r5 b - - 0 1', '4r1k1/5ppp/8/8/8/2N5/5PPP/3R2K1 w - - 0 1'):
            picks = []
            for fast in (False, True):
                if fast:
                    speedups.install()
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        picks.append(MoveMaker().make_move(chess.Board(fen), ['x']))
                finally:
                    restore()
            self.assertEqual(*picks, fen)


if __name__ == '__main__':
    unittest.main()
