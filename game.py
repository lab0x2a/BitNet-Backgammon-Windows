from pathlib import Path
import engine as e
import history
import inference as ai


class Table:
    def __init__(self, folder, native):
        self.folder = Path(folder)
        self.native = native
        self.h = None
        self.messages = []

    def profiles(self):
        return sorted(p.stem for p in self.folder.glob('*.db') if p.is_file())

    def open(self, name, enabled, length=1):
        profile = history.database(self.folder,name)
        try:
            latest = profile.latest() or profile.start(ai.MODEL,enabled,length)
            frames = profile.frames(latest)
        except Exception:
            profile.db.close()
            raise
        if self.h:
            self.h.db.close()
        self.h = profile
        self.name = name
        self.game = latest
        self.timeline = frames[:-1]
        self.last_banter = -3
        self.used_lines = set()
        self.state = frames[-1]
        self.ply = len(frames)-1
        self.messages = []
        self.player = ai.Player(self.native, self.log)

    def log(self,*args):
        self.h.log(self.game['id'],self.ply,*args)

    def moves(self):
        s = self.state
        return [] if s['winner'] else e.legal(s['board'],s['side'],s['dice'])

    def message(self, message=None):
        if message is None and self.ply-self.last_banter<3:
            return
        recent = self.messages[-4:]
        if message:
            self.messages.append(['You',message])
        try:
            if message is None:
                reply = self.player.banter(self.timeline[-1],self.state,recent,self.used_lines,self.h.match(self.game))
            else:
                context = ai.turn_facts(self.timeline[-1],self.state,self.h.match(self.game)) if self.timeline else ''
                reply = self.player.chat(self.state['board'],self.state['last'],message,recent,context)
            if reply:
                self.messages.append(['BitNet',reply])
                if message is None:
                    self.last_banter = self.ply
                    self.used_lines.add(reply)
        except Exception as err:
            self.messages.append(['Chat error',str(err)])

    def play(self, choice, banter):
        moves = self.moves()
        if not moves:
            raise ValueError('Game over')
        s = self.state
        if s['side']==-1:
            if choice is not None:
                raise ValueError('Black selects its own move')
            memory = self.h.memory(s['board'],s['dice'],ai.MODEL) if self.game['enabled'] else ''
            choice = 0 if moves==[()] else self.player.choose(s['board'],s['dice'],moves,memory)
        self.state = self.h.save(self.game['id'],self.ply,s,choice,moves)
        self.timeline.append(dict(s,play=e.notation(moves[choice]),steps=moves[choice]))
        self.ply += 1
        if banter:
            self.message()

    def request(self, data):
        action = data['action']
        enabled = bool(data.get('enabled',True))
        if action=='open':
            self.open(data['name'].strip(),enabled,data.get('length',1))
        elif action=='profiles':
            return dict(profiles=self.profiles())
        elif not self.h or data.get('version')!=self.version():
            raise ValueError('Table changed. Reopen your profile.')
        elif action=='play':
            self.play(data.get('choice'),data.get('banter'))
        elif action=='chat':
            msg = data['message'].strip()
            if not msg or len(msg)>180:
                raise ValueError('Send 1–180 characters')
            self.message(msg)
        elif action=='forget':
            self.h.forget()
        elif action=='new':
            if not self.state['winner']:
                raise ValueError('Finish this game first')
            match = self.h.match(self.game)
            if match['finished']:
                self.h.start(ai.MODEL,enabled,data.get('length',1))
            else:
                self.h.start(ai.MODEL,self.game['enabled'],match['length'],self.game['match_id'])
            self.open(self.name,enabled)
        elif action=='replay':
            game = self.h.db.execute('SELECT * FROM games WHERE winner IS NOT NULL ORDER BY id DESC LIMIT 1').fetchone()
            return dict(frames=self.h.frames(game or self.game))
        else:
            raise ValueError('Unknown action')
        return dict(**self.state,**self.h.stats(self.game['id']),version=self.version(),
                    name=self.name,enabled=self.game['enabled'],ply=self.ply,
                    moves=self.moves() if self.state['side']==1 else [],
                    match=self.h.match(self.game),points=self.h.latest()['points'],
                    timeline=self.timeline,messages=self.messages[-40:])

    def version(self):
        return [self.name,self.game['id'],self.ply]
