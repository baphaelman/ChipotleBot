# ChipotleBot
<img width="1466" alt="Screenshot 2025-04-09 at 3 13 30 PM" src="https://github.com/user-attachments/assets/b0135557-57b1-45c1-8450-56cf889c6af3" />

A chessbot that will hopefully beat a friend of mine and win me two Chipotle meals (update--ChipotleBot has been bested. But their legacy will continue!). Made using the [python chess library](https://python-chess.readthedocs.io/en/latest/) and HEAVILY inspired by [Sebastian Lague's amazing videos on chessbots](https://www.youtube.com/playlist?list=PLFt_AvWsXl0cvHyu32ajwh2qU1i6hl77c).

## How To Use
1. From this folder, run ```pip install -r requirements.txt``` once, then ```python3 src/app.py```
2. In a separate terminal window, cd into dev/vite-project, run ```npm install``` once, then ```npm run dev``` (you will need to have npm installed)
3. Open the localhost link provided and do your best!

To run the tests: ```python3 -m unittest discover -s Tests```

## So Far
- Implemented minimax search algorithm with alpah-beta pruning
- Considered piece positioning in evaluation with piece-square tables (copied from [Chess Programming Wiki](https://www.chessprogramming.org/Simplified_Evaluation_Function))
- Basic quiescent search

## To Do
- Lookup table for positions already searched
- Making the most of alpha-beta pruning by ordering moves before searching them
- More intricate piece-square tables (king start vs. endgame)
