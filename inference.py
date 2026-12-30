"""CPU inference only. The caller supplies unranked, validated sequences."""
import ctypes as ct
import hashlib
import os
import string
import tempfile
import time
import urllib.request
from pathlib import Path

from engine import notation, off

SHA = '4221b252fdd5fd25e15847adfeb5ee88886506ba50b8a34548374492884c2162'
SIZE = 1187801280
URL = 'https://github.com/lab0x2a/BitNet-Backgammon/releases/download/weights-v1/weights.dat'
MODEL = 'microsoft/bitnet-b1.58-2B-4T-gguf/i2_s@' + SHA
GUIDE = ('You play black in backgammon. Bear off all 15 before white. '
         'Black moves up to 24, white down to 1. Enter from bar first. '
         'One checker can be hit, two or more block. Home is 19-24 for black. '
         'Choose your own strategy.')


def weights(folder, progress):
    path = folder / 'weights.dat'
    if path.exists():
        progress('Verifying weights.dat')
        with path.open('rb') as f:
            if path.stat().st_size != SIZE or hashlib.file_digest(f,'sha256').hexdigest() != SHA:
                raise ValueError('Wrong weights.dat. Replace it with the verified weights-v1 file.')
        return path
    progress('Downloading weights.dat')
    digest = hashlib.sha256()
    count = 0
    with tempfile.NamedTemporaryFile(dir=folder, suffix='.part', delete=False) as tmp:
        part = Path(tmp.name)
    try:
        with urllib.request.urlopen(URL, timeout=60) as src, part.open('wb') as dest:
            while chunk := src.read(1024*1024):
                count += len(chunk)
                if count > SIZE:
                    raise ValueError('Oversized download')
                digest.update(chunk)
                dest.write(chunk)
                progress(f'Downloading weights.dat · {100*count//SIZE}%')
        if count != SIZE or digest.hexdigest() != SHA:
            raise ValueError('Downloaded weights failed verification')
        part.rename(path)
    finally:
        part.unlink(missing_ok=True)
    return path


class Native:
    def __init__(self, path):
        dll = Path(__file__).with_name('opponent.dll')
        if not dll.exists():
            dll = dll.parent / '.build/out/runtime/opponent.dll'
        self.lib = ct.CDLL(str(dll))
        if self.lib.start_model(bytes(path.as_posix(), 'utf8'), min(6, os.cpu_count() or 2)):
            raise RuntimeError('bitnet.cpp could not load weights.dat')

    def __call__(self, prompt, count):
        buf = ct.create_string_buffer(8192)
        text = 'Human: ' + prompt + '\n\nBITNETAssistant: '
        code = self.lib.generate(text.encode(), count, buf, len(buf))
        if code:
            raise RuntimeError(f'bitnet.cpp decode error {code}')
        return buf.value.decode(errors='replace').strip()


def position(board):
    pieces = ' '.join(f'{i}:{n:+}' for i,n in enumerate(board) if n)
    return f'Point:count (+white -black, 0/25 bars) {pieces}. Off white {off(board,1)}, black {off(board,-1)}.'


class Player:
    def __init__(self, generate, log):
        self.generate = generate
        self.log = log

    def ask(self, prompt, count, kind):
        valid = string.ascii_uppercase[:count]
        for _ in range(3):
            start = time.perf_counter()
            try:
                reply = self.generate(prompt, count)
            except Exception as exc:
                self.log(kind, time.perf_counter()-start, str(exc), False)
                raise
            ok = bool(reply) and (not count or (len(reply)==1 and reply in valid))
            self.log(kind, time.perf_counter()-start, reply, ok)
            if ok:
                return reply
            prompt += '\nInvalid reply. Give one ID from '+valid if count else '\nEmpty reply. Answer in words.'
        raise ValueError('BitNet returned three invalid replies. No decision accepted.')

    def choose(self, board, dice, moves, memory):
        base = f'{GUIDE}\n{position(board)}\nRoll {dice}. {memory}\n'
        pool = list(enumerate(moves))
        depth = 0
        # Use a prefix tree for large rolls. Every leaf is a full engine ID.
        while len(pool)>26:
            keys = list(dict.fromkeys(m[depth] for _,m in pool))
            if len(keys)>1:
                options = [notation((step,)) for step in keys]
                selected = self.pick(base+'Already played '+notation(pool[0][1][:depth])+
                                     '. Select next step of a legal sequence.', options)
                pool = [(i,m) for i,m in pool if m[depth]==keys[selected]]
            depth += 1
        return pool[self.pick(base+'Select one complete legal turn.', [notation(m) for _,m in pool])][0]

    def pick(self, prompt, options):
        menu = '\n'.join(f'{c} {m}' for c,m in zip(string.ascii_uppercase,options))
        answer = self.ask(prompt+' Reply with its letter ID only.\n'+menu, len(options), 'move')
        return ord(answer)-65

    def chat(self, board, last, message, recent=()):
        prompt = (f'Backgammon. My white checkers off: {off(board,1)}. '
                  f'Your black checkers off: {off(board,-1)}. Last turn: {last}.\n'
                  + dialogue(recent)+'\nAnswer me briefly: '+message)
        return self.ask(prompt,0,'chat').lstrip(': ').strip()

    def banter(self, before, after, recent, used):
        lines = [s for s in reactions(before,after) if s not in used]
        if not lines:
            return ''
        options = ['Stay silent',*lines]
        menu = '\n'.join(f'{k} {v}' for k,v in zip(string.ascii_uppercase,options))
        prompt = ('You play black. Pick a fitting playful response or stay silent. '
                  f'Last turn: {after["last"]}. Roll: {before["dice"]}.\n'
                  +dialogue(recent)+'\n'+menu)
        choice = self.ask(prompt,len(options),'banter')
        return '' if choice=='A' else options[ord(choice)-65]


def dialogue(recent):
    return '\n'.join(f'{who}: {line[:100]}' for who,line in recent[-4:])


def reactions(before,after):
    """Only offer remarks whose premise follows from the committed turn."""
    b, a, side = before['board'], after['board'], before['side']
    mine = side == -1
    if after['winner']:
        return (['That last checker took its sweet time. Rematch?', 'I got all fifteen out! Another round?']
                if mine else ['You beat me to the last checker. Well played!', 'All fifteen! Can I get a rematch?'])
    lines = []
    if a==b:
        return (["You're really making me sit this one out?", "No way through. Your turn!"]
                if mine else ['No moves? I’ll take it from here.', 'You can have the dice back in a moment.'])
    if abs(a[25 if mine else 0])>abs(b[25 if mine else 0]):
        lines += (['How’s the view from the bar?', 'I saved you a seat at the bar.']
                  if mine else ['Hey, I was using that checker!', 'You sent me back to the bar? Rude.'])
    if abs(a[0 if mine else 25])<abs(b[0 if mine else 25]):
        lines += (['Miss me? I’m back on the board.','Found a way in!']
                  if mine else ['Back already? That was a short visit.', 'I left you a gap, didn’t I?'])
    n = off(a,side)-off(b,side)
    if n:
        left = 15-off(a,side)
        lines += ([f'I’ve got {left} left. Are you counting too?', 'One step closer to an empty board!']
                  if mine else [f'Only {left} left? I’d better hurry.', 'Hey, slow down with that bear-off!'])
        if n>1:
            lines.append(f'{n} off in one turn! '+('Your move.' if mine else 'Give me a chance!'))
    x,y = before['dice']
    if x==y:
        lines += ([f'Double {x}s! I could get used to that.','Four moves to play with? Yes please.']
                  if mine else [f'Double {x}s? Where do I order those?', 'Save some doubles for me!'])
    return lines

