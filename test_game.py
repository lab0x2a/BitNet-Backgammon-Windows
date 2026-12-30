import hashlib
import io
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import patch

import engine as e
import history
import inference as ai
from game import Table


def board(points):
    return tuple(points.get(i,0) for i in range(26))


class Rules(unittest.TestCase):
    def test_equivalent_bear_off_orders_and_reactions(self):
        b=board({1:7,2:3,18:-3,19:-3,20:-2,21:-1,22:-3,23:-1,24:-2})
        moves=e.legal(b,1,[2,6])
        self.assertEqual([e.notation(m) for m in moves],['2/off 2/off']*2)
        after=e.advance(b,1,moves[0])
        self.assertEqual(after,e.advance(b,1,moves[1]))
        self.assertEqual(e.off(after,1),7)
        before=dict(board=b,side=1,dice=[2,6])
        state=dict(board=after,winner=None,last='White 2/off 2/off')
        prompts=[]
        def select(prompt,count):
            prompts.append(prompt)
            return 'B'
        player=ai.Player(select,lambda *args:None)
        line=player.banter(before,state,[['You','Feeling lucky?']],set())
        self.assertIn('8 left',line)
        self.assertIn('Feeling lucky?',prompts[0])
        self.assertNotEqual(line,player.banter(before,state,[],{line}))
        self.assertNotIn(line,prompts[-1])
        self.assertFalse(player.banter(before,state,[],set(ai.reactions(before,state))))

    def test_opening_ties(self):
        with patch('engine.randbelow', side_effect=[2,2,0,5]):
            self.assertEqual(e.roll(True),(1,6))

    def test_opening_counts(self):
        self.assertEqual(len({e.advance(e.initial(),1,m) for m in e.legal(e.initial(),1,(3,1))}),16)
        for a in range(1,7):
            for b in range(1,7):
                moves=e.legal(e.initial(),1,(a,b))
                self.assertEqual(len(moves),len(set(moves)))
                self.assertTrue(all(len(m)==(4 if a==b else 2) for m in moves))
                mirrored={tuple((25-x,25-y,d) for x,y,d in m) for m in moves}
                self.assertEqual(mirrored,set(e.legal(e.initial(),-1,(a,b))))

    def test_bar_and_hit(self):
        b=board({25:1,24:-2,23:-1,8:1})
        moves=e.legal(b,1,[1,2])
        self.assertEqual(len(moves),2)
        for move in moves:
            self.assertEqual(move[0],(25,23,2))
            self.assertEqual(e.advance(b,1,move)[0],-1)
        self.assertEqual(e.legal(board({0:-1,1:2,2:2}),-1,[1,2]),[()])

    def test_maximum_dice_then_higher(self):
        self.assertEqual(e.legal(board({2:1}),1,(1,2)),[((2,1,1),(1,0,2))])
        self.assertEqual(e.legal(board({1:1}),1,(1,6)),[((1,0,6),)])
        self.assertEqual(e.legal(board({25:1,22:-2}),1,(1,2)),[((25,23,2),)])

    def test_bearing_off(self):
        self.assertEqual(list(e.steps(board({7:1,3:1}),1,5)),[(7,2,5)])
        self.assertEqual(list(e.steps(board({4:1,2:1}),1,6)),[(4,0,6)])
        b=board({21:-1,24:-1})
        m=e.legal(b,-1,(4,4))
        self.assertEqual(m,[((21,25,4),(24,25,4))])
        self.assertEqual(e.off(e.advance(b,-1,m[0]),-1),15)

    def test_blocked_doubles(self):
        self.assertEqual(e.legal(board({8:1,2:-2}),1,(2,2)),[((8,6,2),(6,4,2))])


class Local(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def test_verification(self):
        data=b'official fixture'
        with patch.multiple(ai,SIZE=len(data),SHA=hashlib.sha256(data).hexdigest()), patch(
                'urllib.request.urlopen',side_effect=[io.BytesIO(b'bad'),io.BytesIO(data)]) as get:
            with self.assertRaises(ValueError):
                ai.weights(self.root,print)
            self.assertFalse(list(self.root.iterdir()))
            path=ai.weights(self.root,print)
            self.assertEqual(ai.weights(self.root,print),path)
            path.write_bytes(b'x'*len(data))
            with self.assertRaises(ValueError):
                ai.weights(self.root,print)
            self.assertEqual(get.call_count,2)

    def test_fixed_dice_replay_restart_and_reset(self):
        table=Table(self.root,lambda prompt,count:'A')
        self.assertFalse(table.profiles())
        rng=random.Random(123)
        with patch('engine.randbelow',side_effect=lambda n:rng.randrange(n)):
            table.open('Test',False)
            frames=[]
            for _ in range(500):
                frames.append(table.state)
                if table.state['winner']:
                    break
                table.play(0 if table.state['side']==1 else None,False)
        self.assertIn(table.state['winner'],[-1,1])
        table.h.db.close()
        with patch('engine.roll',side_effect=AssertionError):
            table.open('Test',True)
            self.assertEqual(table.state,frames[-1])
            self.assertEqual([dict(f,winner=f.get('winner')) for f in frames],
                [{k:v for k,v in dict(f,winner=f.get('winner')).items() if k!='play'}
                 for f in table.h.frames(table.game)])
        h=table.h
        self.addCleanup(h.db.close)
        self.assertEqual(sum(h.stats(1)['score'][:2]),1)
        black=next(f for f in frames if f['side']==-1)
        args=black['board'],black['dice'],ai.MODEL
        self.assertIn('Past black',h.memory(*args))
        h.forget()
        self.assertFalse(h.memory(*args))
        self.assertEqual(h.frames(table.game)[-1],table.state)
        h.db.execute('UPDATE turns SET choice=-1 WHERE ply=1')
        with self.assertRaises(ValueError):
            h.frames(table.game)

    def test_invalid_retries_and_input(self):
        prompts=[]
        def invalid(p,count):
            prompts.append(p)
            return 'ZZ'
        t=Table(self.root,invalid)
        with patch('engine.roll',return_value=(1,6)):
            t.open('Test',True)
        self.addCleanup(t.h.db.close)
        with self.assertRaises(ValueError):
            t.play(0,False)
        with self.assertRaises(ValueError):
            t.play(None,False)
        self.assertIn('Invalid reply',prompts[1])
        self.assertEqual(t.h.stats(1)['invalid'],3)
        self.assertEqual(t.ply,0)
        self.assertEqual(t.state['board'],e.initial())

    def test_isolation(self):
        with self.assertRaises(ValueError):
            history.database(self.root,'../Test')
        t=Table(self.root,None)
        with patch('engine.roll',return_value=(6,1)):
            t.open('One',True)
            for choice in (-1,None,True,1000):
                with self.assertRaises(ValueError):
                    t.play(choice,False)
            t.play(0,False)
            t.open('Two',False)
            self.assertEqual(t.ply,0)
            t.open('One',False)
            self.assertEqual(t.ply,1)
            self.assertEqual(t.game['enabled'],1)
        t.h.db.close()


if __name__=='__main__':
    unittest.main()
