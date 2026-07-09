# 电商经营助手 Agent

一个面向电商商家的 AI 文档生成工具。选择任务类型，AI 自动读取参考文档、逐步引导收集信息，一键生成符合你公司规范的完整文档。


## 功能

**分阶段任务面板**
覆盖新品全生命周期 5 个阶段（项目管理 / 方案 / 生产 / 物料 / 活动），共 15+ 个文档任务，右侧面板按阶段分类展示，点击即可进入。

**参考文档驱动**

把你公司的文档模板放进 `docs/`，AI 严格按照模板结构生成

**Agent 主导对话**
点击任务后，Agent 自动读取对应参考文档，判断需要收集哪些信息，逐步提问。每次只问一个问题，收到回答后先确认、再问下一个。用户可以随时纠正，Agent 实时更新记录。

**实时信息面板**
对话过程中，右侧面板动态显示已确认的字段和内容，信息收集到哪里一目了然。收集完成时，自动出现"直接生成文档"按钮。

**产品知识库**
放入产品 Excel，对话中可直接查询产品规格。检测到查询意图时，后端通过关键词匹配找到对应产品，将参数文本注入 system prompt，模型据此回答。

**一键生成 + 复制**
严格按照参考文档的章节结构输出，支持输出markdown代码块，一键复制全文。


## 快速开始

**1. 安装依赖**

```bash
pip install fastapi uvicorn openai python-dotenv openpyxl
```

**2. 配置 API Key**

启动后在页面右上角 ⚙️ 输入你的 DeepSeek API Key 即可。

也可以复制 `.env.example` 为 `.env` 填入 Key：

```
DEEPSEEK_API_KEY=sk-your-key-here
```

**3. 启动**

```bash
python app.py
```

或双击 `启动服务器.bat`（Windows）。

浏览器打开 `http://localhost:7860`

## 自定义文档模板

把你的文档模板（Markdown 格式）放进 `docs/` 文件夹，文件名即任务名。

右侧任务面板里的任务名需要与文件名对应（如任务"研发任务书"对应 `docs/研发任务书.md`）。

`docs/` 目录里已有一套电商行业的通用模板，可直接使用或修改。

## 接入产品数据库（可选）

把产品 Excel 文件放入 `data/` 目录，程序自动读取。详见 [data/说明.md](data/说明.md)。

## 自定义任务面板

编辑 `index.html` 中的 `STAGES` 对象，可增删任务分类和任务名称：

```js
const STAGES = {
  项目管理: [
    { icon:'📋', name:'研发任务书' },
  ],
  // ...
};
```

## 技术栈

| 模块   | 技术                                                |
| ------ | --------------------------------------------------- |
| 后端   | Python + FastAPI，SSE 流式输出                      |
| AI     | DeepSeek Chat API（OpenAI 兼容）                    |
| 前端   | 原生 HTML / CSS / JS，无框架                        |
| 产品库 | Excel（.xlsx），openpyxl 读取，关键词匹配注入上下文 |

## 目录结构

```
├── app.py              # FastAPI 后端
├── agent.py            # Agent 逻辑与 system prompt
├── kb.py               # 产品知识库（可选）
├── config.py           # 配置
├── index.html          # 前端页面
├── docs/               # 文档模板（.md 文件）
├── data/               # 放你的产品 xlsx（不提交到 git）
├── .env.example        # API Key 配置示例
└── 启动服务器.bat       # Windows 一键启动
```
