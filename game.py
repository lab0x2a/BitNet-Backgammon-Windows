"""Windows player files and the browser protocol for one local Core table."""
from pathlib import Path
import re

from bitnet_backgammon_core import SQLiteStore, Table
from inference import MODEL


class PlayerStore(SQLiteStore):
    """Keep local experience retrieval independent of training contributions."""
    supports_training = False


def profile_path(folder, name):
    if not re.fullmatch(r'[\w-][\w -]{0,31}', name) or name.upper() in {
            'CON','PRN','AUX','NUL',*(f'{s}{i}' for s in ('COM','LPT') for i in range(10))}:
        raise ValueError('Use 1–32 letters, numbers, spaces, underscores or hyphens.')
    path = folder / (name+'.db')
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError('Invalid profile path')
    return path


class Session:
    def __init__(self, folder, generate):
        self.folder = Path(folder)
        self.generate = generate
        self.store = self.table = None

    def close(self):
        if self.store is not None:
            self.store.close()
            self.store = self.table = None

    def open(self, name, enabled, length=1, match_mode='games'):
        store = PlayerStore(profile_path(self.folder, name))
        try:
            table = Table(store, self.generate, MODEL, experience_enabled=enabled,
                          training_enabled=False, length=length, match_mode=match_mode)
        except Exception:
            store.close()
            raise
        self.close()
        self.name, self.store, self.table = name, store, table

    def version(self):
        return [self.name, self.table.game['id'], self.table.ply]

    def request(self, data):
        action = data['action']
        enabled = bool(data.get('enabled',True))
        match_mode = data.get('match_mode','games')
        if action=='profiles':
            return dict(profiles=sorted(p.stem for p in self.folder.glob('*.db')
                                        if p.is_file() and not p.is_symlink()))
        if action=='open':
            self.open(data['name'].strip(),enabled,data.get('length',1),match_mode)
        elif self.table is None or data.get('version')!=self.version():
            raise ValueError('Table changed. Reopen your profile.')
        elif action=='play':
            self.table.play(data.get('choice'), banter=data.get('banter',False))
        elif action=='chat':
            self.table.chat(data['message'])
        elif action=='forget':
            self.table.forget()
        elif action=='endMatch':
            # Start a separate match. Core excludes unfinished games from scores and experience.
            if self.table.h.match(self.table.game)['finished']:
                raise ValueError('Match already finished')
            self.table.h.start(MODEL,enabled,data['length'],match_mode=match_mode,
                               training_enabled=False)
            self.table.resume()
        elif action=='new':
            self.table.new(experience_enabled=enabled,training_enabled=False,
                           length=data.get('length',1),match_mode=match_mode)
        elif action=='replay':
            return dict(frames=self.table.replay())
        else:
            raise ValueError('Unknown action')
        return dict(self.table.snapshot(), name=self.name, version=self.version())
