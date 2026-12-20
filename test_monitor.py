import unittest,tempfile,time
from pathlib import Path
from unittest.mock import patch
import monitor as m

class Tests(unittest.TestCase):
    def test_reset_colors(self):
        for seconds,expected in [(259201,None),(259200,'soon'),(86401,'soon'),
                                 (86400,'today'),(1,'today'),(0,None),(-1,None)]:
            self.assertEqual(m.reset_color(10,100+seconds,100),expected)
        self.assertIsNone(m.reset_color(0,200,100))
        self.assertIsNone(m.reset_color(50,None,100))

    def test_window(self):
        self.assertTrue(m.due(1,86400,0))
        for reset in [None,0,86401,-1]:
            self.assertFalse(m.due(50,reset,0))
        self.assertFalse(m.due(0,50,0))

    def test_alert_and_launch(self):
        app=m.Monitor()
        app.set_application_id("local.slopcash.Tests")
        app.register()
        app.build()
        with tempfile.TemporaryDirectory() as d, patch.object(m,'STATE',Path(d)/'test'),patch.object(m.subprocess,'run') as run:
            app.sent={}
            app.choices={}
            app.results={'agy':[('agy / Gemini',20,time.time()+60,10),('agy / Claude',100,None,100)]}
            app.draw()
            app.draw()
            run.assert_called_once()
            self.assertEqual(run.call_args.args[0][0],'notify-send')
            for card,model in zip(app.cards.get_children(),['gemini','claude']):
                card.get_children()[1].get_children()[1].clicked()
                self.assertTrue(run.call_args.args[0][-3].startswith(model))
            for name in ['codex','codex2']:
                self.assertEqual(m.launch(name)[-4:-1],[m.command(name),'--model','gpt-6.3-astra'])
