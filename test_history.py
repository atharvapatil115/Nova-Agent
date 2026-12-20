"""Run with python -m unittest test_history. No provider credentials needed."""
import unittest

from app.agent.history import recent_history


SYSTEM = {"role": "system", "content": "rules"}


def batch(count):
    calls = [{"id": str(i), "type": "function",
              "function": {"name": "demo", "arguments": "{}"}} for i in range(count)]
    return [
        {"role": "assistant", "content": None, "tool_calls": calls},
        *[{"role": "tool", "tool_call_id": call["id"], "content": "ok"}
          for call in reversed(calls)],
    ]


def users(count):
    return [{"role": "user", "content": str(i)} for i in range(count)]


class HistoryTest(unittest.TestCase):
    def test_at_limit_keeps_all_messages(self):
        messages = [SYSTEM, *users(26), *batch(2)]
        self.assertEqual(recent_history(messages), messages)

    def test_cut_at_assistant_preserves_parallel_results_in_original_order(self):
        tail = [*batch(2), *users(26)]
        self.assertEqual(recent_history([SYSTEM, *users(1), *tail]), [SYSTEM, *tail])

    def test_cut_inside_batch_skips_only_the_orphan_results(self):
        for left in (1, 2, 3):
            with self.subTest(results_at_cut=left):
                tail = [*users(26 - left), *batch(2)]
                messages = [SYSTEM, *users(1), *batch(3), *tail]
                self.assertEqual(recent_history(messages), [SYSTEM, *tail])

    def test_plain_history_keeps_latest_29(self):
        messages = [SYSTEM, *users(50)]
        self.assertEqual(recent_history(messages), [SYSTEM, *messages[-29:]])

    def test_oversized_last_batch_leaves_no_replayable_context(self):
        messages = [SYSTEM, *users(1), *batch(29)]
        self.assertEqual(recent_history(messages), [SYSTEM])
        self.assertEqual(recent_history([*messages, *users(1)]), [SYSTEM, *users(1)])
