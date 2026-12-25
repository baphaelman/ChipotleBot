"""Does the engine see checkmate? Run from the repo with: python3 -m unittest discover -s Tests"""
import contextlib
import io
import os
import random
import sys
import unittest

import chess

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from MoveMaker import MATE_SCORE, MoveMaker

# Positions with a mate in one: each idea once for White and once for Black
MATE_IN_ONE = [
    '6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1',
    'r5k1/5ppp/8/8/8/8/5PPP/6K1 b - - 0 1',
    '7k/8/5KQ1/8/8/8/8/8 w - - 0 1',
    '8/8/8/8/8/5kq1/8/7K b - - 0 1',
    '7k/R7/1R6/8/8/8/8/6K1 w - - 0 1',
    '6k1/8/8/8/8/1r6/r7/7K b - - 0 1',
    '8/8/8/1Q6/8/2K5/8/k7 w - - 0 1',
    'K7/8/2k5/8/1q6/8/8/8 b - - 0 1',
    'r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4',
    'rnb1k1nr/pppp1ppp/8/2b1p3/4P2q/2N2N2/PPPP1PPP/R1BQKB1R b KQkq - 4 4',
]

# Black to move, and taking the pawn on d2 leaves the back rank open to Re8#
MUST_DEFEND = '3r2k1/5ppp/8/8/8/8/3P1PPP/4R1K1 b - - 0 1'

# White to move, with no mate in one but a forced mate in two
MATE_IN_TWO = [
    '7k/8/8/8/8/8/R7/1R4K1 w - - 0 1',
    '3r2k1/5ppp/8/8/8/8/4RPPP/4R1K1 w - - 0 1',
]


def flipped(fen):
    """The same position with the colors swapped, so each case is tested for White and for Black."""
    return chess.Board(fen).mirror().fen()


# These helpers use only python-chess, never the engine, so they check it independently.

def mates(board, move):
    board.push(move)
    try:
        return board.is_checkmate()
    finally:
        board.pop()


def mating_moves(board):
    return [move for move in list(board.legal_moves) if mates(board, move)]


def allows_mate(board, move):
    """After this move, can the opponent mate at once?"""
    board.push(move)
    try:
        return bool(mating_moves(board))
    finally:
        board.pop()


def forces_mate_in_two(board, move):
    """After this move, does every reply allow a mate in one?"""
    board.push(move)
    try:
        replies = list(board.legal_moves)
        return bool(replies) and all(allows_mate(board, reply) for reply in replies)
    finally:
        board.pop()


class MateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = MoveMaker()

    def choose(self, board):
        # No move list: these positions aren't openings, so the engine has to search
        with contextlib.redirect_stdout(io.StringIO()):
            return self.engine.make_move(board, [])

    def test_plays_mate_in_one(self):
        for position in MATE_IN_ONE:
            with self.subTest(position):
                board = chess.Board(position)
                self.assertTrue(mates(board, self.choose(board)))

    def test_defends_against_mate_in_one(self):
        for position in (MUST_DEFEND, flipped(MUST_DEFEND)):
            with self.subTest(position):
                board = chess.Board(position)
                self.assertFalse(allows_mate(board, self.choose(board)))

    def test_plays_mate_in_two(self):
        for fen in MATE_IN_TWO:
            for position in (fen, flipped(fen)):
                with self.subTest(position):
                    board = chess.Board(position)
                    self.assertEqual(mating_moves(board), [])
                    self.assertTrue(forces_mate_in_two(board, self.choose(board)))

    def test_mated_side_always_loses_and_a_later_mate_is_a_smaller_loss(self):
        # Fool's mate (White is mated) and its color-swapped twin (Black is mated)
        mated = 'rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3'
        for position in (mated, flipped(mated)):
            with self.subTest(position):
                board = chess.Board(position)
                self.assertTrue(board.is_checkmate())
                soon, late = (self.engine.search(3, board, float('-inf'), float('-inf'), 0, ['move'] * plies, 0, float('inf'))
                              for plies in (1, 3))
                self.assertEqual(soon, -(MATE_SCORE - 1))
                self.assertLess(soon, late)
                self.assertLess(late, -MATE_SCORE / 2)

    def test_stalemate_is_a_draw(self):
        for position in ('7k/5Q2/6K1/8/8/8/8/8 b - - 0 1', flipped('7k/5Q2/6K1/8/8/8/8/8 b - - 0 1')):
            board = chess.Board(position)
            self.assertTrue(board.is_stalemate())
            self.assertEqual(self.engine.search(3, board, float('-inf'), float('-inf'), 0, ['move'], 0, float('inf')), 0)

    def test_random_endgames(self):
        """In random small endgames: take a mate in one, and never allow one that could be avoided."""
        rng = random.Random(1)
        attack = defend = 0
        while attack < 12 or defend < 12:
            board = random_endgame(rng)
            if board is None:
                continue
            moves = list(board.legal_moves)
            if mating_moves(board):
                if attack < 12:
                    attack += 1
                    with self.subTest(board.fen(), kind='attack'):
                        self.assertTrue(mates(board, self.choose(board)))
            elif defend < 12:
                bad = [allows_mate(board, move) for move in moves]
                if any(bad) and not all(bad):
                    defend += 1
                    with self.subTest(board.fen(), kind='defend'):
                        self.assertFalse(allows_mate(board, self.choose(board)))


def random_endgame(rng):
    """Two kings and a few pieces on random squares, or None if that isn't a playable position."""
    board = chess.Board(None)
    pieces = [chess.Piece(chess.KING, chess.WHITE), chess.Piece(chess.KING, chess.BLACK)]
    for color in chess.COLORS:
        pieces += [chess.Piece(rng.choice([chess.QUEEN, chess.ROOK, chess.ROOK]), color) for _ in range(rng.randint(1, 2))]
    for square, piece in zip(rng.sample(range(64), len(pieces)), pieces):
        board.set_piece_at(square, piece)
    board.turn = rng.choice(chess.COLORS)
    return board if board.is_valid() and not board.is_game_over() else None


if __name__ == '__main__':
    unittest.main()
