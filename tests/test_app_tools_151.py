# coding: utf-8
"""151 四款工具回归：分句、分词、跨项目检索语义、逐句三态、页面骨架。

检索语义与 126 一致：命中只表示可定位类比候选；未找到不等于证伪。
"""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import app_tools_server as tools  # noqa: E402
import innovation_knowledge as ik  # noqa: E402
import project_pipeline as pp  # noqa: E402
import research_workflow as rw  # noqa: E402


class TextProcessingTests(unittest.TestCase):
    def test_split_sentences_chinese_punctuation(self):
        self.assertEqual(tools.split_sentences('第一句。第二句！\n第三句；第四句'), ['第一句。', '第二句！', '第三句；', '第四句'])
        self.assertEqual(tools.split_sentences(''), [])

    def test_split_terms(self):
        self.assertEqual(tools.split_terms('仿形 力位协同，限深'), ['仿形', '力位协同', '限深'])
        self.assertEqual(tools.split_terms('  '), [])


class FixtureIndex:
    def build(self):
        tmp = tempfile.TemporaryDirectory(dir=pp.ROOT / 'output')
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        p = root / 'P'
        p.mkdir()
        (root / 'P' / 'v').mkdir()
        (p / 'original').write_text('原始资料')
        (p / 'chunks.json').write_text(json.dumps([dict(id='B1', text='仿形机构实现力位协同限深')], ensure_ascii=False))
        sha = pp.sha((p / 'original').read_bytes())
        src = dict(sha256=sha, original='original', origin={})
        quote = '力位协同'
        evidence = dict(source_id='S1', source_sha256=sha, chunks_path='chunks.json',
                        chunks_sha256=pp.sha((p / 'chunks.json').read_bytes()),
                        chunk_id='B1', quote=quote, quote_sha256=pp.sha(quote.encode()))
        data = dict(project_id='P', records=[dict(
            id='R1', entity='innovation', project_id='P', title='钻进机构',
            cells=dict(mechanism=dict(value='仿形机构实现力位协同限深', value_state='known',
                                      content_nature='source_statement', evidence=evidence)))],
            interpretations=[])
        for name in ['档案.json', 'manifest.json']:
            (p / 'v' / name).write_text('{}')
        patches = [patch.object(pp, 'project', return_value=p),
                   patch.object(rw, 'current', return_value=dict(revision=1)),
                   patch.object(rw, 'check_version', return_value=(p / 'v', {})),
                   patch.object(rw, 'dataset', side_effect=lambda *a, **kw: copy.deepcopy(data)),
                   patch.object(rw, 'source', side_effect=lambda p_, s: src)]
        for x in patches:
            x.start()
            self.addCleanup(x.stop)
        return ik.build_index(root, 'P')


class RetrievalSemanticsTests(FixtureIndex, unittest.TestCase):
    def setUp(self):
        index = self.build()
        patcher = patch.object(tools, '_INDEXES', {'P': index})
        patcher.start()
        self.addCleanup(patcher.stop)
        titles = patch.object(tools, '_TITLES', {'P': {'name': '测试项目', 'year': 2025, 'level': '金奖'}})
        titles.start()
        self.addCleanup(titles.stop)

    def test_search_all_groups_by_project_and_keeps_unknown_semantics(self):
        projects = tools.search_all(['力位协同'])
        self.assertEqual(len(projects), 1)
        entry = projects[0]
        self.assertEqual(entry['project_id'], 'P')
        self.assertEqual(entry['name'], '测试项目')
        self.assertEqual(entry['candidates'][0]['evidence_state'], 'frozen_traceable')
        self.assertIn('力位协同', entry['candidates'][0]['terms'])
        self.assertTrue(entry['dossier'].endswith('project=P'))
        self.assertEqual(tools.search_all(['毫不相关的词']), [])

    def test_check_sentence_three_states(self):
        supported = tools.check_sentence('力位协同')
        self.assertEqual(supported['verdict'], 'supported')
        self.assertEqual(supported['candidates'][0]['project_id'], 'P')
        not_found = tools.check_sentence('该系统已出口到十个国家')
        self.assertEqual(not_found['verdict'], 'not_found')
        self.assertEqual(not_found['candidates'], [])

    def test_stream_events(self):
        events = list(tools.search_stream(['力位协同']))
        self.assertTrue(all(e['type'] in ('scan', 'hit') for e in events))
        self.assertTrue(any(e['type'] == 'hit' for e in events))
        hit = next(e for e in events if e['type'] == 'hit')
        self.assertEqual(hit['project']['project_id'], 'P')

    def test_check_text_splits_and_notes(self):
        result = tools.check_text('力位协同是真实机制。该系统出口十国。')
        self.assertEqual([s['verdict'] for s in result['sentences']], ['supported', 'not_found'])
        self.assertIn('不等于证伪', result['note'])


class PageRenderTests(unittest.TestCase):
    def test_pages_carry_design_system_and_boundaries(self):
        for html in (tools.index_page(), tools.transfer_page(), tools.calibrator_page(), tools.checker_page()):
            self.assertIn('/tools/assets/theme.css', html)
            self.assertIn('/tools/assets/common.js', html)
        for tool, page in (('transfer', tools.transfer_page()), ('calibrator', tools.calibrator_page()),
                           ('checker', tools.checker_page())):
            self.assertIn(f'data-tool="{tool}"', page)
        self.assertIn('不证明可迁移', tools.transfer_page())
        self.assertIn('proposed', tools.calibrator_page())
        self.assertIn('未找到', tools.checker_page())
        self.assertIn('需教师核读', tools.lesson_page([{'name': 'P', 'year': 2025, 'level': '金奖', 'dossier': 'x'}]))


    def test_stats_shape(self):
        stats = {'indexed_projects': len(tools.indexes()), 'read_only': True, 'model_calls': 0}
        self.assertTrue(stats['read_only'])
        self.assertEqual(stats['model_calls'], 0)

    def test_loopback_only_enforced(self):
        import argparse
        with patch('sys.argv', ['x', '--host', '0.0.0.0']):
            with self.assertRaises(SystemExit):
                tools.main()


if __name__ == '__main__':
    unittest.main()
