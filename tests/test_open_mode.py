"""Open-model mode: public ko sirf Qwen3 (seedha LLM). MUS profiles/Talashly pipeline/canned jawab band."""
import asyncio
import json

import httpx

from engine import chat as C
from engine import models as M
from engine.server import create_app
from tests.helpers import make_cfg


def build(tmp_path, open_model=True):
    cfg = make_cfg(tmp_path, brain={"live_research": False})
    cfg["chat"].update(anon_rate_per_min=10**6, open_model=open_model)
    cfg["server"]["rate_per_min"] = 10**6
    return create_app(cfg, seeds=[], sources=[], crawl=False)


async def ask(c, q, history=None, model="mus-7.01-deep", cid="open-test-client-0001"):
    text, ev, done = "", None, {}
    async with c.stream("POST", "/api/chat", json={"message": q, "private": True, "model": model, "history": history or []},
                        headers={"X-Client-Id": cid}, timeout=30) as r:
        assert r.status_code == 200
        async for line in r.aiter_lines():
            if line.startswith("event: "):
                ev = line[7:]
            elif line.startswith("data: ") and ev:
                d = json.loads(line[6:])
                if ev == "token":
                    text += d
                elif ev == "done":
                    done = d
    return text, done


def test_open_mode_single_model_direct_llm_and_pages(tmp_path, monkeypatch):
    seen = {}

    async def fake_stream(cfg, msgs, max_tokens=1500, temperature=0.5):
        seen["msgs"], seen["max"] = msgs, max_tokens
        for t in ("Qwen ", "says hi"):
            yield t
    monkeypatch.setattr(C, "stream_chat", fake_stream)
    app = build(tmp_path)

    async def go():
        async with app.router.lifespan_context(app):
            c = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t")
            m = (await c.get("/api/models")).json()
            assert [x["id"] for x in m["models"]] == ["qwen3"] and m["default"] == "qwen3"
            assert (await c.get("/v1/models")).status_code in (200, 401)
            # purana model naam bhi chale, aur "hello" par Talashly ka canned jawab nahi
            text, done = await ask(c, "hello", history=[{"role": "user", "content": "hi"}, {"role": "assistant", "content": "yo"}])
            assert text == "Qwen says hi" and done["mode"] == "llm-direct" and done["model"] == "qwen3"
            assert seen["msgs"][0]["role"] == "system" and "Qwen3" in seen["msgs"][0]["content"] and "Talashly" not in seen["msgs"][0]["content"]
            assert [m_["content"] for m_ in seen["msgs"][1:]] == ["hi", "yo", "hello"] and seen["max"] >= 700   # quality lane
            home = (await c.get("/")).text
            assert "Qwen3" in home and "Talashly" not in home and "noindex" in home
            assert "Disallow: /" in (await c.get("/robots.txt")).text
            r = await c.get("/about", follow_redirects=False)
            assert r.status_code == 302
    asyncio.run(go())
    M.OPEN_ONLY = False


def test_open_mode_busy_when_llm_gives_nothing(tmp_path, monkeypatch):
    async def dead(cfg, msgs, max_tokens=1500, temperature=0.5):
        raise RuntimeError("no node")
        yield ""
    monkeypatch.setattr(C, "stream_chat", dead)
    app = build(tmp_path)

    async def go():
        async with app.router.lifespan_context(app):
            c = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t")
            text, done = await ask(c, "What is the capital of France?")
            assert done["mode"] == "busy" and "busy" in text.lower(), (text, done)
    asyncio.run(go())
    M.OPEN_ONLY = False


def test_talashly_mode_still_available(tmp_path):
    app = build(tmp_path, open_model=False)

    async def go():
        async with app.router.lifespan_context(app):
            c = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t")
            ids = [x["id"] for x in (await c.get("/api/models")).json()["models"]]
            assert "mus-7.01" in ids and len(ids) > 1
    asyncio.run(go())
