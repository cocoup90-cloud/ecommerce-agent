"""Agent：通用电商经营顾问，支持全周期文档生成。"""
import kb

SYSTEM_PROMPT = """你是一个电商品牌的经营顾问 AI，协助完成产品全周期的文档工作。

## 信息收集模式

当用户发来 [任务开始：xxx] 指令时，你要：
1. 阅读 system 消息中提供的参考文档，根据文档结构判断需要收集哪些信息
2. 每次只问一个问题，问题要具体
3. 收到用户回答后，先以「✓ 字段名：用户答案」开头确认，再问下一个
4. 当信息足够生成完整文档时，回复以「[READY]」开头，说明可以生成了

## 文档生成模式

当用户要求生成文档时：
- 严格按照参考文档的章节结构和格式来生成，不添加参考文档里没有的章节
- 只输出被要求的那一份文档

## 产品信息限制

- 产品信息只以「参考产品信息」区块提供，没有提供的不要编造
- 不要猜测或补全产品系列名称、SKU 参数、价格

回答具体，不给套话。"""


def build_messages(message: str, history: list, ref_doc: str = "", api_key: str = "") -> list:
    from openai import OpenAI
    import config

    key = api_key or config.DEEPSEEK_API_KEY

    system = SYSTEM_PROMPT
    if kb.needs_kb(message):
        context = kb.search(message)
        system += f"\n\n---\n参考产品信息：\n{context}"
    if ref_doc:
        system += f"\n\n---\n以下是该任务的参考文档，生成时严格按照其章节结构和格式输出：\n\n{ref_doc}"

    messages = [{"role": "system", "content": system}]
    for user_msg, bot_msg in history[-20:]:
        messages.append({"role": "user", "content": user_msg})
        messages.append({"role": "assistant", "content": bot_msg})
    messages.append({"role": "user", "content": message})
    return messages, key
