"""Opt-in real CPU game with simulated white inputs in a temporary profile."""
import random
import tempfile
from pathlib import Path

from bitnet_backgammon_core import Table
from game import PlayerStore
import inference as ai


def run(folder):
    native = ai.Native(ai.weights(folder,print))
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
