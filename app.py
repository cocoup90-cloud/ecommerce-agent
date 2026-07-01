"""电商经营助手 Agent —— FastAPI 后端 + 单页 HTML 前端。"""
import json
from pathlib import Path
from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel
import uvicorn

import config
import agent
import kb

app = FastAPI()


@app.get("/", response_class=HTMLResponse)
async def root():
    return Path(__file__).parent.joinpath("index.html").read_text(encoding="utf-8")


@app.get("/api/status")
async def status(api_key: str = Query(default="")):
    key = api_key or config.DEEPSEEK_API_KEY
    return {
        "products": kb.count(),
        "kb_available": kb.is_available(),
        "api_ok": bool(key),
    }


class ChatReq(BaseModel):
    message: str
    history: list = []
    task: str = ""
    mode: str = "chat"
    api_key: str = ""


def load_ref_doc(task_name: str) -> str:
    if not task_name:
        return ""
    docs_dir = config.DOCS_DIR
    if not docs_dir.exists():
        return ""
    clean = task_name.replace(" ", "").replace("　", "")
    matches = []
    for f in sorted(docs_dir.glob("*.md")):
        stem = f.stem
        if stem == clean or stem == task_name:
            matches = [f]
            break
        if clean in stem or stem in clean:
            matches.append(f)
    if not matches:
        return ""
    return "\n\n---\n\n".join(
        f"【{f.stem}】\n\n{f.read_text(encoding='utf-8')}" for f in matches
    )


class PlanReq(BaseModel):
    task: str
    api_key: str = ""


@app.post("/api/plan")
async def plan_fields(req: PlanReq):
    doc = load_ref_doc(req.task)
    if not doc:
        return {"fields": [], "has_doc": False}
    key = req.api_key or config.DEEPSEEK_API_KEY
    if not key:
        return {"fields": [], "has_doc": bool(doc), "error": "no_api_key"}
    try:
        from openai import OpenAI
        client = OpenAI(api_key=key, base_url=config.DEEPSEEK_BASE_URL)
        resp = client.chat.completions.create(
            model=config.DEEPSEEK_MODEL,
            messages=[{"role": "user", "content":
                f"以下是「{req.task}」的参考文档：\n\n{doc}\n\n"
                f"分析这份文档需要哪些关键信息才能填写完整，列出3-6个字段名（简短，如「产品名称」「立项背景」），"
                f"以JSON数组返回，只返回数组，不要其他内容。"}],
            temperature=0.3,
            max_tokens=200,
        )
        import re
        text = resp.choices[0].message.content
        match = re.search(r'\[.*?\]', text, re.DOTALL)
        fields = json.loads(match.group()) if match else []
        return {"fields": fields, "has_doc": True}
    except Exception as e:
        return {"fields": [], "has_doc": bool(doc), "error": str(e)}


@app.post("/api/chat")
async def chat_stream(req: ChatReq):
    async def generate():
        key = req.api_key or config.DEEPSEEK_API_KEY
        if not key:
            yield f"data: {json.dumps({'t': '⚠️ 请先在右上角设置中填入 DeepSeek API Key。'})}\n\n"
            yield "data: [DONE]\n\n"
            return
        try:
            from openai import OpenAI
            client = OpenAI(api_key=key, base_url=config.DEEPSEEK_BASE_URL)
            ref_doc = load_ref_doc(req.task)
            messages, _ = agent.build_messages(req.message, req.history, ref_doc=ref_doc, api_key=key)
            max_tokens = 600 if req.mode == "gather" else 2000
            stream = client.chat.completions.create(
                model=config.DEEPSEEK_MODEL,
                messages=messages,
                stream=True,
                temperature=0.7,
                max_tokens=max_tokens,
            )
            for chunk in stream:
                text = chunk.choices[0].delta.content or ""
                if text:
                    yield f"data: {json.dumps({'t': text})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'t': f'❌ 出错：{e}'})}\n\n"
        finally:
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860)
