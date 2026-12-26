import contextlib, csv, io, tempfile, unittest
from pathlib import Path
from unittest import mock

import scores

OLD = ('date,username,score,wave\n'
       '"2022-01-01 10:00:00","Łukasz",90,4\n'
       'broken,row\n'
       '"2022-01-02 10:00:00","Zoë",20,2')


class ScoresTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        patch = mock.patch.object(scores, 'SCORES', self.folder/'scores.csv')
        patch.start()
        self.addCleanup(patch.stop)

    def writeOld(self):
        scores.SCORES.write_text(OLD, encoding='utf-8')

    def testUpgradeKeepsEveryRow(self):
        self.writeOld()
        scores.saveScore('anna', 50, 7, 5)
        with open(scores.SCORES, newline='', encoding='utf-8') as file:
            rows = list(csv.reader(file))
        self.assertEqual(rows[0], scores.HEADER)
        self.assertEqual(rows[1], ['2022-01-01 10:00:00', 'Łukasz', '90', '4', '1'])
        self.assertEqual(rows[2], ['broken', 'row'])
        self.assertEqual(rows[3][1:], ['Zoë', '20', '2', '1'])
        self.assertEqual(rows[4][1:], ['anna', '50', '7', '5'])
        self.assertEqual(len(rows), 5)

    def testBestPerStart(self):
        self.writeOld()
        self.assertEqual(scores.loadBest()[:2], (90, 'Łukasz'))
        scores.saveScore('anna', 500, 7, 5)
        scores.saveScore('ben', 30, 5, 5)
        self.assertEqual(scores.loadBest()[:2], (90, 'Łukasz'))
        self.assertEqual(scores.loadBest(5)[:2], (500, 'anna'))
        self.assertIsNone(scores.loadBest(3))
        self.assertEqual(scores.lastUsername(), 'ben')

    def testReachedWave(self):
        self.writeOld()
        with open(scores.SCORES, 'a', encoding='utf-8') as file:
            file.write('\nx,y,1,oops\n')
        self.assertEqual(scores.reachedWave(), 4)

    def testMissingFile(self):
        with contextlib.redirect_stderr(io.StringIO()) as errors:
            self.assertIsNone(scores.loadBest())
            self.assertEqual((scores.reachedWave(), scores.lastUsername()), (1, ''))
        self.assertEqual(errors.getvalue(), '')

    def testFailedReplaceLeavesTheOriginal(self):
        self.writeOld()
        before = scores.SCORES.read_bytes()
        with mock.patch.object(scores.os, 'replace', side_effect=OSError('locked')):
            with contextlib.redirect_stderr(io.StringIO()) as errors:
                scores.saveScore('anna', 50, 7)
        self.assertIn('locked', errors.getvalue())
        self.assertEqual(scores.SCORES.read_bytes(), before)
        self.assertEqual(list(self.folder.iterdir()), [scores.SCORES])


if __name__ == '__main__':
    unittest.main()
