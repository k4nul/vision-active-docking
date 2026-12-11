import unittest
from tools import course_harness as h

class CourseHarnessTests(unittest.TestCase):
    def sample(self):
        return {"id":"2026-12-11-1100-test","tool":"test","model":"test",
                "events":[],"started_at":"2026-12-11T11:00:00+09:00","base":"test"}
    def test_no_result_without_plan(self):
        s=self.sample()
        h.event(s,"result","fake")
        with self.assertRaises(ValueError): h.validate_session(s)
    def test_agent_approval_rejected(self):
        s=self.sample()
        h.event(s,"plan","plan")
        h.event(s,"plan-approval","fake")
        with self.assertRaises(ValueError): h.validate_session(s)
    def test_unclosed_session_rejected(self):
        with self.assertRaises(ValueError): h.validate_session(self.sample(),True)
    def test_closed_session_and_verbatim_prompt(self):
        s=self.sample()
        h.event(s,"prompt","hello | world\nnext","student","2026-12-11T11:00:01+09:00")
        for k in h.PHASES:
            h.event(s,k,k,"student" if k.endswith("-approval") else "agent")
        s.update(closed_at=h.now(),coverage="complete",discussion="none",rule_candidates="none",next="review")
        h.validate_session(s,True)
        self.assertIn(r"hello \| world\nnext",h.note_text(s))
        self.assertEqual(s["events"][0]["body"],"hello | world\nnext")
    def test_handoff_bounds(self):
        with self.assertRaises(ValueError): h.valid_handoff("TBD")
        h.valid_handoff("다음 작업 시퀀스\n확정 (재론 불요)\n미결 (결정할 사람)")
    def test_experiment_missing_fields(self):
        with self.assertRaises(ValueError): h.validate_plan({})
    def test_confirmation_replication(self):
        plan={k:"value" for k in h.PLAN_FIELDS}
        plan.update(stage="confirm",replicates=2)
        with self.assertRaises(ValueError): h.validate_plan(plan)
        plan["replicates"]=3
        h.validate_plan(plan)
