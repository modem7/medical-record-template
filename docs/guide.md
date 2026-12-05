# Guide

Back to the [README](../README.md).

## How it works

![Diagram: your record builds a GP document, a physiotherapist document, a communication sheet, a test results sheet and your personal record.](images/diagram-one-record.png)

You write your record once, in plain text files.
The picture shows what the tool builds for the invented example.
There is a GP document with a one-page summary, and a physiotherapist document.
There is also a communication sheet, a test results sheet and a personal record.

## Fill in your record

Each file starts with notes that say what goes in it, with examples.
A line that starts with `#` is a note. The build ignores it.
To use an example, remove the `# ` at the start of each of its lines.
Use spaces, not tabs. Keep the lines lined up as they are in the example.
Put text in double quotes if it contains a colon or ` #`.

| What you want to write | File |
|---|---|
| Your name, date of birth, health number, summary, diagnoses, how to work with you, background | `record/profile.yaml` |
| Symptoms and their effect on daily life | `record/symptoms.yaml` |
| Medicines, now and in the past | `record/medications.yaml` |
| Things that someone must follow up | `record/actions.yaml` |
| Conditions, test results, therapies | `record/health.yaml` |
| Your clinicians | `record/team.yaml` |
| The people you make documents for, and what each document shows | `record/audiences.yaml` |
| A list of your letters and reports | `documents/index.yaml`, with the files in `documents/` |
| Private thoughts and research, for your own document only | `notes/`, in files that end `.md` (make the folder yourself) |
| Original text that you pasted for an AI assistant, kept unchanged. The build never reads it | `sources/` |

A full invented example is in [`examples/robin-sample/`](../examples/robin-sample/).
Robin Sample is not a real person.

**Health number.** In `record/profile.yaml`, use `nhs_number` for an NHS number, or `health_id` with your own `label` and `number` for any other. Use one of them, not both. Put the number in double quotes.

**Source.** An entry can have a `source` line that says where the information came from.
Professional documents print it as `(Source: ...)`.
If it starts with `My update`, only your personal record shows it.
Do not put private words or file paths in a `source` line that others will see.

**Dates.** Write `2026`, `2026-03` or `2026-03-14`, as exactly as you know it.

## Choose your communication sentences

The communication sheet tells people how to communicate with you.
It shows your diagnoses and your `how_i_work` entries.
It also shows your name, date of birth and health number.
Reception staff and others may see it.

![The communication sheet built from the invented example record.](images/communication-sheet.png)

The picture shows the communication sheet for the invented Robin Sample.
It has the name, date of birth and health number, why the sheet exists, one request, a list of how Robin works best and two invented diagnoses.

In `record/profile.yaml`, under `how_i_work`, each ready-made sentence is already listed.
Remove the `# ` in front of a `- choice:` line to use that sentence.

| Question | Choice | Sentence |
|---|---|---|
| How should clinics contact you? | `contact-email` | Please contact me by email or letter. |
| How should clinics contact you? | `contact-text` | Please contact me by text message. |
| How should clinics contact you? | `contact-no-phone` | Please do not phone me if there is another way. |
| How should clinics contact you? | `contact-phone` | Phoning me is fine. |
| What helps during an appointment? | `help-plain-language` | Please use direct, plain language. |
| What helps during an appointment? | `help-one-question` | Please ask one question at a time. |
| What helps during an appointment? | `help-time` | Please give me time to think before I answer. |
| What helps during an appointment? | `help-next-steps` | Please tell me what happens next. |
| What helps if you get stuck? | `stuck-wait` | If I get stuck, please wait. |
| What helps if you get stuck? | `stuck-prep-sheet` | If I get stuck, please read my preparation sheet. |
| What helps if you get stuck? | `stuck-write` | If I get stuck, let me write or type my answer. |
| What helps if you get stuck? | `stuck-supporter` | If I get stuck, let the person supporting me help. |
| Which adjustments help? | `adjust-written-summary` | A written summary afterwards helps me. |
| Which adjustments help? | `adjust-longer` | A longer appointment helps me. |
| Which adjustments help? | `adjust-quiet-wait` | A quieter place to wait helps me. |
| Which adjustments help? | `adjust-touch` | Please warn me before you touch me. |
| Which adjustments help? | `adjust-changes` | Please warn me about changes. |

To add your own sentence, add a `text` line:

```yaml
how_i_work:
  - choice: contact-email
  - text: Written questions are easier for me than spoken ones.
```

## Who sees what

An **audience** is a person or group that you make a document for, such as `gp`.
Your audiences are listed in `record/audiences.yaml`.

![Diagram: a table of what you write on an entry and which documents can show it.](images/diagram-who-sees-what.png)

The picture shows the main rules. The table below adds what happens with no `for` line.
`for: [gp]` shows in the GP document and your personal record.
`for: [gp, communication]` also shows on the communication sheet.
`for: [all]` shows in all of these and on the test results sheet.
`for: []` and a `private_note` line show only in your personal record.
A document shows an entry only if it also includes that section.

| You write | Who sees the entry |
|---|---|
| `for: [gp]` | The `gp` document, and your personal record |
| `for: [gp, communication]` | Both of those documents, and your personal record |
| `for: [all]` | Every audience, including the communication sheet and the test results sheet |
| `for: []` | Your personal record only |
| No `for` line | The audiences in the file's `default_for` line. If the file has none, your personal record only |

- In the blank record, only `record/profile.yaml` has a `default_for` line. Its entries go to `gp` and `communication` unless you add `for`.
- A document shows an entry only if its audience also lists that section.
- `private_note` is a line on an entry that no professional document shows.
- Your personal record shows everything, including private notes and your `notes/` files. Do not hand it to anyone unless you mean to share all of it.
- The test results sheet (`additional`) shows the full detail of every result on it. Anyone who is given that sheet sees all of it.

`./build.sh` writes a file named `omitted.txt` beside each professional document.
It lists every whole entry that the document leaves out, and why.
It does not list parts of an entry, such as private notes or result detail, or your `notes/` files.
Read it. Look first at the entries under **Never marked for any audience**.
`omitted.txt` is for you only.

## Make your documents

![The first page of the GP document built from the invented example record.](images/gp-page1.png)

The picture shows page 1 of a longer GP document for the invented Robin Sample.
At the top are the name, date of birth and health number.
Then come why Robin is there, what Robin is asking for and a summary.
Then come diagnoses, how Robin works best, symptoms and things to chase.
Medications and the rest follow on later pages.

1. Check your record:

   ```bash
   ./build.sh check
   ```

   You should see: `Record is valid.`
2. Build every document:

   ```bash
   ./build.sh all
   ```

   You should see: lines that start with `wrote`. A line before them may count items never marked for any audience.
3. Read the `omitted.txt` file in each audience folder under `out/`.
   You should see: a list of what each document leaves out.
4. Refresh the PDF folder:

   ```bash
   ./pdfs.sh
   ```

   You should see: lines that start with `wrote pdfs/`, then a count of the PDFs.
5. Read every page of each PDF in `pdfs/`.
   You should see: only what you mean that person to see, with no page that breaks in a strange place.

To build one document only, name the audience, for example `./build.sh gp`.

Open the PDFs in `pdfs/` with any PDF reader.
On Windows with WSL, run `explorer.exe pdfs` to see them in Windows.
A PDF that you copy elsewhere stays there until you delete it.

`out/` is temporary and is not saved to GitHub.
`pdfs/` is saved to GitHub when you save your changes. It includes your personal record.

A longer professional document also gets a one-page summary, in a file that ends `_summary`.
If the summary would be longer than one page, the build tells you. Shorten your summary lines, asks or medicine notes.

## Appointments

![Diagram: four steps in a circle. Prepare a sheet, attend, record what happened, then update your record.](images/diagram-appointment-cycle.png)

First, write your questions in `prep.yaml`, build the sheet and read it.
Second, take the sheet to the appointment and use it to ask your questions.
Third, write what happened in `outcome.md`. No document copies this file.
Fourth, add results, changes and things to follow up to your record. Then prepare for the next appointment.

1. Create the appointment. Use your own date, audience and name:

   ```bash
   ./appt.sh new --with gp --date 2027-03-01 --who "Dr Example"
   ```

   You should see: `created`, followed by the new folder `appointments/2027-03-01-gp`.
2. Open `prep.yaml` in that folder.
   You should see: the date, the audience and three lists.
3. Replace each `[]` after `questions` and `bring` with your own lines, each starting `- `, like this:

   ```yaml
   questions:
   - How long is the wait for physiotherapy?
   bring:
   - My medicine list
   ```

   You should see: your lines in the file. What you write there appears on the sheet exactly as written.
4. Save the file.
   You should see: no mark for unsaved changes.
5. Build the sheet to take with you:

   ```bash
   ./appt.sh build appointments/2027-03-01-gp
   ```

   You should see: lines that start with `wrote`, with files in `out/appointments/`.
6. Read the sheet.
   You should see: only what you mean to share.
7. After the appointment, write what happened in `outcome.md` in the same folder as `prep.yaml`.
   You should see: your notes in the file. This file is never copied into any document.

`./appt.sh list` shows your appointments, newest first.

## Optional: an AI assistant

You can use an AI coding assistant that can read your repository.
You paste a letter, a result or a few sentences.
The assistant follows [AGENTS.md](../AGENTS.md): it keeps your original text, updates your record and asks about anything unclear.

> **Warning: what you paste, and any file the assistant reads, is sent to the AI provider.**
> This is medical information.
> Read the provider's privacy terms first.

An assistant can make mistakes. Check every change before you save it.

Everything in this template works without an AI assistant.

## If something goes wrong

| What you see | What it means | What to do |
|---|---|---|
| `Record is invalid` with a list | A file has a mistake | Read each line. It names the file and the entry. Fix them, then run `./build.sh check` again |
| `not valid YAML` | The layout of a file is broken | Look for a tab, a missing space or a missing quote near the line number shown |
| `unknown audience` | The name is not in `record/audiences.yaml` | Check the names in `record/audiences.yaml`. Correct the name, or add the audience |
| `A record already exists in the record folder` | `./start.sh` has already run | Edit the files in `record/`. Nothing was changed |
| `This repository is public on GitHub` or `This repository is not private on GitHub` | You are in the template, or your copy is public | In the template: make your own private copy with **Use this template**, clone it and run `./start.sh` there. See [Make your copy](../README.md#make-your-copy). In your copy: follow [If your copy was ever public](security.md#if-your-copy-was-ever-public) |
| `Warning: could not check that this repository is private` | `./start.sh` could not ask GitHub | Look on GitHub. The label next to the name must say **Private** |
| `no Chromium found` | The browser that makes PDFs is missing | Run `uv run playwright install --with-deps chromium` |
| An error that names `pdfinfo` or `pdftotext` | poppler is missing | Install poppler. See [Install the tools](../README.md#install-the-tools) |
| A message that says `uv` is `not found` | uv is not installed, or the terminal is old | Open a new terminal. If that does not help, install uv again. See [Install the tools](../README.md#install-the-tools) |
| `the one-page summary runs to` more than one page | The summary is too long | Shorten summary lines, asks or medicine notes |
| `pdfs/ left unchanged` | One document failed to build | Fix the error shown above that line, then run `./pdfs.sh` again |
| A red cross on the `private` check | Your copy may not be private | Open the check and read the message. Make your copy private |
| `rejected` when you run `git push` | Your copy on GitHub has changes that this computer does not have | Run `git pull`, then `git push` again |
| `Please tell me who you are` from Git | Git does not know your name and email address | Follow [Tell Git who you are](../README.md#tell-git-who-you-are), then run the command again |

