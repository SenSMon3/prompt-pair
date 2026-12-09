import unittest
from unittest.mock import patch

import httpx

from backend.services import ollama_bridge as api


class StreamTests(unittest.IsolatedAsyncioTestCase):
    async def feed(self, events, status=200):
        async def handle(req):
            self.assertEqual(req.url.path, "/api/chat")
            self.assertEqual(req.url.host, "127.0.0.1")
            return httpx.Response(status, text=events)

        client = httpx.AsyncClient(transport=httpx.MockTransport(handle))
        with patch.object(api.httpx, "AsyncClient", return_value=client):
            return await api.generate_once("sample", "test-model")

    async def test_content_and_thinking_stay_separate(self):
        reply = await self.feed(
            '{"message":{"thinking":"internal"}}\n\n'
            '{"message":{"content":"图"}}\n'
            '{"message":{"content":"像"},"done":true}\n'
        )
        self.assertEqual(reply["content"], "图像")
        self.assertEqual(reply["thinking"], "internal")

    async def test_bad_response(self):
        for events in (
            "{bad",
            '{"done":"true"}',
            "{}",
            "[]",
            '{"message":{"content":5},"done":true}',
            '{"error":"not found"}',
            '{"message":7,"done":true}',
        ):
            with self.subTest(events=events), self.assertRaises(RuntimeError):
                await self.feed(events)

    async def test_non_success(self):
        with self.assertRaisesRegex(RuntimeError, "404"):
            await self.feed("model missing", 404)

    async def test_lost_last_event(self):
        with self.assertRaisesRegex(RuntimeError, "done"):
            await self.feed('{"message":{"content":"voice"}}\n')

    async def test_cutoff_not_scored(self):
        with self.assertRaisesRegex(RuntimeError, "num_predict"):
            await self.feed(
                '{"done":true,"done_reason":"length","message":{"content":"写作"}}'
            )
