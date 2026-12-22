import json
import unittest
from unittest.mock import patch

from integrations.nvidia.client import NVIDIAClient


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.payload


class NVIDIAToolCallTests(unittest.TestCase):
    def test_tool_calls_are_returned_without_text_and_tools_are_sent(self):
        tool_call = {
            "id": "call-1",
            "type": "function",
            "function": {"name": "browser_status", "arguments": "{}"},
        }
        response = FakeResponse({
            "model": "lab-model",
            "choices": [{
                "finish_reason": "tool_calls",
                "message": {"role": "assistant", "content": None, "tool_calls": [tool_call]},
            }],
        })
        client = NVIDIAClient("https://nvidia.example/v1", "lab-model", "fake-key")
        tool_schema = [{"type": "function", "function": {"name": "browser_status"}}]
        captured = {}

        def fake_urlopen(request, timeout):
            captured["request"] = request
            captured["timeout"] = timeout
            return response

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            result = client.chat(
                [{"role": "user", "content": "inspect"}],
                max_tokens=128,
                enable_thinking=False,
                tools=tool_schema,
                tool_choice={"type": "function", "function": {"name": "browser_status"}},
            )

        body = json.loads(captured["request"].data.decode("utf-8"))
        self.assertEqual(result["content"], "")
        self.assertEqual(result["tool_calls"], [tool_call])
        self.assertEqual(result["finish_reason"], "tool_calls")
        self.assertEqual(body["tools"], tool_schema)
        self.assertEqual(body["tool_choice"], {"type": "function", "function": {"name": "browser_status"}})
        self.assertFalse(body["chat_template_kwargs"]["enable_thinking"])

    def test_existing_calls_keep_thinking_enabled_without_tools(self):
        response = FakeResponse({"choices": [{"message": {"content": "ok"}}]})
        client = NVIDIAClient("https://nvidia.example/v1", "model", "fake-key")
        captured = {}

        def fake_urlopen(request, timeout):
            captured["request"] = request
            return response

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            result = client.chat([{"role": "user", "content": "hello"}], 32)

        body = json.loads(captured["request"].data.decode("utf-8"))
        self.assertEqual(result["content"], "ok")
        self.assertTrue(body["chat_template_kwargs"]["enable_thinking"])
        self.assertNotIn("tools", body)


if __name__ == "__main__":
    unittest.main()
