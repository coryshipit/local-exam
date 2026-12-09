# Local Exam

[中文说明](README.zh.md)

Take an exam in your browser on this computer. Each question has four choices. No account, installer, or network service is required. Answer keys stay hidden during the exam. After you submit, this computer shows which answers were right and your score.

## Run

You need Python 3.9 or newer. macOS, Linux, and Windows can all start it, with no extra packages. Windows uses the standard-library file lock so two programs cannot write the same answer record.

From the project directory:

```bash
python3 server.py --demo
```

Open <http://127.0.0.1:8765> and click Start. The practice quiz has three original questions, so you do not need a file. If the port is busy, add `--port 8766`.

The practice quiz is created in the language selected on the first visit. Later visits keep that paper. Switching language changes the page text, not the questions.

Use your own paper:

```bash
python3 server.py --paper examples/paper.en.json
```

Answer records go to `records/` in the current directory. That folder is ignored by Git. To use another folder:

```bash
python3 server.py --paper questions.json --data-dir /path/to/records
```

Starting again with the same paper resumes the latest attempt. `--new-attempt` starts another round and keeps the old one. `--attempt <ID>` resumes a specific round. The terminal prints the attempt ID.

Ctrl+C stops the server. Closing the browser does not submit and does not stop the server. After a successful submit and export, the server exits in about five minutes. The answer files remain.

## Language

The page has 中文 / English. The choice is saved in this browser. If you have not chosen, it follows the browser language, and uses English when that language is not Chinese.

Only the interface is translated. Question text, choices, and notes stay as written. Saved confidence values use stable codes (`unset`, `sure`, `unsure`, `guess`). The Markdown summary is written in the language selected when you submit. JSON field names stay in English.

## Paper format

Write a UTF-8 JSON file with a title, a stem, four choices, and the correct answer. Choice order is A, B, C, D. The program assigns question numbers, IDs, fingerprints, and option mapping.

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

A paper can contain 1 to 500 questions. Each question needs exactly four non-empty choices, and `answer` must be A, B, C, or D. Multiple selection, images, and complex layout are not supported.

Copyable examples: `examples/paper.en.json` and `examples/paper.json`.

## While you are answering

- Choose an answer, mark a question for review, and optionally add confidence and a note.
- Each change is sent to the local server. The page says Saved only after the server confirms it.
- A failed save can be retried. Refreshing loses changes that have not been saved.
- If two tabs edit at once, the older version cannot overwrite the newer one.
- You cannot submit while a save is unfinished. Unanswered questions are mentioned before submit.
- After submit, answers are locked. Submitting again does not create another record.
- The export is a JSON answer file and a Markdown summary. If export fails, submit again or reopen the submitted attempt to fill in the files. An existing export with different content is not overwritten.

## Data and privacy

Records stay in the local folder you choose. They are not uploaded. Files are not encrypted. They are protected only by the current computer user's file permissions, so this is not a confidential or anti-cheating system for a shared computer.

During the exam, the page and public API do not include answer keys. After submit, the page shows right and wrong answers, the correct choice, and the score. The exported files include the answer key, your choices, and notes. Do not commit `records/` or send those files to someone who should not have them.

Times are stored as comparable UTC timestamps. File names use the local time of the computer running the server. Do not change the system clock during an attempt.

## Check

```bash
python3 -m unittest test_server.py -v
```

## License

MIT. See `LICENSE`.
