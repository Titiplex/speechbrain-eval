"""Run with: python -m unittest discover -s tests -p test_protocol.py"""
import csv
import json
import shutil
import tempfile
import unittest
import wave
from pathlib import Path
from html.parser import HTMLParser

ROOT=Path(__file__).resolve().parents[1]

class Inputs(HTMLParser):
    def __init__(self):
        super().__init__();self.inputs=[];self.selects=[];self.sources=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='input':self.inputs.append(attrs)
        if tag=='select':self.selects.append(attrs)
        if tag=='source':self.sources.append(attrs['src'])

class ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.instance=Path(cls.tmp.name)/'demo'
        shutil.copytree(
            ROOT / "demo",
            cls.instance,
            ignore=shutil.ignore_patterns(".tmp", "flexeval.db*"),
        )
        for file in (cls.instance/'systems').glob('*.csv'):
            with file.open(encoding='utf-8') as f:
                for row in csv.DictReader(f):
                    path=cls.instance/'systems'/row['sound'];path.parent.mkdir(parents=True,exist_ok=True)
                    if not path.exists():
                        with wave.open(str(path),'wb') as wav:
                            wav.setparams((1,2,8000,0,'NONE','not compressed'));wav.writeframes(b'\0\0'*800)
        from flexeval import create_app
        cls.app=create_app(str(cls.instance),'http://localhost');cls.app.testing=True
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def page(self, response, expected):
        self.assertEqual(
            response.status_code,
            200,
            f"Réponse inattendue : HTTP {response.status_code}, "
            f"Location={response.headers.get('Location')!r}",
        )
        body = response.data.decode("utf-8")
        self.assertNotIn("HTTP status code:", body)
        self.assertIn(expected, body)
        return body
    def test_statistics(self):
        from flexeval.mods.stats.src.analysis import numeric,paired,categorical,quality
        def row(user,a,b,**kw):return dict(user_pseudo=user,MOS_score_sys1=a,MOS_score_sys2=b,**kw)
        data=[row('p',5,3),row('q',3,2)]
        self.assertEqual(numeric(data,'MOS_score_sys1')['participants'],2)
        self.assertEqual(paired(data,['MOS_score_sys1','MOS_score_sys2'])['difference'],1.5)
        self.assertEqual(numeric(data+[row('x','nan','bad')],'MOS_score_sys1')['invalid'],1)
        self.assertEqual(numeric([row('p',5,3,protocol_role='repeat')],'MOS_score_sys1')['n'],0)
        counts=categorical([dict(user_pseudo='p',ChoiceBetween_sys1_sys2=v) for v in ['sys1','tie','sys2']],'ab')
        self.assertEqual(counts['shared_ties'],.5);self.assertEqual(counts['decisive_sys1'],.5)
        self.assertIsNone(numeric([row('p',1,1)],'MOS_score_sys1')['ci'])
    def test_whole_native_campaign(self):
        from flexeval.mods.test.src import TestManager
        from flexeval.database import db
        from sqlalchemy import Table,MetaData
        c=self.app.test_client();c.get('/stage/page:user/accueil/');c.post('/legal_terms/ok',data={'demo_agreement':'yes'})
        config=json.loads((self.instance/'structure.json').read_text())
        c.post('/admin/admin_panel/login',data={'admin_password':config['admin']['entrypoint']['password']})
        for report in config['admin']['mods'][1]['reports']:
            self.page(c.get('/admin/stats/?report='+report),'/admin/stats/') if report!='controles' else self.page(c.get('/admin/stats/?report='+report),'Vérification du casque')
        for stage,data in [('listening_conditions',dict(equipment='headphones',environment='quiet',volume_ready='yes')),
                           ('comprehension',dict(criterion='raccord',attempts='2',first_choice='meaning'))]:
            self.page(c.get('/stage/form/'+stage+'/'),'<form')
            self.assertEqual(c.post('/stage/form/'+stage+'/save',data=data).status_code,302)
        for stage in ['formation_ab','evaluation_ab','formation_mos','evaluation_mos','formation_abx','evaluation_abx']:
            url='/stage/test/'+stage+'/'
            expected=5 if stage.startswith('formation') else 12
            self.assertEqual(
                config["stages"][stage]["nb_steps"],
                expected,
                f"{stage} : ce test attend la campagne complète ({expected} essais)",
            )
            for index in range(expected):
                body=self.page(c.get(url),'<form');parser=Inputs();parser.feed(body)
                if stage=='evaluation_ab':self.assertEqual('choice-tie' in body,index not in [2,6])
                with self.app.app_context():
                    test=TestManager().get(stage);user=next(iter(test.transactions));meta=test.transactions[user]['protocol'].copy()
                self.page(c.get(url),'<form')
                with self.app.app_context():self.assertEqual(test.transactions[user]['protocol'],meta)
                data={a['name']:a.get('value','') for a in parser.inputs if a.get('type')=='hidden'}
                radios=[a for a in parser.inputs if a.get('type')=='radio']
                if radios:
                    desired=meta['target'] if stage.endswith('abx') else 'sys1'
                    with self.app.app_context():chosen=next(a for a in radios if a['value']!='tie' and test.transactions[user][a['value']][0]==desired)
                    data[chosen['name']]=chosen['value']
                for field in parser.selects:
                    with self.app.app_context():method=test.transactions[user][field['name'].split(':')[-1]][0]
                    data[field['name']]='2' if meta.get('control')=='attention' else ('5' if method=='sys1' else '3')
                data['protocol_role']='forged'
                self.assertEqual(c.post(url+'save',data=data).status_code,302)
                if stage.startswith('formation'):self.page(c.get(url+'feedback'),'Entraînement — explication')
            self.assertEqual(c.get(url).status_code,302)
            with self.app.app_context():
                table=Table('TestSample_'+stage,MetaData(),autoload_with=db.engine);rows=[dict(zip(table.c.keys(),r)) for r in db.session.query(table).all()]
                self.assertEqual(len(rows),expected)
                if stage.startswith('formation'):
                    self.assertTrue(all(r['intro'] for r in rows));self.assertEqual({r['protocol_item'] for r in rows},set(map(str,range(5))))
                else:
                    self.assertEqual(sum(r['protocol_role']=='main' for r in rows),8)
                    self.assertTrue(all(r['protocol_correct']=='1' for r in rows if r['protocol_role']=='control'))
                    for r in rows:
                        if r['protocol_repeat_of']:
                            original=next(x for x in rows if x['protocol_step']==r['protocol_repeat_of'])
                            self.assertEqual(r['sys1'],original['sys1']);self.assertEqual(r['sys2'],original['sys2'])
                            self.assertEqual(json.loads(r['protocol_order']),json.loads(original['protocol_order'])[::-1])
        for report in config['admin']['mods'][1]['reports']:
            body=c.get('/admin/stats/?report='+report).data.decode();self.assertNotIn('HTTP status code:',body)
        # The native, unscheduled ABX template retains its reload-stable fallback.
        first=Inputs();first.feed(self.page(c.get('/stage/test/test_abx/'),'<form'))
        second=Inputs();second.feed(self.page(c.get('/stage/test/test_abx/'),'<form'))
        refs=lambda parser:{v['name']:v.get('value') for v in parser.inputs if v.get('type')=='hidden'}
        self.assertEqual(refs(first),refs(second))


    def test_one_session_with_four_questions_per_exercise(self):
        from base64 import b64decode
        from io import BytesIO
        from unittest.mock import patch
        from flexeval.mods.test.src import TestManager
        from flexeval.mods.test.src.Test import Test
        from flexeval.database import db
        from sqlalchemy import MetaData, Table

        def rows(stage):
            with self.app.app_context():
                table = Table('TestSample_' + stage, MetaData(), autoload_with=db.engine)
                return [dict(zip(table.c.keys(), row)) for row in db.session.query(table).order_by(table.c.id)]

        def parse(page):
            result = Inputs()
            result.feed(page)
            return result

        client = self.app.test_client()
        client.get('/stage/page:user/accueil/')
        client.post('/legal_terms/ok', data={'demo_agreement': 'yes'})
        self.page(client.get('/stage/page:user/accueil/'), 'Commencer la session')
        client.get('/stage/form/listening_conditions/')
        response = client.post('/stage/form/listening_conditions/save',
                               data=dict(equipment='headphones', environment='quiet', volume_ready='yes'))
        self.assertTrue(response.location.endswith('/stage/test/headphones/'))
        for _ in range(4):
            fields = parse(self.page(client.get(response.location), 'Quel extrait est le moins fort'))
            self.assertEqual(len(fields.sources), 3)
            choice = next(i for i in fields.inputs if i.get('type') == 'radio')
            self.assertEqual(client.post('/stage/test/headphones/save',
                                         data={choice['name']: choice['value']}).status_code, 302)
        response = client.get('/stage/test/headphones/')
        for exercise, audio_counts in [('confort', [2] * 4),
                                       ('intelligibilite', [1, 2, 1, 2]),
                                       ('fidelite', [3] * 4)]:
            self.assertTrue(response.location.endswith('/stage/page:user/consigne_' + exercise + '/'))
            self.page(client.get(response.location), 'Commencer les quatre questions')
            url = '/stage/test/campagne_' + exercise + '/'
            for step, count in enumerate(audio_counts, 1):
                with patch.object(Test, 'choose_syssample_for_system',
                                  side_effect=AssertionError('A scheduled trial already specifies its item')):
                    page = self.page(client.get(url), f'Question {step} sur 4')
                fields = parse(page)
                self.assertEqual(len(fields.sources), count)
                for source in fields.sources:
                    with wave.open(BytesIO(b64decode(source.split(',', 1)[1]))) as wav:
                        self.assertGreater(wav.getnframes(), 800)
                token = next(i['value'] for i in fields.inputs if i.get('name') == 'trial_token')
                refreshed = parse(self.page(client.get(url), f'Question {step} sur 4'))
                self.assertIn(token, [i.get('value') for i in refreshed.inputs])
                answer = next((i.get('value') for i in fields.inputs if i.get('type') == 'radio'),
                              'Je retranscris le nom.')
                if exercise == 'fidelite':
                    self.assertIn('Enregistrement de référence', page)
                    self.assertNotIn('Essai de démonstration', page)
                    with self.app.app_context():
                        test = TestManager().get('campagne_fidelite')
                        transaction = next(iter(test.transactions.values()))
                        meta = transaction['protocol']
                        order = ['reference'] + [name for name in meta['order'] if name != 'reference']
                        samples = {name: system.system_samples[meta['line']].sound
                                   for name, (system, _) in test.systems.items()}
                    self.assertEqual(len({Path(path).name for path in samples.values()}), 1)
                    self.assertTrue(samples['reference'].startswith('files/reference/'))
                    expected = [(self.instance / 'systems' / samples[name]).read_bytes()
                                for name in order]
                    self.assertEqual([b64decode(source.split(',', 1)[1]) for source in fields.sources],
                                     expected)
                    if step == 1:
                        answer = 'unjudgeable'
                self.assertEqual(client.post(url+'save', data={'answer': '', 'trial_token': token}).status_code, 400)
                self.assertEqual(client.post(url+'save', data={'answer': answer, 'trial_token': 'stale'}).status_code, 400)
                self.assertEqual(client.post(url+'save', data={'answer': answer, 'trial_token': token}).status_code, 302)
            response = client.get(url)
        self.assertTrue(response.location.endswith('/stage/page:user/fin_du_test/'))
        comfort, intelligibility, fidelity = [rows('campagne_' + name) for name in
                                               ('confort', 'intelligibilite', 'fidelite')]
        self.assertTrue(all(len(group) == 4 for group in [comfort, intelligibility, fidelity]))
        self.assertEqual(len({row['user_pseudo'] for row in comfort + intelligibility + fidelity}), 1)
        self.assertFalse({row['protocol_item'] for row in comfort} &
                         {row['protocol_item'] for row in intelligibility})
        self.assertEqual([row['protocol_response'] for row in intelligibility],
                         ['transcription', 'ab', 'rating', 'ab'])
        transcribed, _, rated, _ = intelligibility
        self.assertEqual(transcribed['transcription'], 'Je retranscris le nom.')
        self.assertIsNone(transcribed['sys2' if transcribed['protocol_target']=='sys1' else 'sys1'])
        self.assertNotEqual(transcribed['protocol_target'], rated['protocol_target'])
        self.assertEqual(fidelity[0]['ChoiceBetween_sys1_sys2'], 'unjudgeable')
        self.assertTrue(all(row['reference'] is not None and row['protocol_corpus']=='experience' for row in fidelity))

        config = json.loads((self.instance/'structure.json').read_text())
        client.post('/admin/admin_panel/login', data={'admin_password': config['admin']['entrypoint']['password']})
        result = self.page(client.get('/admin/stats/?report=campagne'), 'Campagne perceptive')
        self.assertIn('Je retranscris le nom.', result)
        self.assertIn('Fond sonore', result)

if __name__=='__main__':
    unittest.main()
