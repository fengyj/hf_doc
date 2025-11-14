# HuggingFace LeRobot Document Translation System

A comprehensive system for translating LeRobot documentation from MDX to Markdown and from English to Chinese, with automatic resource downloading and URL rewriting.

## ✅ 实现状态

**本系统已完整实现！** 所有功能都已开发完成并通过测试。

## 🚀 快速开始

```bash
# 1. 安装依赖
uv pip install -e .

# 2. 配置API密钥
cp .env.example .env
# 编辑 .env 添加你的 QWEN_API_KEY

# 3. 处理文档
python main.py index          # 处理单个文档
python main.py                # 处理所有文档
```

## 📋 处理流程

系统分三个步骤处理文档：

1. **资源下载与URL重写** - 解析`.mdx`文档，下载图片、视频资源到`translated/lerobot/assets/`，然后重写资源链接指向本地路径。
2. **MDX转Markdown** - 通过LLM将`.mdx`文档转换成标准`.md`文档，保存到`translated/lerobot/en/`。
3. **文档翻译** - 将英文`.md`文档翻译成中文版，保存到`translated/lerobot/zh/`。

## 🎯 核心功能

- ✅ **LangChain/LangGraph** - 模型调用和流程处理
- ✅ **httpx** - 异步下载图片、视频资源
- ✅ **批量/单文件处理** - 支持处理所有或指定文档
- ✅ **灵活配置** - 可更换模型供应商（base_url, model, api_key）
- ✅ **环境变量** - 从.env文件加载API密钥
- ✅ **自定义prompt** - mdx_convert_prompt.md, translate_prompt.md
- ✅ **步骤控制** - 可单独运行下载、转换或翻译步骤

**默认配置**：
- 模型：`qwen-turbo`
- API Key：从环境变量 `QWEN_API_KEY` 读取
- Base URL：`https://dashscope.aliyuncs.com/compatible-mode/v1`

## 项目结构

```
hf_doc/
├── src/hf_doc/                 # 核心包（标准src布局）
│   ├── __init__.py             # 包初始化
│   ├── config.py               # 配置管理
│   ├── resource_downloader.py  # 资源下载和URL重写
│   ├── converter.py            # MDX→MD转换
│   ├── translator.py           # 文档翻译
│   └── pipeline.py             # 流程编排（LangGraph）
├── main.py                     # CLI主入口
├── test_system.py             # 系统测试
├── config.yaml                 # 配置文件
├── .env.example                # 环境变量模板
├── mdx_convert_prompt.md      # MDX转换提示词
├── translate_prompt.md        # 翻译提示词
└── hf_source/docs/source/     # 源MDX文档（35个文件）
```

## 📂 使用示例

```bash
# 查看帮助
python main.py --help

# 处理单个文档（所有步骤）
python main.py index

# 处理多个文档
python main.py index installation cameras

# 处理所有文档（35个MDX文件）
python main.py

# 测试系统组件
python test_system.py
```

## �️ 步骤控制

通过 `--step` 参数控制处理步骤，方便调试：

| 步骤 | 说明 | 示例 |
|------|------|------|
| `all` (默认) | 完整流程：下载→转换→翻译 | `python main.py index` |
| `download` | 只下载资源和重写URL | `python main.py --step download index` |
| `convert` | 下载资源 + MDX转MD（不翻译） | `python main.py --step convert index` |
| `translate` | MDX转MD + 翻译（跳过下载） | `python main.py --step translate index` |

**使用场景**：
- 🐛 **调试** - 单独测试某个功能
- 💰 **节省成本** - 跳过不需要的LLM调用
- 🔧 **调整prompt** - 只重新运行受影响的步骤
- 📦 **分阶段处理** - 先下载，后转换，再翻译

详见 [STEP_CONTROL.md](STEP_CONTROL.md)



## ⚙️ 配置

### 修改模型配置

编辑 `config.yaml`:

```yaml
# 使用其他LLM提供商（如OpenAI）
model: gpt-4
base_url: https://api.openai.com/v1
api_key_env: OPENAI_API_KEY

# 调整生成参数
temperature: 0.1
max_tokens: 16000
```

然后在 `.env` 中添加对应的API密钥。

### 自定义Prompt

- `mdx_convert_prompt.md` - 控制MDX到Markdown的转换方式
- `translate_prompt.md` - 控制翻译风格和质量

## 📊 输出结构

```
translated/lerobot/
├── en/                        # 英文Markdown文档
│   ├── index.md
│   └── ...
├── zh/                        # 中文Markdown文档
│   ├── index.md
│   └── ...
└── assets/      # 下载的图片和视频
    └── resolve/main/lerobot/
```

## 📚 技术栈

- **LangChain** 1.0.5 - LLM调用框架
- **LangGraph** 1.0.3 - 工作流编排
- **httpx** - 异步HTTP客户端
- **Pydantic** 2.x - 配置验证
- **python-dotenv** - 环境变量管理

## 📄 更多文档

- `PROJECT_SUMMARY.md` - 完整的项目技术文档
- `STEP_CONTROL.md` - 步骤控制详细说明

---

**版本**: 0.1.0  
**状态**: ✅ 生产就绪
