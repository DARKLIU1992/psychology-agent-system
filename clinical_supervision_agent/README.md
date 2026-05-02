# 心理咨询师临床材料整理与督导协作 Agent

这是一个可运行的 MVP 原型，用于展示「心理咨询师临床材料整理与督导协作 Agent」的完整工作流。

## 项目定位

本项目不替代心理咨询师诊断、治疗或危机干预，只作为咨询师的专业辅助系统，帮助完成：

1. 咨询材料清洗与隐私脱敏
2. 访谈信息结构化整理
3. 风险线索提示
4. 精神动力学 / 自体心理学 / 家庭系统等多视角个案概念化
5. 下一次咨询与督导准备建议
6. 多场景文档生成：内部专业版、学校汇报版、督导讨论版、家长沟通版、匿名案例教学版
7. 质量复核：隐私、证据、风险、语言风格检查

## 技术栈

- Python 3.10+
- Streamlit：交互式 Web 页面
- OpenAI Python SDK：调用兼容 OpenAI Chat Completions 的模型接口
- python-dotenv：读取环境变量

## 快速开始

### 1. 安装依赖

```bash
cd clinical_supervision_agent
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env`：

```bash
cp .env.example .env
```

然后填写：

```bash
OPENAI_API_KEY=你的API_KEY
OPENAI_BASE_URL=
OPENAI_MODEL=gpt-4o-mini
```

如果你使用的是兼容 OpenAI 协议的第三方模型服务，可以填写 `OPENAI_BASE_URL`。

### 3. 启动

```bash
streamlit run app.py
```

打开浏览器后，把逐字稿、访谈记录、量表信息、咨询师观察粘贴进去，点击「运行完整 Agent 工作流」。

## 目录结构

```text
clinical_supervision_agent/
├── app.py                 # Streamlit 前端
├── agent_core.py          # 多 Agent 编排核心
├── prompts.py             # 各子 Agent 提示词
├── schemas.py             # 结构化输出 JSON Schema
├── privacy.py             # 隐私脱敏与风险关键词工具
├── sample_case.txt        # 示例材料
├── requirements.txt
├── .env.example
└── README.md
```

## 安全边界

- 输出只作为咨询师复核材料，不作为自动诊断结论。
- 高风险线索只做提示，最终判断需由专业人员结合访谈和当地伦理规范处理。
- 使用真实材料前，请先获得必要授权，并删除姓名、电话、身份证、住址、学校、公司等可识别信息。
