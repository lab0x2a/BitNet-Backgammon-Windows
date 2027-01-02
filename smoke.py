"""Opt-in real CPU game with simulated white inputs in a temporary profile."""
import random
import tempfile
from pathlib import Path

from bitnet_backgammon_core import Table
from game import PlayerStore, Session
import inference as ai


def table_talk(folder, generate, side, message='You: How is the race going?'):
    """Exercise the Windows request/response path in a disposable match."""
    prompts = []

    def observe(prompt, count):
        if not count:
            prompts.append(prompt)
        return generate(prompt, count)

    session = Session(folder, observe)
    try:
        start = session.request(dict(action='open', name='Talk', length=3, enabled=False))
        # Give White a one-point lead before the asymmetric bear-off race.
        session.table.state.update(board=(0, 1) + (0,)*22 + (-9, 0), side=1, dice=[2, 3])
        won = session.request(dict(action='play', version=start['version'], choice=0))
        game = session.request(dict(action='new', version=won['version']))
        session.table.state.update(board=(0, 5) + (0,)*22 + (-9, 0), side=side, dice=[2, 3])
        turn = session.request(dict(action='play', version=game['version'],
                                    choice=0 if side == 1 else None, banter=True))
        taunt_calls = len(prompts)
        chat = session.request(dict(action='chat', version=turn['version'], message=message))
        actor = 'Human (White)' if side == 1 else 'BitNet (Black)'
        remaining = (9, 3) if side == 1 else (7, 5)
        assert 0 < taunt_calls < len(prompts)
        # Factual replies use a focused prompt instead of the entire turn summary.
        for prompt in prompts[:taunt_calls]:
            assert f'{actor} rolled 2 and 3.' in prompt
            assert f'{actor} bore off 2' in prompt
            assert 'Match points: BitNet (Black) 0, Human (White) 1.' in prompt
            assert 'Checkers remaining: BitNet (Black) %d, Human (White) %d.' % remaining in prompt
        taunts = turn['messages']
        replies = chat['messages']
        assert replies[:len(taunts)+1] == taunts + [['You', message]]
        direct = replies[len(taunts)+1:]
        assert len(taunts) <= 1 and len(direct) <= 1
        for who, line in taunts + direct:
            assert who == 'BitNet' and len(line.splitlines()) == 1
            assert not line.lower().startswith(('you:', 'white:', 'human:', 'human (white):'))
        return taunts, direct
    finally:
        session.close()


def run(folder):
    native = ai.Native(ai.weights(folder,print))
    for side in (1, -1):
        with tempfile.TemporaryDirectory() as tmp:
            question = 'Last roll?' if side == 1 else 'Score?'
            taunts, direct = table_talk(Path(tmp), native, side, question)
            print('Table talk after', 'White' if side == 1 else 'Black',
                  'taunt', taunts, question, direct, flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        store = PlayerStore(Path(tmp)/'Test.db')
        try:
            table = Table(store, native, ai.MODEL, experience_enabled=False, training_enabled=False)
            rng = random.Random(45)
            for ply in range(500):
                state = table.state
                side = state['side']
                moves = table.moves()
                table.play(rng.randrange(len(moves)) if side==1 else None)
                print(ply, side, state['dice'], len(moves), table.state['last'],
                      table.h.stats(table.game['id']), flush=True)
                if ply==1:
                    table.chat('Hello, what are we playing?')
                    print(table.messages[-1],flush=True)
                if table.state['winner']:
                    assert table.replay()[-1]==table.state
                    print('Verified winner',table.state['winner'])
                    return
            raise AssertionError('No winner')
        finally:
            store.close()


if __name__=='__main__':
    run(Path(__file__).resolve().parent)
