import json
import re
import sqlite3
from heapq import nsmallest

import engine as e


def database(folder, name):
    if not re.fullmatch(r'[\w-][\w -]{0,31}', name) or name.upper() in {
            'CON','PRN','AUX','NUL',*(f'{s}{i}' for s in ('COM','LPT') for i in range(10))}:
        raise ValueError('Use 1–32 letters, numbers, spaces, underscores or hyphens.')
    path = folder / (name+'.db')
    if path.is_symlink():
        raise ValueError('Invalid profile path')
    db = sqlite3.connect(path,check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS games(
      id INTEGER PRIMARY KEY, model TEXT, enabled INTEGER, starter INTEGER,
      opening TEXT, winner INTEGER, remembered INTEGER DEFAULT 1,
      created TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS turns(
      game INTEGER, ply INTEGER, side INTEGER, board TEXT, dice TEXT,
      choice INTEGER, move TEXT, next_roll TEXT, PRIMARY KEY(game,ply));
    CREATE TABLE IF NOT EXISTS calls(
      game INTEGER, ply INTEGER, kind TEXT, ms INTEGER, reply TEXT, valid INTEGER);
    """)
    return History(db)


class History:
    def __init__(self, db):
        self.db = db

    def latest(self):
        return self.db.execute('SELECT * FROM games ORDER BY id DESC LIMIT 1').fetchone()

    def start(self, model, enabled):
        dice = e.roll(True)
        with self.db:
            self.db.execute('INSERT INTO games(model,enabled,starter,opening) VALUES(?,?,?,?)',
                            (model, enabled, 1 if dice[0]>dice[1] else -1, json.dumps(dice)))
        return self.latest()

    def frames(self, game):
        board = e.initial()
        side = game['starter']
        dice = json.loads(game['opening'])
        last = 'Opening roll'
        winner = None
        frames = []
        for t in self.db.execute('SELECT * FROM turns WHERE game=? ORDER BY ply',(game['id'],)):
            moves = e.legal(board,side,dice)
            if (winner or list(board)!=json.loads(t['board']) or side!=t['side'] or
                    dice!=json.loads(t['dice']) or not 0<=t['choice']<len(moves) or
                    json.dumps(moves[t['choice']])!=t['move']):
                raise ValueError('Saved turn failed replay validation')
            move = moves[t['choice']]
            frames.append(dict(board=board,side=side,dice=dice,last=last,play=e.notation(move)))
            last = ('White' if side==1 else 'Black')+' '+e.notation(move)
            board = e.advance(board,side,move)
            if e.off(board,side)==15:
                winner = side
            side, dice = -side, json.loads(t['next_roll'])
        if winner!=game['winner']:
            raise ValueError('Inconsistent game result')
        frames.append(dict(board=board,side=side,dice=dice,last=last,winner=winner))
        return frames

    def save(self, game, ply, state, choice, moves):
        board, side, dice = state['board'],state['side'],state['dice']
        if type(choice)!=int or not 0<=choice<len(moves):
            raise ValueError('Illegal turn')
        move = moves[choice]
        after = e.advance(board,side,move)
        won = e.off(after,side)==15
        following = [] if won else list(e.roll())
        with self.db:
            self.db.execute('INSERT INTO turns VALUES(?,?,?,?,?,?,?,?)',
                            (game,ply,side,json.dumps(board),json.dumps(dice),choice,
                             json.dumps(move),json.dumps(following)))
            if won:
                self.db.execute('UPDATE games SET winner=? WHERE id=?',(side,game))
        return dict(board=after,side=-side,dice=following,winner=side if won else None,
                    last=('White' if side==1 else 'Black')+' '+e.notation(move))

    def forget(self):
        with self.db:
            self.db.execute('UPDATE games SET remembered=0')

    def memory(self, board, dice, model):
        rows = self.db.execute("""SELECT board,dice,move,winner FROM turns JOIN games ON games.id=game
            WHERE side=-1 AND winner IS NOT NULL AND remembered AND model=?
            ORDER BY game DESC,ply DESC LIMIT 2000""",(model,))
        def nearby():
            for row in rows:
                if sorted(json.loads(row['dice']))==sorted(dice):
                    b = json.loads(row['board'])
                    yield sum(abs(x-y) for x,y in zip(b,board)), b, row
        return '\n'.join(f"Past black turn on {b}: {e.notation(json.loads(t['move']))}, game "
                         + ('won' if t['winner']==-1 else 'lost')
                         for _,b,t in nsmallest(2,nearby(),key=lambda x:x[0]))

    def log(self, game, ply, kind, seconds, reply, valid):
        with self.db:
            self.db.execute('INSERT INTO calls VALUES(?,?,?,?,?,?)',
                            (game,ply,kind,round(seconds*1000),reply,valid))

    def stats(self, game):
        score = [list(self.db.execute('SELECT count(*) FROM games WHERE enabled=? AND winner=?',
                                     (mode,side)).fetchone())[0]
                 for mode in (0,1) for side in (1,-1)]
        metrics = self.db.execute("""SELECT count(*),coalesce(round(avg(ms)),0),
            coalesce(sum(1-valid),0) FROM calls WHERE game=? AND kind='move'""",(game,)).fetchone()
        return dict(score=score,calls=metrics[0],latency=int(metrics[1]),invalid=metrics[2])
