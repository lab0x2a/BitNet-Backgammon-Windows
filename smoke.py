"""Opt-in integration test. Simulate human inputs in a temporary profile only."""
import random
import tempfile
from pathlib import Path
import engine as e
import inference as ai
import history

def run(folder):
    native = ai.Native(ai.weights(folder,print))
    with tempfile.TemporaryDirectory() as tmp:
        h = history.database(Path(tmp),'Test')
        game = h.start(ai.MODEL,False)
        state = h.frames(game)[0]
        rng = random.Random(45)
        for ply in range(500):
            player = ai.Player(native,lambda *args:h.log(game['id'],ply,*args))
            b,s,d = state['board'],state['side'],state['dice']
            moves = e.legal(b,s,d)
            if s==-1 and moves!=[()]:
                idx = player.choose(b,d,moves,'')
            else:
                idx = rng.randrange(len(moves))
            state = h.save(game['id'],ply,state,idx,moves)
            print(ply,s,d,len(moves),idx,state['last'],h.stats(game['id']),flush=True)
            if ply==1:
                print(player.chat(state['board'],state['last'],'Hello, what are we playing?'),flush=True)
            if state['winner']:
                assert h.frames(h.latest())[-1]==state
                print('Verified winner',state['winner'])
                h.db.close()
                return
        raise AssertionError('No winner')

if __name__=='__main__':
    run(Path(__file__).resolve().parent)
