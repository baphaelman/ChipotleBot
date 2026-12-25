import './Square.css'

const Square = ({ tile, color, piece, pieceColor, startingSquare, setStartingSquare, onRelease, isPicked, isDragging, setIsDragging, isHighlighted, selected, setSelected, setDraggingPiece, hasMouseMoved }) => {
    let sprite = null;
    if (piece != null && pieceColor != null) {
        sprite = pieceColor === 'white' ? piece.white_sprite : piece.black_sprite;
    }

    const handleSelection = () => {
        if (selected.includes(tile)) {
            setSelected(selected.filter((selectedTile) => selectedTile !== tile));
        } else {
            setSelected([...selected, tile]);
        }
    }

    return (
        <div
            className={`square
                ${color}
                ${piece ? 'pieceful' : ''}
                ${isDragging ? 'dragging' : ''}
                ${isHighlighted || isPicked ? 'highlighted' : ''}
                ${selected.includes(tile) ? 'selected' : ''}`
            }
            onMouseDown={() => {
                setStartingSquare(tile);
                if (piece) {
                    setDraggingPiece(sprite);
                    setIsDragging(true);
                    }
            }}
            onMouseUp={() => {
                onRelease(tile, pieceColor === 'white');
                setIsDragging(false);
                setDraggingPiece(null);
            }}
            onContextMenu={(e) => {
                e.preventDefault(); // Prevent the default context menu from appearing
                handleSelection(); // Call the selection handler
            }}
        >
            {piece && (!(startingSquare === tile) || !hasMouseMoved) && <img src={sprite} alt="chess piece" />}
        </div>
    )
}

export default Square