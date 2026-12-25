"""Faster stand-ins for the engine's most repeated questions, used only by the version that runs in the browser.

Each one gives exactly the same answer as the original (Tests/test_speedups.py compares them), so the bot plays the
same moves, just sooner. The engine in src/ doesn't use this file.
"""
import chess
from Evaluator import Evaluator
from MoveMaker import MoveMaker
from piece_weights import black_weights, white_weights

WEIGHT = [0, *Evaluator.evals, Evaluator.string_to_weight['K']] # by piece type
SLIDING_LINES = [chess.BB_DIAG_ATTACKS[s][0] | chess.BB_RANK_ATTACKS[s][0] | chess.BB_FILE_ATTACKS[s][0] for s in chess.SQUARES]

_slow_gives_check = chess.Board.gives_check


def gives_check(board, move):
    """Looks out from the enemy king instead of playing the move and taking it back."""
    start, end = move.from_square, move.to_square
    piece = board.piece_type_at(start)
    us = board.turn
    king = board.king(not us)
    if king is None or piece is None or move.promotion or piece == chess.KING or (piece == chess.PAWN and end == board.ep_square):
        return _slow_gives_check(board, move)

    if piece == chess.PAWN:
        if chess.BB_PAWN_ATTACKS[us][end] >> king & 1:
            return True
    elif piece == chess.KNIGHT:
        if chess.BB_KNIGHT_ATTACKS[end] >> king & 1:
            return True

    lines = SLIDING_LINES[king]
    from_bb, to_bb = chess.BB_SQUARES[start], chess.BB_SQUARES[end]
    slides = piece in (chess.BISHOP, chess.ROOK, chess.QUEEN)
    if not lines & from_bb and not (slides and lines & to_bb):
        return False

    occupied = (board.occupied & ~from_bb) | to_bb
    mine = board.occupied_co[us] & ~from_bb
    diagonal = (board.bishops | board.queens) & mine
    straight = (board.rooks | board.queens) & mine
    if piece in (chess.BISHOP, chess.QUEEN):
        diagonal |= to_bb
    if piece in (chess.ROOK, chess.QUEEN):
        straight |= to_bb
    if diagonal and chess.BB_DIAG_ATTACKS[king][chess.BB_DIAG_MASKS[king] & occupied] & diagonal:
        return True
    return bool(straight and (chess.BB_RANK_ATTACKS[king][chess.BB_RANK_MASKS[king] & occupied]
                              | chess.BB_FILE_ATTACKS[king][chess.BB_FILE_MASKS[king] & occupied]) & straight)


def is_game_over(board, *, claim_draw=False):
    if claim_draw:
        return board.outcome(claim_draw=True) is not None
    for _ in board.generate_legal_moves():
        break
    else:
        return True
    if not (board.pawns or board.rooks or board.queens) and board.is_insufficient_material():
        return True
    # a position can't come up five times in fewer than 16 quiet half-moves
    return board.halfmove_clock >= 16 and (board.is_seventyfive_moves() or board.is_fivefold_repetition())


def _tables(weights):
    return [None] + [[WEIGHT[i] + weights[i][s] for s in chess.SQUARES] for i in range(1, 6)]


TABLES = {chess.WHITE: _tables(white_weights), chess.BLACK: _tables(black_weights)}
_seen = {(color, i): {} for color in chess.COLORS for i in range(1, 6)}


def _side(color, board):
    own = board.occupied_co[color]
    total = 0
    for i, pieces in enumerate((board.pawns, board.knights, board.bishops, board.rooks, board.queens), 1):
        pieces &= own
        if pieces:
            seen = _seen[color, i]
            value = seen.get(pieces)
            if value is None:
                table = TABLES[color][i]
                value = seen[pieces] = sum(table[s] for s in chess.scan_forward(pieces))
            total += value
    return total


def evaluate(self, board):
    return _side(board.turn, board) - _side(not board.turn, board)


def order_moves(self, moves, board):
    enemy_pawns = board.pawns & board.occupied_co[not board.turn]
    pawn_reach = chess.BB_PAWN_ATTACKS[board.turn]
    scores = {}
    for move in moves:
        score = 0
        if board.is_capture(move):
            taken = board.piece_type_at(move.to_square) or chess.PAWN # nothing there: en passant
            score = WEIGHT[taken] - WEIGHT[board.piece_type_at(move.from_square)]
        if gives_check(board, move):
            score += 3
        if pawn_reach[move.to_square] & enemy_pawns:
            score -= 5
        scores[move] = score
    return sorted(moves, key=scores.__getitem__, reverse=True)


def install():
    chess.Board.gives_check = gives_check
    chess.Board.is_game_over = is_game_over
    Evaluator.evaluate = evaluate
    MoveMaker.order_moves = order_moves
