"""Regression checks for bilingual practice and the two interactive video pilots.
Run with Python and Playwright on a machine with Google Chrome (MP4 required).
"""
from pathlib import Path
import unittest
from playwright.sync_api import sync_playwright

LABS = Path(__file__).resolve().parents[1] / 'labs'


def page_url(week, name, english=False):
    folder = next(LABS.glob(f'w{week:02}_*'))
    return (folder / (name + ('.en' if english else '') + '.html')).as_uri()


class PracticeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(channel='chrome', headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        self.page = self.browser.new_page(viewport={'width': 390, 'height': 844})
        self.page.set_default_timeout(6000)
        self.errors = []
        self.page.on('pageerror', lambda err: self.errors.append(str(err)))

    def tearDown(self):
        self.page.close()
        self.assertFalse(self.errors)

    def test_choices_and_feedback(self):
        p = self.page
        for week, name in enumerate(['pca_lab', 'pls_lab', 'vip_plsda_lab',
                                     'sweetener_lab', 'sweetener_model_lab'], 12):
            with self.subTest(week=week):
                p.goto(page_url(week, name))
                positions = []
                for i in range(6):
                    expected = ('correct' if week < 14 else '0' if week == 14 else
                                'yes' if i in {15: [1, 2, 5], 16: [0, 3, 5]}[week] else 'no')
                    if week < 14:
                        choices = p.locator(f'[name=q{i}]')
                        vals = choices.evaluate_all('els=>els.map(el=>el.value)')
                    else:
                        box = p.locator(('#prediction' if week == 15 else '#q') + str(i))
                        vals = box.evaluate('el=>Array.from(el.options, o=>o.value).filter(Boolean)')
                    positions.append(vals.index(expected))
                    if i:
                        continue
                    feedback = p.locator(('#feedback' if week in [12,13,15] else '#f') + str(i))
                    self.assertNotIn('三倍', feedback.inner_text())
                    for val in (next(x for x in vals if x != expected), expected):
                        if week < 14:
                            choices.nth(vals.index(val)).check()
                        else:
                            box.select_option(val)
                            if week == 15:
                                p.locator('[data-check="0"]').click()
                        result = feedback.inner_text()
                        self.assertNotIn('第一個選項', result)
                        self.assertIn('修正後正確' if val == expected else '再想', result)
                self.assertEqual(sorted(positions), [0, 0, 1, 1, 2, 2] if week < 15 else [0, 0, 0, 1, 1, 1])
                p.goto(page_url(week, name, True))
                self.assertIn('Corrected 1', p.locator('body').inner_text())

    def test_video_stops_and_review(self):
        p = self.page
        for week, times in [(6,[22.16,58.04,101.52,128.28]),(13,[21.95,105.96,124.57,147.14])]:
            p.goto(page_url(week,'tour'))
            p.wait_for_function('document.querySelector("video").readyState>0')
            v = p.locator('video')
            self.assertLessEqual(p.evaluate('document.documentElement.scrollWidth'),390)
            for i, at in enumerate(times):
                v.evaluate('(v,x)=>{v.muted=true;v.currentTime=x-.35;v.play()}',at)
                p.wait_for_selector('body.waiting')
                self.assertTrue(v.evaluate('v=>v.paused'))
                self.assertAlmostEqual(at, v.evaluate('v=>v.currentTime'),delta=.25)
                if week == 13 and i == 3:
                    p.locator('textarea').fill('判斷依據為分組交叉驗證')
                    p.locator('.actions .primary').click()
                    self.assertIn('分組交叉驗證',p.locator('#reason').input_value())
                    p.locator('#lock').click()
                    p.locator('.watch-review').click()
                    p.wait_for_function('document.querySelector("video").currentTime>=147')
                    self.assertGreater(p.locator('video').evaluate('v=>v.duration'),260)
                    break
                # Select by the meaning of the answer, independent of its shuffled position.
                correct = {6:['低於','虹吸管的最高','檢查乳脂','同批樣品'],
                           13:['三條留在','分組 RMSECV','先查瓶號']}[week][i]
                p.locator('.choice').filter(has_text=correct).click()
                p.locator('.actions .primary').click()

    def test_desktop_resume_after_feedback(self):
        # Measure before clicking. Playwright would otherwise scroll the button into view.
        p = self.page
        p.set_viewport_size({'width': 1372, 'height': 660})
        p.goto(page_url(6, 'tour'))
        video = p.locator('video')
        video.evaluate('v=>{v.muted=true;v.currentTime=3;return v.play()}')
        video.evaluate('v=>v.pause()')
        button = p.locator('#task .actions .primary')
        def check_button():
            button.wait_for()
            self.assertTrue(button.evaluate('''b=>{
                const r=b.getBoundingClientRect();
                return r.top>=0 && r.bottom<=innerHeight &&
                    b.contains(document.elementFromPoint(r.left+r.width/2, r.bottom-3))
            }'''))
        check_button()
        for i, answer in enumerate(['低於','虹吸管的最高','檢查乳脂','同批樣品']):
            p.locator('.chapter').nth(i).click()
            p.locator('.choice').filter(has_text=answer).click()
            check_button()
            button.click()
            p.wait_for_function('!document.querySelector("video").paused')

    def test_direct_replay_and_continuous(self):
        p = self.page
        p.goto(page_url(6,'tour'))
        p.locator('.chapter').nth(2).click()
        p.locator('.choice').filter(has_text='檢查乳脂').click()
        p.locator('.actions .primary').click()
        p.wait_for_function('document.querySelector("video").currentTime>102')
        p.get_by_text('連續播放',exact=True).click()
        p.locator('video').evaluate('v=>{v.currentTime=128;v.play()}')
        p.wait_for_function('document.querySelector("video").currentTime>129')
        self.assertEqual(p.locator('body.waiting').count(),0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
