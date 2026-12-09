# Tech Stack

## Overview

用 Python 标准库提供本机网页服务，静态页面随项目提供。用户已有 Python 就能运行，不增加安装步骤。

## Stack

- Language: Python 3.9+
- Framework: 无 Web 框架，使用标准库 HTTP 服务
- Runtime: 本机 Python 进程，默认只监听本机
- UI: 随项目提供的 HTML、CSS、JavaScript；无构建步骤，无 CDN
- Storage: 本地 JSON 状态和导出文件；不加密，不使用数据库
- Testing: 标准库 `unittest`，测试在 `test_server.py`
- Build: 直接运行源码，不要求前端构建、虚拟环境或容器
- Distribution / Deployment: 克隆或下载后用 Python 直接运行。不把安装包、Docker 或云端部署作为使用前提

## Architecture

本地服务负责读取简单试卷、生成题号与完整性校验数据、保存作答、处理版本冲突、交卷锁定和导出。静态页面负责展示和采集。

考试过程中，标准答案只留在服务端。交卷后，服务端在本机比对并把对错和成绩返回页面。展示文本、选项映射和交卷比对都在本仓库完成。

## Project Structure

- `server.py`：本地服务、试卷校验、作答状态和导出
- `static/`：答题页
- `test_server.py`：使用临时目录和原创合成数据的测试
- `examples/paper.json`：可复制的原创示例卷
- `docs/`：项目上下文
- `README.md`：启动、试卷格式和隐私说明
- `reference/`：本地笔记，不进入版本控制
- `records/`：默认作答记录目录，不进入版本控制

## Key Dependencies

- 运行时只使用 Python 标准库。不为了框架、数据库、前端构建或文件锁增加必须安装的第三方包。
- 本仓库没有第三方包。
- 数据目录锁在 macOS 和 Linux 上使用 `fcntl`，在 Windows 上使用标准库 `msvcrt`。不额外安装锁库。
- 不使用账号、云端服务或前端 CDN。

## Data / API

- 输入字段是 `title`、`questions[].stem`、`questions[].options` 和 `questions[].answer`。`options` 正好四项，顺序就是 A、B、C、D；`answer` 为这些字母之一。题号、题目 ID、内容指纹和 O1–O4 选项映射由程序生成。
- 只接受上述简单试卷。不读取其他来源的题单格式。
- 输出：JSON 答卷和 Markdown 摘要，包含题目及选项映射、用户答案、把握度、备注、起止时间，以及交卷后的本机比对结果。
- 考试过程中，`/api/state` 和静态文件不包含标准答案。交卷后的状态响应才返回对错、正确答案和成绩。
- 默认记录目录是运行目录下的 `records/`，可用 `--data-dir` 改。时间以 UTC 保存，导出文件名使用运行电脑的本地时间。
- 导出包含标准答案、成绩和个人作答信息。默认记录目录已加入忽略规则。

## Language

界面支持中文和英文。用页面内的词表切换，不安装翻译库，也不增加构建步骤。

- 页面提供「中文 / English」。选择保存在本机浏览器，不需要账号。
- 没有选择过时，跟随浏览器语言；浏览器不是中文则使用英文。
- 只翻译界面。用户编写的题干、选项和备注不翻译。
- 已保存的把握程度等枚举使用稳定代码，例如 `sure`。页面按当前语言显示文字。
- 服务端错误返回代码，由页面显示对应语言的句子。
- 交卷时的 Markdown 使用当时选择的语言。JSON 继续使用英文字段名。
- 演示题按第一次打开时的语言生成。英文示例在 `examples/paper.en.json`。
- GitHub 入口说明是英文 `README.md`，中文说明在 `README.zh.md`。`docs/` 继续用中文。

## Development

在仓库根目录运行：

```bash
python3 server.py --demo
python3 server.py --paper examples/paper.json
python3 -m unittest test_server.py -v
```

演示不需要用户先准备试卷。`--port` 改端口，`--data-dir` 改记录目录。没有安装命令。

## Testing

运行 `python3 -m unittest test_server.py -v`。测试使用临时目录和原创合成数据，并会启动真实的本机 HTTP 服务。

已覆盖启动与恢复、保存失败不宣称成功、版本冲突、交卷锁定、导出失败后补齐、不覆盖不一致的导出、交卷后本机成绩，以及考试过程中不泄露标准答案。成功交卷后的自动关闭也有测试。

## Build & Release

没有构建、打包或发布流程。许可证为 MIT，文本见仓库根目录的 `LICENSE`。远程仓库是 `https://github.com/coryshipit/local-exam.git`。远程上已有基础文档提交，不代表工具已经发布。

## Engineering Rules

- 不把数据库、Web 框架、前端构建、容器或云服务写成运行前提。
- 不把题库、真实答卷或个人信息放进仓库。
- 示例题使用原创合成题，不使用真实试卷或作答记录。
- 考试过程中，标准答案不得进入公共 API 或前端静态资源。
- 仓库根目录的 `reference/` 只保留在本机，不进入版本控制。
- 不提交密钥、真实答卷和个人信息。默认记录目录 `records/` 不进入版本控制。
- 未在真实 Windows 电脑上跑过完整测验之前，不把 Windows 写成已经验收通过。
- 不为界面语言增加翻译库、前端构建或运行时依赖。
- 不把某种语言的界面句子写进已保存的答卷字段。
