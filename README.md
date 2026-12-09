# Local Exam

English · [中文](#中文)

Take a single-answer exam in your browser, on this computer. Each question has exactly four choices. You pick one. No account, installer, or hosted service is required.

Answer keys stay hidden while you are answering. That matters when someone else wrote the questions. If you wrote the JSON yourself, you have already seen the answers. After you submit, this computer shows which answers were right and your score.

## Use the release package

Download [local-exam-0.1.0.zip](https://github.com/coryshipit/local-exam/releases/download/v0.1.0/local-exam-0.1.0.zip) from the [v0.1.0 release](https://github.com/coryshipit/local-exam/releases/tag/v0.1.0), then unzip it. You need Python 3.9 or newer. No extra packages.

The zip has two folders:

- `run/`: start here. This is the folder you use.
- `source/`: the full project, including tests and docs. You do not need it to run the exam.

```bash
cd local-exam-0.1.0/run
python3 server.py --demo
```

Open <http://127.0.0.1:8765>. On Windows, if `python3` is not available, use `py -3 server.py --demo` or `python server.py --demo`.

Answer records are written to `records/` inside the folder where you run the command. If you start from `run/`, they stay in `run/records/`.

## Get the code

```bash
git clone https://github.com/coryshipit/local-exam.git
cd local-exam
```

You can also download the ZIP from that repository and unzip it. Run the commands below from that folder. `records/` is created in the folder where you start the command, not necessarily next to the downloaded files.

## Quick start

You need Python 3.9 or newer. No extra packages.

On macOS, `python3` may be only a stub until the Xcode command-line tools, or another Python, is installed. On Windows, the command is often `python` or `py` instead of `python3`.

```bash
python3 server.py --demo
```

Open <http://127.0.0.1:8765> and click **Start**. The practice quiz has three original questions. If port 8765 is busy, add `--port 8766`.

There is no time limit and no countdown. Time starts when you click Start and does not pause if you refresh or close the page.

macOS and Linux can run it. Windows can start it, using the standard-library file lock. A complete exam has not yet been verified on a Windows computer.

## Your own questions

This does not open a PDF or Word file. You write a JSON file, then:

```bash
python3 server.py --paper questions.json
```

English and Chinese examples: `examples/paper.en.json`, `examples/paper.json`.

Records are written to `records/` in the current directory. That folder is not committed. To choose another folder:

```bash
python3 server.py --paper questions.json --data-dir /path/to/records
```

Only one server can use a record folder at a time. Start again with the same file to resume the latest attempt. The file must be byte for byte the same. A trailing newline is enough to start a new attempt and leave the old answers behind. `--new-attempt` starts another round and keeps the old one. `--attempt <ID>` resumes a specific round. The terminal prints the attempt ID when the file opens.

Ctrl+C stops the server. Closing the browser does not submit, and does not stop the server. After a successful submit, or when you reopen a submitted attempt, the server exits in about five minutes. The answer files remain.

## Language

The page has **中文 / English**. The choice is saved in this browser. If you have not chosen, it follows the browser language, and uses English when that language is not Chinese.

Only the interface is translated. Question text, choices, notes, and the paper title stay as written.

The practice quiz is created in the language of the first visit to that record folder. Later visits keep those questions. Switching language changes the page, not the paper.

Saved confidence values are `unset`, `sure`, `unsure`, or `guess`. The Markdown summary uses the language selected at submit time. JSON field names stay in English.

## Question file

UTF-8 JSON. Choice order is A, B, C, D. Do not write `A.` in the choice text, or the page will show it twice. The program assigns question numbers and the mapping from letters to choices.

```json
{
  "title": "A short quiz",
  "questions": [
    {
      "stem": "What is 2 + 3?",
      "options": ["4", "5", "6", "7"],
      "answer": "B"
    }
  ]
}
```

- `title` is required and must be 1–120 characters.
- 1 to 500 questions.
- Each question needs `stem`, `options`, and `answer`. A non-empty stem, exactly four non-empty choices, and `answer` of A, B, C, or D. Lower case is accepted.
- Extra fields, such as `explanation`, are ignored. A wrong field name, such as `question` or `choices`, is reported as a missing field.
- True/false questions and five-choice questions are not accepted. This version is single-answer with exactly four choices.
- No images or complex layout.

## While answering

- Choose an answer, mark a question for review, and optionally add confidence and a note.
- Each change is saved only after the server confirms it. The page then says saved.
- A failed save can be retried. Refreshing drops changes that have not been saved.
- Two tabs cannot overwrite each other with an older copy.
- You cannot submit while a save is unfinished. Unanswered questions are mentioned first.
- After submit, answers are locked. Submitting again does not create a second record.
- The result is a JSON answer file and a Markdown summary. If export fails, submit again or reopen the attempt to fill in the files. An existing export with different content is not overwritten.

## Data and privacy

Records stay in the folder you choose. They are not uploaded and not encrypted. They are protected only by your user account on this computer. This is not an anti-cheating system, and it is not suitable for a confidential exam on a shared computer.

During the exam, the page and its public API do not include answer keys. After submit, the page shows the correct choices and the score. The exported files also include the answer key, your choices, and notes. Do not commit `records/`, and do not send those files to someone who should not have them.

Times are stored in UTC. File names use the local time of the computer running the server. Do not change the system clock during an attempt.

## Check

```bash
python3 -m unittest test_server.py -v
```

## License

MIT. See [LICENSE](LICENSE).

## 中文

在本机浏览器完成单选考试。每题正好四个选项，只能选一个。不需要账号、安装包或托管服务。

考试过程中不显示标准答案。这在别人出题、你来答时有用。如果 JSON 是你自己写的，录入时已经看过答案。交卷后，这台电脑显示对错和成绩。

### 使用安装包

从 [v0.1.0 发布页](https://github.com/coryshipit/local-exam/releases/tag/v0.1.0) 下载 [local-exam-0.1.0.zip](https://github.com/coryshipit/local-exam/releases/download/v0.1.0/local-exam-0.1.0.zip)，然后解压。需要 Python 3.9 或更高版本，不必额外安装包。

压缩包里有两个文件夹：

- `run/`：从这里启动。这是实际使用的文件夹。
- `source/`：完整项目，含测试和文档。只运行考试时不需要它。

```bash
cd local-exam-0.1.0/run
python3 server.py --demo
```

打开 <http://127.0.0.1:8765>。Windows 上如果没有 `python3`，用 `py -3 server.py --demo` 或 `python server.py --demo`。

作答记录写在你运行命令时所在目录的 `records/`。从 `run/` 启动时，记录就在 `run/records/`。

### 取得代码

```bash
git clone https://github.com/coryshipit/local-exam.git
cd local-exam
```

也可以从该仓库下载 ZIP 并解压。下面的命令要在这个目录里运行。`records/` 写在你启动命令时所在的目录，不一定紧挨着下载下来的文件。

### 快速开始

需要 Python 3.9 或更高版本，不必额外安装包。

在 macOS 上，没装开发工具时 `python3` 可能只是空壳。在 Windows 上，命令常常是 `python` 或 `py`，而不是 `python3`。

```bash
python3 server.py --demo
```

打开 <http://127.0.0.1:8765>，点击「开始答题」。演示卷有三道原创题。8765 端口被占用时，加上 `--port 8766`。

没有时间限制，也不倒计时。从点击开始起计时；刷新或关闭页面不会暂停。

macOS 和 Linux 可以运行。Windows 可以启动，并使用标准库文件锁。完整考试尚未在 Windows 电脑上验收。

### 使用自己的题目

这里不能打开 PDF 或 Word。你要先写成 JSON，然后：

```bash
python3 server.py --paper questions.json
```

中英文示例：`examples/paper.json`、`examples/paper.en.json`。

作答记录默认写到当前目录的 `records/`，该目录不会进入 Git。指定其他目录：

```bash
python3 server.py --paper questions.json --data-dir /path/to/records
```

同一记录目录同时只能有一个服务。用同一个文件再次启动，会恢复最近一轮。文件必须逐字节相同。末尾多一个换行，也会另开一轮，旧答案不会接上。`--new-attempt` 另开一轮并保留旧记录。`--attempt <ID>` 恢复指定一轮。文件打开后，终端会打印 attempt ID。

Ctrl+C 关闭服务。关闭浏览器不会交卷，也不会停止服务。成功交卷后，或重新打开已交卷的记录时，服务大约五分钟后退出。答卷文件保留。

### 语言

页面上有「中文 / English」。选择保存在这台浏览器里。没有选过时，跟随浏览器语言；浏览器不是中文则使用英文。

只翻译界面。题干、选项、备注和试卷标题保持原文。

演示卷按该记录目录第一次打开时的语言生成。之后再打开，题目不变。切换语言只改变页面，不改试卷。

把握程度保存为 `unset`、`sure`、`unsure`、`guess`。Markdown 摘要使用交卷时选择的语言。JSON 字段名保持英文。

### 题目文件

使用 UTF-8 JSON。选项顺序是 A、B、C、D。选项文字里不要自己写 `A.`，否则页面会显示两遍。题号和字母到选项的对应由程序生成。

```json
{
  "title": "一次小测验",
  "questions": [
    {
      "stem": "2＋3等于多少？",
      "options": ["4", "5", "6", "7"],
      "answer": "B"
    }
  ]
}
```

- `title` 必填，长度为 1—120 个字符。
- 1 到 500 题。
- 每题需要 `stem`、`options`、`answer`。题干非空，正好四个非空选项，`answer` 为 A、B、C 或 D，小写也可以。
- 多写的字段，例如 `explanation`，会被忽略。字段名写错，例如 `question` 或 `choices`，会提示缺少对应字段。
- 判断题和五选一不能使用。这一版只做单选，且必须正好四个选项。
- 不支持图片或复杂排版。

### 作答时

- 可以选择答案、标记复查，并可选填写把握程度和备注。
- 只有服务端确认后，页面才显示已保存。
- 保存失败可以重试。刷新会丢失尚未保存的修改。
- 两个标签页不能用较旧的内容覆盖较新的保存。
- 保存未完成时不能交卷。交卷前会提示未答题。
- 交卷后答案锁定。再次交卷不会另建一份记录。
- 结果是 JSON 答卷和 Markdown 摘要。导出失败时，再次交卷或重新打开该轮即可补齐文件。已有且内容不同的导出不会被覆盖。

### 数据与隐私

记录只在你指定的目录里，不上传，也不加密。它只受这台电脑当前用户的文件权限保护，不是防作弊系统，也不适合在共用电脑上进行需要保密的考试。

考试过程中，页面和公共接口不包含标准答案。交卷后，页面显示正确答案和成绩。导出文件还包含标准答案、你的选择和备注。不要把 `records/` 提交到 Git，也不要把它发给不该看到这些内容的人。

时间以 UTC 保存。文件名使用运行服务的电脑的本地时间。作答过程中不要修改系统时钟。

### 检查

```bash
python3 -m unittest test_server.py -v
```

### 许可证

MIT。见 [LICENSE](LICENSE)。
