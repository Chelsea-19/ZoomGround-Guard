import unittest
from zoomground.episode import Step, FrameSpec, evaluate

class TestSequence(unittest.TestCase):
    def test_sequence(self):
        f = FrameSpec((100,100), "permille")
        steps = [Step(None,"open",f,(45,45,55,55)), Step(None,"missing",f,None)]
        replies = iter([None, "[500,500]", '{"abstain":"not_found"}'])
        result = evaluate(steps, lambda *_: next(replies), output="array", retries=1)
        self.assertTrue(result["success"])
        self.assertEqual(result["model_calls"],3)
        for raw in ("[500,500]", '{"space":"permille","point":[550,500]}'):
            self.assertEqual(evaluate(steps, lambda *_: raw)["skipped"],1)
        self.assertFalse(evaluate(steps[1:], lambda *_: '{"abstain":"unsafe_action"}')["success"])

