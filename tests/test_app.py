from unittest import TestCase
from streamlit.testing.v1 import AppTest


class Dashboard(TestCase):
    def test_controls(self):
        app=AppTest.from_file("app.py",default_timeout=25).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value,"428")
        self.assertEqual(app.metric[4].value,"65 units")
        app.slider(key="weeks").set_value(2).run()
        self.assertEqual(app.metric[4].value,"251 units")
        app.checkbox(key="limited").check().run()
        self.assertEqual(app.metric[0].value,"200")
        app.number_input(key="cap").set_value(0).run()
        self.assertEqual(app.metric[0].value,"0")
        app.radio(key="page").set_value("Demand forecast").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value,"14,301")
        app.slider[0].set_value(4).run()
        self.assertEqual(app.metric[0].value,"5,336")
        app.radio(key="page").set_value("Delivery risk").run()
        self.assertFalse(app.exception)
        app.selectbox(key="dest").set_value("SP").run()
        self.assertEqual(app.metric[3].label,"SP late rate")
        app.radio(key="page").set_value("Sellers and routes").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value,"395")
        app.selectbox[0].set_value("Routes").run()
        self.assertEqual(app.metric[0].label,"Routes")
        app.radio(key="page").set_value("Model results").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[2].value,"147")
