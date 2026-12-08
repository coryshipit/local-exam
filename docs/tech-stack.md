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

考试过程中，标准答案只留在服务端。交卷后，服务端在本机比对并把对错和成绩返回页面。这不是基金备考项目的评分或同步流程。

展示文本、选项映射和交卷比对都在本仓库完成。本仓库不导入原项目的 `test_runtime`，也不读取准入凭据、热身卷、小测或冻结题单。

## Project Structure

- `server.py`：本地服务、试卷校验、作答状态和导出
- `static/`：答题页
- `test_server.py`：使用临时目录和原创合成数据的测试
- `examples/paper.json`：可复制的原创示例卷
- `docs/`：项目上下文
- `README.md`：启动、试卷格式和隐私说明
- `reference/`：本地交接材料，不进入版本控制
- `records/`：默认作答记录目录，不进入版本控制

## Key Dependencies

- 运行时只使用 Python 标准库。不为了框架、数据库、前端构建或 Windows 文件锁增加必须安装的第三方包。
- 本仓库没有第三方 import，也不依赖原项目模块。
- 数据目录锁使用 `fcntl`。Windows 文件锁尚未适配，第一版不为此引入新依赖。
- 不使用账号、云端服务或前端 CDN。

## Data / API

- 输入字段是 `title`、`questions[].stem`、`questions[].options` 和 `questions[].answer`。`options` 正好四项，顺序就是 A、B、C、D；`answer` 为这些字母之一。题号、题目 ID、内容指纹和 O1–O4 选项映射由程序生成。
- 不接受基金备考的准入凭据、科目字段、热身卷或小测结构。第一版也不读取原冻结题单。
- 输出：JSON 答卷和 Markdown 摘要，包含题目及选项映射、用户答案、把握度、备注、起止时间，以及交卷后的本机比对结果。
- 考试过程中，`/api/state` 和静态文件不包含标准答案。交卷后的状态响应才返回对错、正确答案和成绩。
- 默认记录目录是运行目录下的 `records/`，可用 `--data-dir` 改。时间以 UTC 保存，导出文件名使用运行电脑的本地时间。
- 导出包含标准答案、成绩和个人作答信息。默认记录目录已加入忽略规则。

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

已覆盖启动与恢复、保存失败不宣称成功、版本冲突、交卷锁定、导出失败后补齐、不覆盖不一致的导出、交卷后本机成绩，以及考试过程中不泄露标准答案。成功交卷后的自动关闭也有测试。原项目的历史验收不算本仓库通过。

## Build & Release

没有构建、打包或发布流程。许可证为 MIT，文本见仓库根目录的 `LICENSE`。远程仓库是 `https://github.com/coryshipit/local-exam.git`。远程上已有基础文档提交，不代表工具已经发布。

## Engineering Rules

- 不把数据库、Web 框架、前端构建、容器或云服务写成运行前提。
- 不迁入 `test_runtime`、基金题库、准入凭据、小测脚本或原冻结题单的读取逻辑。
- 示例题使用原创合成题，不使用真实试卷或作答记录。
- 考试过程中，标准答案不得进入公共 API 或前端静态资源。
- 仓库根目录的 `reference/` 只保留在本机，不进入版本控制。
- 不提交密钥、真实答卷和个人信息。默认记录目录 `records/` 不进入版本控制。
- 未适配 Windows 之前，不宣称支持 Windows。
