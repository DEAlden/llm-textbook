"""运行 python -m unittest discover -s tests -v。缺少 PyTorch 时只跳过张量实验。"""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT/'labs'
sys.path.insert(0, str(LABS))
import architecture
import budget
import corpus
import decoding
import evaluate
import gradients
import grounded
import inference
import modalities
import model_card
import preference
import project
import retrieval
import tools_demo
import transfer


def saved(name):
    return json.loads((LABS/'results'/(name+'.json')).read_text(encoding='utf-8'))


class Basic(unittest.TestCase):
    def setUp(self):
        out=contextlib.redirect_stdout(io.StringIO())
        out.__enter__()
        self.addCleanup(out.__exit__,None,None,None)

    def test_corpus(self):
        rows = (LABS/'articles.txt').read_text(encoding='utf-8').splitlines()
        self.assertEqual(len(rows),143)
        self.assertEqual(sum(map(len,rows)),14120)
        self.assertEqual(len(set(''.join(rows))),761)
        data=corpus.demo()
        self.assertEqual(corpus.extract(rows),data)
        self.assertEqual(corpus.count(data,choices=['利','力']),{'利':28,'力':11})
        self.assertEqual(corpus.count(data,'有权',{'利','力'}),{})

    def test_gradient(self):
        r = gradients.run()
        self.assertAlmostEqual(r['new_loss'],saved('gradients')['new_loss'],places=10)
        self.assertAlmostEqual(r['loss'],.349012216768,places=10)

    def test_tokens_and_boundary(self):
        result=saved('qwen')
        tok=result['tokens']
        self.assertNotEqual(tok['的权'],tok['的权利'][:2])
        self.assertEqual(tok['国家权力'],[99599,105430])
        a,b=result['ranking'][:2]
        self.assertGreater(a['restricted'][0],.99)
        self.assertLess(b['restricted'][0],.06)
        for row in result['ranking']:
            self.assertAlmostEqual(sum(row['restricted']),1.,places=6)
            self.assertAlmostEqual(row['full'][0]/sum(row['full']),row['restricted'][0],places=6)

    def test_valid_curves(self):
        tr=saved('train')
        self.assertEqual([r['seed']for r in tr],[7,17,27])
        self.assertEqual([min(r['history'],key=lambda x:x[2])[0]for r in tr],[7,8,7])
        for run,diag in zip(tr,saved('diagnostics'),strict=True):
            self.assertLess(run['history'][7][-1],run['bigram'][1])
            self.assertGreater(run['history'][12][-1],run['bigram'][1])
            self.assertAlmostEqual(diag['total'],diag['known']+diag['unknown']+diag['end'])
            self.assertAlmostEqual(diag['total'],run['history'][12][-1]-run['history'][7][-1],places=5)

    def test_context(self):
        data=saved('context')
        self.assertEqual(len(data),32)
        self.assertEqual([sum(r['expected']==r['chosen'] for r in data[i:i+4])
                          for i in range(0,len(data),4)],[2,4,2,2,2,2,2,3])

    def test_generate(self):
        decoding.run()
        self.assertEqual(decoding.prefix_size([.40,.30,.20,.10],.70),2)
        self.assertEqual(decoding.prefix_size([.40,.30,.20,.10],.71),3)
        with self.assertRaises(ValueError):
            decoding.nucleus([1.,2.],0,.95)

    def test_adapter(self):
        from math import log
        for name,correct in [('lora',[1,2,2]),('lora-pair',[3,3,3])]:
            runs=saved(name)['runs']
            self.assertEqual([r['history'][-1]['dev']['correct'] for r in runs],correct)
            for r in runs:
                self.assertEqual(r['parameters'],8192)
                self.assertGreater(r['max_logit_change'],1.)
                for h in r['history']:
                    dv=h['dev']
                    direct=-sum(log(p[i%2]) for i,p in enumerate(dv['full']))/4
                    structure=-sum(log(sum(p))for p in dv['full'])/4
                    choice=-sum(log(p[i%2]/sum(p))for i,p in enumerate(dv['full']))/4
                    self.assertAlmostEqual(direct,structure+choice)
                    self.assertAlmostEqual(direct,dv['nll'],places=5)

    def test_preference(self):
        self.assertAlmostEqual(preference.run()[0],.6444049826)
        self.assertAlmostEqual(preference.clipped(.6,-2),-1.6)

    def test_sampling(self):
        stats=budget.report(saved('budget')['rows'])
        self.assertEqual([sum(r[k] for r in stats)for k in ('first','vote','covered','tokens')],[0,0,3,99])
        self.assertEqual(budget.pass_at_k(5,1,2),.4)
        self.assertEqual(budget.pass_at_k(10,7,6),1.)
        self.assertIsNone(budget.parse('结果为6'))

    def test_retrieval(self):
        data=retrieval.evaluate()
        self.assertEqual([r['text']['rank'] for r in data],[6,5,4,7,6,5,6,6,6,1,1,4])
        self.assertTrue(all(r['year']['rank']==1 for r in data))
        self.assertAlmostEqual(data[8]['text']['ranking'][0][1],2.56375053846)
        self.assertFalse(retrieval.retrieve('2026年和2027年报名差多少天','structured'))

    def test_tool(self):
        result,days=tools_demo.run()
        self.assertEqual((result['value'],days),(10,56))
        docs=retrieval.corpus()
        payload='{"year":2027,"field":"registration","action":"start"}'
        with self.assertRaises(ValueError):
            tools_demo.execute(payload,allowed_year=2027,docs=docs+docs)
        with self.assertRaises(ValueError):
            tools_demo.execute(payload,allowed_year=2027,docs=[])
        with self.assertRaises(ValueError):
            retrieval.interval('报名时间为2026年10月28日至18日')

    def test_modalities(self):
        modalities.run()
        self.assertEqual(modalities.tiles(512,768,16,2),384)
        self.assertAlmostEqual(sum(modalities.contrastive())/2,.11626374374)

    def test_evaluation(self):
        r=evaluate.compare()
        self.assertEqual((r['gains'],r['losses'],r['year_p'],r['field_p']),(10,0,.125,.25))
        self.assertAlmostEqual(r['question_p'],.001953125)
        self.assertEqual(evaluate.exact_mcnemar(0,0),1.)
        self.assertLess(evaluate.no_failure_limit(299),.01)
        self.assertGreater(evaluate.no_failure_limit(298),.01)

    def test_efficiency(self):
        self.assertAlmostEqual(inference.demo(),1.0887369568312)
        meta=saved('cache')
        self.assertEqual(meta['cache_bytes'],inference.kv_bytes(1,14,24,2,64,4))
        self.assertEqual(meta['top_id'],meta['cached_id'])
        self.assertEqual(architecture.run()[-1],[.75,7/12])
        model_card.check(saved('cards'))

    def test_project(self):
        rows=project.replay()
        self.assertEqual(len(rows),24)
        self.assertTrue(all(x['gold']==x['rule'] for x in rows))
        self.assertEqual([x['year']for x in rows if x['choice']!=x['gold']],[2027])
        for q in ['今年研考', '2027年研考特殊科目结束日','2029年研考初试首日',
                  '2023年和2024年研考初试首日','2027年研考初试首日？请同时提交']:
            self.assertNotEqual(project.query(q)['status'],'ok')
        self.assertEqual(project.query('2026年研考初试首日')['value'],'2025-12-20')

    def test_raw_and_selection(self):
        self.assertEqual(grounded.summarize(saved('grounded')),
                         {'none':[1,0,0],'text':[4,0,0],'year':[3,0,0],'rule':[12,12,12]})
        docs,labels=transfer.load_data()
        self.assertEqual(transfer.evaluate(saved('transfer'),labels,docs),
                         {'none':[0,3,0,0], 'text':[0,5,0,0],'year':[12,4,0,0],
                          'choose':[12,12,12,12],'rule':[12,12,12,12]})


    def test_date_project_failures(self):
        from unittest.mock import patch
        q='2026年研考初试首日'
        docs=retrieval.corpus()
        with patch.object(project,'corpus',return_value=[]):
            self.assertEqual(project.query(q)['status'],'missing')
        with patch.object(project,'corpus',return_value=docs+docs):
            self.assertEqual(project.query(q)['status'],'conflict')
        for key,bad in [('text','初试时间为2025年12月55日至21日'),
                        ('article',0),('url','https://example.org/'),('id','2027-exam')]:
            group=[dict(d) for d in docs]
            group[8][key]=bad
            with patch.object(project,'corpus',return_value=group):
                self.assertEqual(project.query(q)['status'],'invalid')
        self.assertIn('时长',project.query('2025年研考特殊科目考试日期')['reason'])
        for row in project.replay():
            for method in ('free','choice','rule'):
                fake=dict(row)
                fake[method]=row['gold']
                fake[method+'_id']='2030-exam'
                self.assertFalse(project.passes(fake,method))

    def test_source_integrity(self):
        from unittest.mock import patch
        import sources
        seasons=retrieval.NOTICES
        sources.check(retrieval.corpus()+transfer.load_data()[0])
        q='2026年研考初试首日'
        for key in ('exam', 'url', 'exam_article','year'):
            data=[dict(r)for r in seasons]
            del data[2][key]
            with patch.object(retrieval,'NOTICES',data):
                status=project.query(q)['status']
                self.assertEqual(status,'missing' if key in ('exam','year') else 'invalid')
        data=[dict(r) for r in seasons]
        for k in ('url','exam'):
            data[2][k]=data[1][k]
        with patch.object(retrieval,'NOTICES',data):
            self.assertEqual(project.query(q)['status'],'invalid')
        self.assertIn('多个年度',project.query('2026年研考和2027年研考初试首日')['reason'])

    def test_missing_or_malformed_index(self):
        import tempfile
        from unittest.mock import patch
        import sources
        with tempfile.TemporaryDirectory() as tmp:
            key=Path(tmp)/'sources.json'
            with patch.object(sources,'INDEX',key):
                for invalid in [None,'[]','null','{','{"2026-exam": []}', '{"2026-exam": {}}']:
                    if invalid is not None:
                        key.write_text(invalid,encoding='utf-8')
                    answer=project.query('2026年研考初试首日')
                    self.assertEqual(answer['status'],'invalid')
                    self.assertIn('来源',answer['reason'])

    def test_transfer_material_failure(self):
        docs,labels=transfer.load_data()
        ref=saved('transfer')
        for broken,word in [(docs[1:],'缺少'), (docs+[docs[0]],'重复'),
                            ([dict(docs[0],text='时间为2019年10月1日至38日')]+docs[1:],'日期无效')]:
            result=transfer.evaluate(ref,labels,broken)
            self.assertEqual(result['total_questions'],12)
            self.assertTrue(any(word in z['reason'] and z['query']==labels[0]['query']
                                for z in result['errors']))
            self.assertEqual(result['rule'][-1],11)
            self.assertEqual(result['choose'][-1],11)

    def test_isolated_change(self):
        import tempfile
        from unittest.mock import patch
        import sources
        rows=retrieval.corpus()
        sample=rows[6]
        assert sample['id']=='2026-registration'
        sample['text']=sample['text'].replace('27日','26日')
        q='2026年研考正式报名截止日期'
        with tempfile.TemporaryDirectory() as tmp:
            key=Path(tmp)/'sources.json'
            table=json.loads(sources.INDEX.read_text(encoding='utf-8'))
            with patch.object(project,'corpus',return_value=rows):
                self.assertEqual(project.query(q)['status'],'invalid')
                table[sample['id']]['sha256']=sources.digest(sample['text'])
                key.write_text(json.dumps(table),encoding='utf-8')
                with patch.object(sources,'INDEX',key):
                    self.assertEqual(project.query(q)['value'],'2025-10-26')
                    new=dict(rows[-1],id='2028-exam',year=2028,text='初试时间为2027年12月25日至26日',
                             url='https://yz.chsi.com.cn/kyzx/testing-only')
                    rows.append(new)
                    table[new['id']]=dict(year=2028,field='exam',article=new['article'],
                                           url=new['url'],sha256=sources.digest(new['text']))
                    key.write_text(json.dumps(table),encoding='utf-8')
                    self.assertEqual(project.query('2028年研考初试首日')['status'],'missing')
                    with patch.object(project,'ALLOWED_YEARS',range(2020,2029)):
                        self.assertEqual(project.query('2028年研考初试首日')['value'],'2027-12-25')

    @unittest.skipUnless(importlib.util.find_spec('transformers') and importlib.util.find_spec('torch'),
                         '有模型库时可验证失败请求在加载权重前停止')
    def test_generate_skips_missing_without_calling_model(self):
        from unittest.mock import patch
        docs,labels=transfer.load_data()
        for broken in (docs[1:],docs+[docs[0]]):
            with patch.object(transfer,'load_data',return_value=(broken,labels[:1])), \
                 patch('real.load',side_effect=AssertionError('异常资料不应进入模型')):
                data=transfer.generate(None)
                self.assertIn('material_error',data['rows'][0])
                self.assertIsNone(data['rows'][0]['choose'])
                self.assertEqual(transfer.evaluate(data,labels[:1],broken)['rule'],[0,0,0,0])

    def test_retrieved_document_is_verified(self):
        from unittest.mock import patch
        docs,labels=transfer.load_data()
        docs[1]['text']=retrieval.corpus()[9]['text']
        # 正式报名本身仍然有效。首项实际检索到了损坏的预报名片段，须单独识别。
        q=labels[0]['query']
        self.assertIsNone(transfer.material_error(q,docs))
        entry,error=transfer.selected(q,'year',docs)
        self.assertEqual(entry['id'],'2020-pre')
        self.assertTrue(error)
        report=transfer.evaluate(saved('transfer'),labels,docs)
        self.assertEqual(report['total_questions'],12)
        self.assertTrue(any(z['query']==q and z.get('method')=='choose'
                            and z.get('selected')=='2020-pre' for z in report['errors']))
        for txt in ['预报名时间为2019年10月32日至38日', '无日期', 4]:
            docs[1]['text']=txt
            other=transfer.evaluate(saved('transfer'),labels,docs)
            self.assertEqual(other['total_questions'],12)
            self.assertTrue(other['errors'])

    @unittest.skipUnless(importlib.util.find_spec('torch') and importlib.util.find_spec('transformers'),
                         '安装模型库可验证实际调用的材料')
    def test_unverified_document_not_forwarded(self):
        from unittest.mock import patch
        docs,labels=transfer.load_data()
        docs[1]['text']=retrieval.corpus()[9]['text']
        def fake_answer(t,m,input_text,system,limit):
            self.assertNotIn(docs[1]['text'], input_text)
            return dict(question=input_text,answer='未知')
        with patch.object(transfer,'load_data',return_value=(docs,labels[:2])), \
             patch('real.load',return_value=(None,object())),patch('real.answer',side_effect=fake_answer), \
             patch('choose.choose',side_effect=AssertionError('不应调用候选计分')) as chooser:
            result=transfer.generate(None)
            chooser.assert_not_called()
            self.assertEqual(result['rows'][0]['year']['selected'],'2020-pre')
            self.assertIsNone(result['rows'][0]['year']['answer'])
            self.assertIn('来源',result['rows'][0]['year']['error'])
            report=transfer.evaluate(result,labels[:2],docs)
            self.assertEqual(report['total_questions'],2)
            self.assertEqual(report['choose'],[0]*4)

    def test_date_control(self):
        rows=saved('conditions')['rows']
        dev=saved('grounded')['rows']
        for r,d in zip(rows,dev,strict=True):
            self.assertEqual(r['query'],d['query'])
            self.assertEqual(r['results'][1]['free'],d['year']['answer'])
            for c in r['results']:
                self.assertEqual(c['end_id'] in (151645,151643),c['stop']=='eos')
                if c['stop']=='length':
                    self.assertEqual(len(c['free_ids']),24)
                    self.assertIsNone(c['end_id'])
                for key,field in [('constrained','branch_scores'),('sequence','sum_scores')]:
                    self.assertEqual(c[key],r['choices'][int(c[field][1]>c[field][0])])
        self.assertEqual(sum(r['results'][0]['free']!=r['results'][1]['free'] for r in rows),3)
        for j in [0,1]:
            self.assertEqual(sum(r['results'][j]['stop']=='length' for r in rows),[5,4][j])
            self.assertEqual([sum(r['results'][j][k].strip()==r['date']for r in rows)
                              for k in ('free','constrained','sequence')],[0,11,11])

    def test_sampling_default(self):
        stats=budget.report(saved('defaults')['sampled']['rows'])
        self.assertEqual((sum(s['tokens']for s in stats),sum(s['covered']for s in stats)),(134,1))

    def test_supervision(self):
        s=saved('chat_labels')
        self.assertEqual(s['score_positions'],[21,22,23])
        self.assertEqual([n for n in s['labels']if n!=-100],[22418,22704,151645])
        self.assertAlmostEqual(sum(s['individual'])/3,s['loss'],places=5)

    def test_policy_update(self):
        import policy_step
        result=policy_step.run()
        self.assertAlmostEqual(result['dpo_after'],.59813886938)
        self.assertAlmostEqual(result['dpo_after'],saved('policy_step')['dpo_after'])
        self.assertGreater(result['group_probabilities'][0],result['old'][0])

    def test_window_and_prefix(self):
        for a in saved('window'):
            self.assertGreaterEqual(a['loss']+1e-6,a['lower'])
            self.assertLess(a['loss'],a['lower']+.003)
            p=a['prob_10']
            if a['width']==1:
                self.assertEqual(p[0],p[1])
            else:
                self.assertLess(p[0],.01)
                self.assertGreater(p[1],.99)
        for a,b in zip(saved('prefix'),saved('diagnostics'),strict=True):
            self.assertEqual(a['seed'],b['seed'])
            self.assertEqual(a['groups']['with_unk']['count'],423)
            self.assertAlmostEqual(sum(k['contribution']for k in a['groups'].values()),b['total'])


@unittest.skipUnless(importlib.util.find_spec('torch'),'安装 PyTorch 可运行此组')
class Tensor(unittest.TestCase):
    def test_attention(self):
        import attention
        a,g=attention.check()
        self.assertAlmostEqual(a[2,0].item(),1.51054305789)
        self.assertAlmostEqual(g[2].sum().item(),0.)

    def test_layernorm(self):
        import proofs
        self.assertTrue(proofs.check())

    def test_tiny(self):
        import tiny
        self.assertEqual(tiny.demo()['parameters'],51168)

    def test_train(self):
        import train
        run=train.fit(seed=7,epochs=1)
        self.assertEqual(run['params'],108192)
        self.assertLess(run['history'][-1][1],run['history'][0][1])
        self.assertEqual(run['subsets'],saved('train')[0]['subsets'])


    def test_head_order(self):
        import heads,worksheet
        self.assertTrue(heads.check())
        self.assertTrue(worksheet.tests(heads.many))

    def test_broken_autograd(self):
        import worksheet,heads
        for fn in (lambda q,k,v,h: heads.many(q,k,v,h).detach(),
                   lambda q,k,v,h: heads.many(q.detach(),k,v,h)):
            with self.assertRaises(AssertionError):
                worksheet.tests(fn)

    def test_masked_gradient(self):
        import attention_paths
        grad=attention_paths.check()
        self.assertAlmostEqual(grad[1,1].item(),-.786447733)
        self.assertEqual(grad[2].abs().max().item(),0.)

    def test_depth_transfer(self):
        import depth
        a,b = (depth.experiment(n,7) for n in (1,2))
        self.assertAlmostEqual(a['max_abs_at_six'][0],0.)
        self.assertAlmostEqual(b['max_abs_at_six'][0],0.)
        self.assertGreater(b['max_abs_at_six'][1],0.)
        self.assertLess(b['loss'],a['loss'])

    def test_sliding_window(self):
        import window
        for width in [1,2]:
            r=window.fit(width,7)
            self.assertLess(r['loss'],r['lower']+.01)


if __name__=='__main__':
    unittest.main()
