import hashlib
import io
import json
import threading
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import call, patch

from bitnet_backgammon_core import engine as e, Player
import app
import inference as ai
from game import Session


def board(points):
    return tuple(points.get(i,0) for i in range(26))


class MoveMenu(unittest.TestCase):
    def test_all_original_ids_reachable_with_28_first_steps(self):
        position = board({**dict.fromkeys(range(1,16), -1), 16:5, 20:5, 22:5})
        dice = (1,2)
        moves = e.legal(position, -1, dice)
        self.assertEqual(len(moves), 367)
        self.assertEqual(len({turn[0] for turn in moves}), 28)
        self.assertEqual(moves[366], ((15,17,2),(17,18,1)))
        # Respond using only the displayed menu. Never rely on Core's internal indices.
        for original_id, turn in enumerate(moves):
            with self.subTest(original_id=original_id):
                labels = iter([f'Die {turn[0][2]}', e.notation(turn[:1]), e.notation(turn)])

                def select(prompt, count):
                    self.assertTrue(1 <= count <= 26)
                    menu = prompt.split('Reply with its letter ID only.\n')[-1].splitlines()
                    self.assertEqual(len(menu), count)
                    self.assertEqual([row[:2] for row in menu], [chr(65+i)+' ' for i in range(count)])
                    index = [row[2:] for row in menu].index(next(labels))
                    return menu[index][0]

                chosen = Player(select, lambda *args: None).choose(position, dice, moves, '')
                self.assertEqual(chosen, original_id)
                self.assertIsNone(next(labels, None))


class TableTalk(unittest.TestCase):
    def test_windows_messages_after_both_sides_move(self):
        from smoke import table_talk
        cases = [
            (['You: Nice try, but I will be back!'] * 4, [], []),
            (['My turn!\nHuman (White): No!'] * 4, [], []),
            (['PASS', '[silent]'], [], []),
            (['BitNet (Black) 0, Human (White) 1'] * 4, [], []),
            (['I rolled 4 and 5.'] * 4, [], []),
            (['You rolled well!', 'You gave me quite a race.'],
             [['BitNet', 'You rolled well!']], [['BitNet', 'You gave me quite a race.']]),
            (['White: I won!', 'You nearly had me.', 'You: I did!', 'I am still here.'],
             [['BitNet', 'You nearly had me.']], [['BitNet', 'I am still here.']]),
        ]
        for side in (1, -1):
            for answers, taunts, direct in cases:
                with self.subTest(side=side, answers=answers), tempfile.TemporaryDirectory() as tmp:
                    lines = iter(answers)
                    def generate(prompt, count):
                        return 'A' if count else next(lines)
                    self.assertEqual(table_talk(Path(tmp), generate, side), (taunts, direct))
                    self.assertIsNone(next(lines, None))


    def test_factual_replies_use_live_windows_state(self):
        from smoke import table_talk
        for side, actor, other, black, white in [
            (1, 'You', 'I', 9, 3), (-1, 'I', 'You', 7, 5)
        ]:
            for question, wrong, right in [
                ('Last roll?', f'{other} rolled 2 and 3.', f'{actor} rolled 2 and 3.'),
                ('Score?', 'I have 1 point and you have 0.', 'I have 0 points and you have 1.'),
                ('Checkers left?', f'I have {white} checkers left and you have {black}.',
                 f'I have {black} checkers left and you have {white}.'),
                ('Whose turn?', f'{actor} move next.', f'{other} move next.'),
            ]:
                with self.subTest(side=side, question=question), tempfile.TemporaryDirectory() as tmp:
                    lines = iter(['BitNet (Black) rolled 4 and 5.', 'PASS', wrong, right])
                    def generate(prompt, count):
                        return 'A' if count else next(lines)
                    self.assertEqual(table_talk(Path(tmp), generate, side, question),
                                     ([], [['BitNet', right]]))
                    self.assertIsNone(next(lines, None))

    def test_unverified_score_stays_unanswered(self):
        from smoke import table_talk
        with tempfile.TemporaryDirectory() as tmp:
            def generate(prompt, count):
                return 'I have 9 points and you have 6.'
            self.assertEqual(table_talk(Path(tmp), generate, 1, 'Score?'), ([], []))


class Chat(unittest.TestCase):
    def reply(self, *answers):
        self.prompts = []
        replies = iter(answers)
        def generate(prompt,count):
            self.assertEqual(count,0)
            self.prompts.append(prompt)
            return next(replies)
        return Player(generate,lambda *args:None).chat(
            e.initial(),'Black 5/9 19/22',"don't be so sure",
            [('BitNet',"Looks like even the gods aren't on your side today.")])

    def test_short_and_similar_replies(self):
        for answer in ('Really?', 'Looks like even I underestimated you.'):
            self.assertEqual(self.reply(answer),answer)
            self.assertEqual(len(self.prompts),1)

    def test_echo_retries_with_new_context(self):
        self.assertEqual(self.reply("Don't be so sure!",'We shall see.'),'We shall see.')
        self.assertNotEqual(*self.prompts)
        self.assertIn("don't be so sure",self.prompts[1])
        self.assertEqual(self.reply("Don't be so sure!", "don't be so sure"),'')

    def test_runtime_errors_are_visible(self):
        def broken(*args):
            raise RuntimeError('decode failed')
        with self.assertRaisesRegex(RuntimeError,'decode failed'):
            Player(broken,lambda *args:None).chat(e.initial(),'','Hello')


class DiceTransitions(unittest.TestCase):
    def test_only_accepted_rolls_reach_windows_and_replay(self):
        # Each attempt uses a different discard count. All private pairs are 5-6.
        # The opening 3-3 must trigger a complete retry. Both later 4-4s count.
        accepted = [[6, 1], [4, 4], [4, 4], [1, 3], [2, 5]]
        draws = []
        for count, (a, b) in enumerate([[3, 3]] + accepted, start=1):
            draws.extend([count-1] + [4, 5]*count + [a-1, b-1])

        prompts = []
        def choose(prompt, count):
            prompts.append(prompt)
            return 'A'

        with tempfile.TemporaryDirectory() as tmp:
            session = Session(Path(tmp), choose)
            try:
                with patch.object(e, 'randbelow', side_effect=draws) as source:
                    state = session.request(dict(action='open', name='Dice'))
                    for ply, pair in enumerate(accepted):
                        self.assertEqual(state['dice'], pair)
                        self.assertEqual(state['side'], 1 if ply % 2 == 0 else -1)
                        self.assertEqual([t['dice'] for t in state['timeline']], accepted[:ply])
                        if ply < len(accepted)-1:
                            state = session.request(dict(action='play', version=state['version'],
                                                         choice=0 if state['side']==1 else None))
                    self.assertEqual(source.call_args_list, [call(6)] * len(draws))
                self.assertTrue(prompts)
                self.assertTrue(all('Roll [5, 6]' not in p for p in prompts))
                rows = session.store.db.execute('SELECT dice,next_roll FROM turns ORDER BY ply')
                self.assertEqual([(json.loads(d), json.loads(n)) for d,n in rows],
                                 list(zip(accepted, accepted[1:])))
                session.close()
                with patch.object(e, 'randbelow', side_effect=AssertionError('Unexpected reroll')):
                    saved = session.request(dict(action='open', name='Dice'))
                    replay = session.request(dict(action='replay', version=saved['version']))
                    self.assertEqual(saved['dice'], accepted[-1])
                    self.assertEqual([f['dice'] for f in replay['frames']], accepted)
            finally:
                session.close()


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
        def generate(prompt,count):
            prompts.append(prompt)
            self.assertEqual(count,0)
            return 'A tiny race!'
        player=Player(generate,lambda *args:None)
        line=player.banter(before,state,[['You','Feeling lucky?']],set())
        self.assertEqual(line,'A tiny race!')
        self.assertIn('8 left',prompts[0])
        self.assertIn('Feeling lucky?',prompts[0])
        self.assertNotIn(line,prompts[0])
        self.assertFalse(player.banter(before,state,[],{line}))

    def test_points(self):
        for pieces,expected in [({1:-14},1),({7:-15},2),({6:-1,7:-14},3),({0:-1,17:-14},3)]:
            b=board(pieces)
            self.assertEqual(e.points(b,1),expected)
            self.assertEqual(e.points(tuple(-x for x in reversed(b)),-1),expected)
        with self.assertRaises(ValueError):
            e.points(e.initial(),1)

    def test_opening_ties(self):
        draws = [0, 4, 1, 2, 2, 5] + [3, 1]*6 + [0, 5]
        with patch.object(e, 'randbelow', side_effect=draws) as source:
            self.assertEqual(e.roll(True),(1,6))
            self.assertEqual(source.call_args_list, [call(6)] * len(draws))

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

    def test_http_requests_share_one_sqlite_owner(self):
        # Each HTTP connection runs on a separate handler thread.
        server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
        ready=threading.Event()
        def post(**data):
            client=HTTPConnection(*server.server_address,timeout=5)
            try:
                client.request('POST',server.key,json.dumps(data),{'Content-Type':'application/json'})
                result=json.load(client.getresponse())
                self.assertNotIn('error',result)
                return result
            finally:
                client.close()
        with patch.object(app,'ThreadingHTTPServer',return_value=server), \
             patch.object(ai,'weights',return_value=None), \
             patch.object(ai,'Native',return_value=lambda prompt,count:'A'), \
             patch('bitnet_backgammon_core.roll',return_value=(6,1)):
            thread=threading.Thread(target=app.serve,args=(self.root,
                lambda msg:ready.set() if msg.startswith('http://') else None),daemon=True)
            thread.start()
            self.assertTrue(ready.wait(5))
            try:
                self.assertEqual(post(action='profiles')['profiles'],[])
                first=post(action='open',name='Test')
                second=post(action='play',choice=0,version=first['version'])
                third=post(action='play',version=second['version'])
                self.assertEqual(third['ply'],2)
                self.assertEqual(post(action='open',name='Test')['board'],third['board'])
            finally:
                server.shutdown()
                thread.join(5)
            self.assertFalse(thread.is_alive())
            self.assertIsNone(server.session.store)

    def test_browser_contract(self):
        session=Session(self.root,lambda prompt,count:'A' if count else 'Game on!')
        self.addCleanup(session.close)
        request=session.request
        with patch('bitnet_backgammon_core.roll',return_value=(6,1)):
            start=request(dict(action='open',name='Test',length=3))
        current=request(dict(action='play',version=start['version'],choice=0))
        self.assertEqual(current['version'],['Test',1,1])
        self.assertEqual(current['moves'],[])
        with self.assertRaisesRegex(ValueError,'Table changed'):
            request(dict(action='play',version=start['version']))
        with self.assertRaises(ValueError):
            request(dict(action='open',name='Other',length=0))
        version=current['version']
        reply=request(dict(action='chat',version=version,message='Hello'))
        self.assertEqual(reply['messages'][-1],['BitNet','Game on!'])
        replay=request(dict(action='replay',version=version))
        self.assertEqual(replay['frames'][-1]['board'],current['board'])
        self.assertEqual(request(dict(action='forget',version=version))['ply'],1)
        self.assertEqual(request(dict(action='play',version=version))['ply'],2)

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

    def test_experience_does_not_enable_training(self):
        from bitnet_backgammon_core import export_training
        session=Session(self.root,lambda prompt,count:'A')
        self.addCleanup(session.close)
        request=session.request
        with patch('bitnet_backgammon_core.roll',return_value=(1,6)):
            first=request(dict(action='open',name='Test',enabled=True,training_enabled=True))
            self.assertTrue(first['experience_enabled'])
            self.assertFalse(first['training_enabled'])
            played=request(dict(action='play',version=first['version']))
        self.assertEqual(session.store.db.execute('SELECT used FROM retrievals').fetchall()[0][0],0)
        resumed=request(dict(action='open',name='Test',training_enabled=True))
        self.assertEqual(resumed['version'],played['version'])
        self.assertFalse(resumed['training_enabled'])
        fresh=request(dict(action='endMatch',version=resumed['version'],length=1,
                           training_enabled=True,enabled=False))
        self.assertFalse(fresh['experience_enabled'])
        self.assertFalse(fresh['training_enabled'])
        self.assertFalse(session.store.db.execute(
            'SELECT 1 FROM games WHERE training_enabled=1').fetchone())
        with self.assertRaises(TypeError):
            export_training(session.store,io.StringIO(),model=ai.MODEL,generation=0)
        with self.assertRaisesRegex(ValueError,'Unknown action'):
            request(dict(action='export_training',version=fresh['version']))

    def test_fixed_dice_replay_restart_and_reset(self):
        session=Session(self.root,lambda prompt,count:'A')
        self.assertFalse(session.request({'action':'profiles'})['profiles'])
        rng=random.Random(123)
        with patch('bitnet_backgammon_core.randbelow',side_effect=lambda n:rng.randrange(n)):
            session.open('Test',False)
            frames=[]
            for _ in range(500):
                frames.append(session.table.state)
                if session.table.state['winner']:
                    break
                session.table.play(0 if session.table.state['side']==1 else None,False)
        self.assertIn(session.table.state['winner'],[-1,1])
        session.close()
        with patch('bitnet_backgammon_core.roll',side_effect=AssertionError):
            session.open('Test',True)
            self.assertEqual(session.table.state,frames[-1])
            self.assertEqual([dict(f,winner=f.get('winner')) for f in frames],
                [{k:v for k,v in dict(f,winner=f.get('winner')).items() if k!='play'}
                 for f in session.table.h.frames(session.table.game)])
        h=session.table.h
        self.addCleanup(session.close)
        self.assertEqual(sum(h.stats(1)['score'][:2]),e.points(session.table.state['board'],session.table.state['winner']))
        black=next(f for f in frames if f['side']==-1)
        args=black['board'],black['dice'],ai.MODEL
        self.assertIn('Past black',h.memory(*args))
        h.forget()
        self.assertFalse(h.memory(*args))
        self.assertEqual(h.frames(session.table.game)[-1],session.table.state)
        session.store.db.execute('UPDATE turns SET choice=-1 WHERE ply=1')
        with self.assertRaises(ValueError):
            h.frames(session.table.game)

    def test_match_formats_through_session(self):
        t=Session(self.root,lambda prompt,count:'A')
        self.addCleanup(t.close)
        request=t.request
        with self.assertRaises(ValueError):
            request(dict(action='open',name='Test',match_mode='invalid'))
        rng=random.Random(92)
        with patch('bitnet_backgammon_core.randbelow',side_effect=rng.randrange):
            start=request(dict(action='open',name='Test',match_mode='points',length=1))
            self.assertEqual(start['match']['mode'],'points')
            for number in range(3):
                for _ in range(500):
                    if t.table.state['winner']:
                        break
                    t.table.play(0 if t.table.state['side']==1 else None)
                self.assertTrue(t.table.state['winner'])
                saved=request(dict(action='open',name='Test',match_mode='points',length=99))
                match=saved['match']
                self.assertEqual((match['mode'],match['length'],match['finished']),
                                 [('points',1,True),('games',2,False),('games',2,True)][number])
                next_game=request(dict(action='new',version=saved['version'],
                                       match_mode='games' if number==0 else 'points',
                                       length=2 if number==0 else 5))
            self.assertEqual(next_game['match']['mode'],'points')
            self.assertEqual(next_game['match']['length'],5)
            self.assertEqual(next_game['match']['number'],1)

    def test_end_match_during_and_between_games(self):
        session=Session(self.root,lambda prompt,count:'A')
        self.addCleanup(session.close)
        request=session.request
        rng=random.Random(84)
        with patch('bitnet_backgammon_core.randbelow',side_effect=rng.randrange):
            request(dict(action='open',name='Test',length=3))
            for _ in range(500):
                if session.table.state['winner']:
                    break
                session.table.play(0 if session.table.state['side']==1 else None)
            self.assertTrue(session.table.state['winner'])
            previous=session.table.replay()
            new=request(dict(action='endMatch',version=session.version(),
                             match_mode='points',length=7,enabled=False))
            self.assertEqual(new['match'],dict(mode='points',number=1,length=7,
                                               white=0,black=0,finished=False))
            self.assertFalse(new['enabled'])
            version=new['version']
            with self.assertRaises(ValueError):
                request(dict(action='endMatch',version=version,length=0))
            self.assertEqual(session.version(),version)
            fresh=request(dict(action='endMatch',version=version,length=2))
            with self.assertRaisesRegex(ValueError,'Table changed'):
                request(dict(action='endMatch',version=version,length=2))
            self.assertEqual(session.table.replay(),previous)
            self.assertEqual(fresh['score'],new['score'])
            row=session.store.db.execute('SELECT winner,points FROM games WHERE id=?',
                                         (version[1],)).fetchone()
            self.assertEqual(tuple(row),(None,0))
            resumed=request(dict(action='open',name='Test'))
            self.assertEqual(resumed['version'],fresh['version'])
            self.assertEqual(resumed['match']['length'],2)

    def test_match_resume_and_next(self):
        t=Session(self.root,lambda prompt,count:'A')
        for bad in (0,-1,True,2.5,'3'):
            with self.assertRaises(ValueError):
                t.open('Test',True,bad)
        rng=random.Random(14)
        with patch('bitnet_backgammon_core.randbelow',side_effect=lambda n:rng.randrange(n)):
            t.open('Test',False,3)
            points={1:0,-1:0}
            for i in range(1,4):
                for _ in range(500):
                    if t.table.state['winner']:
                        break
                    t.table.play(0 if t.table.state['side']==1 else None,False)
                winner=t.table.state['winner']
                points[winner]+=e.points(t.table.state['board'],winner)
                t.open('Test',True,7)
                self.assertEqual(t.table.h.match(t.table.game),dict(mode='games',number=i,length=3,white=points[1],
                                 black=points[-1],finished=i==3))
                new=t.request(dict(action='new',version=t.version(),length=5,enabled=True))
                self.assertFalse(new['training_enabled'])
                self.assertEqual(new['match']['length'],3 if i<3 else 5)
                self.assertEqual(bool(new['enabled']),i==3)
            self.assertEqual(new['match']['white']+new['match']['black'],0)
        t.close()

    def test_invalid_retries_and_input(self):
        prompts=[]
        def invalid(p,count):
            prompts.append(p)
            return 'ZZ'
        t=Session(self.root,invalid)
        with patch('bitnet_backgammon_core.roll',return_value=(1,6)):
            t.open('Test',True)
        self.addCleanup(t.close)
        with self.assertRaises(ValueError):
            t.table.play(0,False)
        with self.assertRaises(ValueError):
            t.table.play(None,False)
        self.assertIn('Invalid reply',prompts[1])
        self.assertEqual(t.table.h.stats(1)['invalid'],3)
        self.assertEqual(t.table.ply,0)
        self.assertEqual(t.table.state['board'],e.initial())

    def test_isolation(self):
        t=Session(self.root,None)
        for name in ('../Test','CON','NUL','COM1'):
            with self.assertRaises(ValueError):
                t.open(name,False)
        with patch('bitnet_backgammon_core.roll',return_value=(6,1)):
            t.open('One',True)
            for choice in (-1,None,True,1000):
                with self.assertRaises(ValueError):
                    t.table.play(choice,False)
            t.table.play(0,False)
            t.open('Two',False)
            self.assertEqual(t.table.ply,0)
            t.open('One',False)
            self.assertEqual(t.table.ply,1)
            self.assertEqual(t.table.game['enabled'],1)
        t.close()


if __name__=='__main__':
    unittest.main()
