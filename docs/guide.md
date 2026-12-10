# Guide

Back to the [README](../README.md).

## How it works

![Diagram: your record builds a GP document, a physiotherapist document, a communication sheet, a test results sheet and your personal record.](images/diagram-one-record.svg)

You write your record once, in plain text files.
You edit them on the GitHub website. After each change, GitHub builds your documents again.
The picture shows what the tool builds for the invented example.
There is a GP document with a one-page summary, and a physiotherapist document.
There is also a communication sheet, a test results sheet and a personal record.

## Fill in your record

Each file starts with notes that say what goes in it, with examples.
A line that starts with `#` is a note. The build ignores it.
To use an example, remove the `# ` at the start of each of its lines.
To edit a file, open it, select the pencil (**Edit file**), make your changes and select **Commit changes...**.
Choose **Commit directly to the `main` branch**, then select **Commit changes**.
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
| Private thoughts and research, for your own document only | `notes/`, in files that end `.md` |
| Original text that you pasted for an AI assistant, kept unchanged. The build never reads it | `sources/` |

**Letters and reports.** To upload a file, open the `documents/` folder, select **Add file**, then **Upload files**.
Choose the file, choose **Commit directly to the `main` branch** and select **Commit changes**.
Then list the file in `documents/index.yaml`.

**A new file.** To make the `notes/` folder and a note in it, select **Add file**, then **Create new file**, and type a name such as `notes/ideas.md`.

A full invented example is in [`examples/robin-sample/`](../examples/robin-sample/).
Robin Sample is not a real person.

**Health number.** In `record/profile.yaml`, use `nhs_number` for an NHS number, or `health_id` with your own `label` and `number` for any other. Use one of them, not both. Put the number in double quotes.

**Source.** An entry can have a `source` line that says where the information came from.
Professional documents print it as `(Source: ...)`.
If it starts with `My update`, only the `source` line is hidden from professional documents. The entry itself still appears.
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

This table shows which documents can show an entry, for what you write on it.

| What you write | GP document | Communication sheet | Test results sheet | Personal record |
|---|---|---|---|---|
| `for: [gp]` | Shown | Not shown | Not shown | Shown |
| `for: [gp, communication]` | Shown | Shown | Not shown | Shown |
| `for: [all]` | Shown | Shown | Shown | Shown |
| `for: []` | Not shown | Not shown | Not shown | Shown |
| A `private_note` line | Not shown | Not shown | Not shown | Shown |

A document shows an entry only if it also includes that section.
The next table adds what happens with no `for` line.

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

GitHub saves a file named `omitted.txt` in each folder under `pdfs/`, except `personal`.
It lists every whole entry that the document leaves out, and why.
It does not list parts of an entry, such as private notes or result detail, or your `notes/` files.
Read it. Look first at the entries under **Never marked for any audience**.
`omitted.txt` is for you only. Do not send it to anyone. If you download a whole folder, leave it out of what you share.

## Make your documents

![The first page of the GP document built from the invented example record.](images/gp-page1.png)

The picture shows page 1 of a longer GP document for the invented Robin Sample.
At the top are the name, date of birth and health number.
Then come why Robin is there, what Robin is asking for and a summary.
Then come diagnoses, how Robin works best, symptoms and things to chase.
Medications and the rest follow on later pages.

GitHub builds your documents after you commit a change to the `main` branch.

1. Select **Actions** and wait for the `record` run to finish.
   You should see: a green tick.
2. Open the `pdfs/` folder in your copy.
   You should see: one folder for each audience, and the folders `communication`, `personal` and `test-results`.
3. Open the `omitted.txt` file in each folder except `personal`.
   You should see: a list of what each document leaves out.
4. Read every page of each PDF.
   You should see: only what you mean that person to see, with no page that breaks in a strange place.

Nobody checks the pages before GitHub saves them.
`pdfs/` includes your personal record.
Do not put your own files in `pdfs/`: each build replaces the whole folder. Letters go in `documents/`.
A PDF that you download stays on your device until you delete it.

Every professional document also gets a one-page summary, in a file that ends `_summary`. The exceptions are a results sheet and a document whose audience has `max_pages: 1`.
If the summary would be longer than one page, the build fails. Shorten your summary lines, asks or medicine notes.

If the build has warnings, you see a green tick and a file named `BUILD-REPORT.md`. Read it.
GitHub removes the file after a build with no problems.

To build again without a change, select **Actions**, `record`, **Run workflow**, then **Run workflow** again.

## Appointments

![Diagram: four steps in a circle around your record. Prepare a sheet, attend, record what happened, then update your record, which feeds the next sheet.](images/diagram-appointment-cycle.svg)

First, write your questions in `prep.yaml`, wait for the build and read the sheet.
Second, take the sheet to the appointment and use it to ask your questions.
Third, write what happened in `outcome.md`. No document copies this file.
Fourth, add results, changes and things to follow up to your record. Then prepare for the next appointment.

1. Open `appointments/new.yaml` and select the pencil (**Edit file**). Fill in the date, the audience and, if you like, a name:

   ```yaml
   date: 2027-03-01
   audience: gp
   who: "Dr Example"
   ```

   You should see: your three lines in the file.
2. Commit the change to `main`, then wait for the `record` run.
   You should see: a new folder, `appointments/2027-03-01-gp`, and `appointments/new.yaml` empty again.
3. Open `prep.yaml` in that folder and select the pencil.
   You should see: the date, the audience and some lists.
4. Replace each `[]` after `questions` and `bring` with your own lines, each starting `- `, like this:

   ```yaml
   questions:
   - How long is the wait for physiotherapy?
   bring:
   - My medicine list
   ```

   You should see: your lines in the file. What you write there appears on the sheet exactly as written.

   `updates` lists changes in your record since your last appointment of that type. For a first appointment of that type there is nothing to compare with, so it starts as `updates: []`, an empty list, and the sheet leaves out the "Updates since last time" part. You can add your own lines in the same way as for `questions`.
5. Commit the change to `main`, then wait for the `record` run.
   You should see: the appointment sheet in the folder of that audience under `pdfs/`.
6. Read the sheet.
   You should see: only what you mean to share.
7. After the appointment, write what happened in `outcome.md` in the same folder as `prep.yaml`.
   You should see: your notes in the file. This file is never copied into any document.

If the request has a problem, such as a wrong audience name, `appointments/new.yaml` stays as you typed it.
Open `BUILD-REPORT.md`, correct the file and commit it again.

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

Messages about your files are in `BUILD-REPORT.md`. Other messages are in the run: select **Actions**, then the run.

| What you see | What it means | What to do |
|---|---|---|
| A red cross on `record`, and `BUILD-REPORT.md` describes a problem | A file or the appointment request has a mistake | Read the report, fix the file and commit the change. If the build failed, the old PDFs are kept. If only the appointment request failed, the PDFs are new |
| A `record` run is cancelled | A newer change replaced it | Wait for the newer run |
| `Record is invalid` with a list | A file has a mistake | Read each line. It names the file and the entry |
| `not valid YAML` | The layout of a file is broken | Look for a tab, a missing space or a missing quote near the line number shown |
| `unknown audience` | The name is not in `record/audiences.yaml` | Correct the name, or add the audience |
| `already exists`, about an appointment | There is already a folder for that date and audience | Edit that folder, or change the request and commit it again |
| `the one-page summary runs to` more than one page | The summary is too long | Shorten summary lines, asks or medicine notes |
| A red cross on `record`, and no report that explains it | The run stopped before it could build, or it found the same problem as last time | If the report shows a problem that you have not fixed, fix it. If not, open the run, select **Re-run jobs**, **Re-run all jobs**, then **Re-run jobs** |
| `Could not copy the starter record` | The first setup did not finish | Select **Re-run jobs** |
| `Could not read the repository visibility` | GitHub did not answer | Select **Re-run jobs** |
| `The repository is not private` | Your copy is public | Follow [If your copy was ever public](security.md#if-your-copy-was-ever-public) |
| `This workflow runs only on the default branch` | The run was started on another branch | Run it on `main` |
| You saved a change, but no `record` run started | You saved to a new branch or a pull request, or you changed a file that GitHub does not build from | Commit the change to `main`, or merge the pull request. Or select **Actions**, `record`, **Run workflow** |
| `The push was rejected, probably because the branch moved` | You saved another change while GitHub was building | Wait for the newer run. If there is none, select **Run workflow** |
| `A file or folder that GitHub updates is a link` | A link was added where GitHub expects a file or folder | Delete the link, or replace it with a normal file or folder |
| A red cross on the `private` check | Your copy may not be private | Open the check and read the message. Make your copy private |

## Work on your own computer (optional)

You do not need this. Everything above works on the GitHub website.
You need a computer with Linux, macOS or Windows with WSL, and to be comfortable with Git and a terminal.

### Install the tools

**Windows only:** first [install WSL](https://learn.microsoft.com/en-us/windows/wsl/install). Open PowerShell as administrator and run:

```powershell
wsl --install
```

Or open Command Prompt as administrator and run:

```bat
wsl --install
```

Restart your computer, open Ubuntu and do all later steps there.

On Linux (Ubuntu or Debian) and WSL:

```bash
sudo apt update && sudo apt install -y poppler-utils git curl fonts-crosextra-carlito
```

On macOS, with [Homebrew](https://brew.sh):

```bash
brew install poppler git
brew install --cask font-carlito
```

Then install uv, which runs Python for you:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Close the terminal and open a new one.
Install the GitHub command line tool from [cli.github.com](https://cli.github.com), then sign in.
Choose **GitHub.com** and **HTTPS**, and answer yes when it asks to use your GitHub sign-in for Git.

```bash
gh auth login
```

### Tell Git who you are

Anyone who can open your copy can see this name and email address.
You can use the private no-reply address shown in your GitHub email settings.

```bash
git config --global user.name "Your Name"
```

```bash
git config --global user.email "you@example.com"
```

### Get your copy

Replace `YOUR-NAME/YOUR-COPY` with your user name and the name of your copy.

```bash
gh repo clone YOUR-NAME/YOUR-COPY
```

```bash
cd YOUR-COPY
```

```bash
uv sync
```

```bash
uv run playwright install --with-deps chromium
```

GitHub has already made your blank record. If there is no `record/` folder, run `./start.sh`.
You should see: `Copied the starter record into record/ and documents/index.yaml.`

### Before you start work

GitHub adds commits to your copy when it builds. Get them first:

```bash
git pull
```

### Check and build

Edit files with a plain text editor, not a word processor. Save each file before you run a command.
On Windows with WSL, run `explorer.exe .` to see your folder.

```bash
./build.sh check
```

You should see: `Record is valid.`

```bash
./build.sh all
```

You should see: lines that start with `wrote`. The files are in `out/`, with an `omitted.txt` file beside each professional document.
To build one document only, name the audience, for example `./build.sh gp`.
`out/` is temporary and is not saved to GitHub.

```bash
./pdfs.sh
```

You should see: lines that start with `wrote pdfs/`, then a count of the PDFs.
On Windows with WSL, run `explorer.exe pdfs` to see them in Windows.

### Appointments

```bash
./appt.sh new --with gp --date 2027-03-01 --who "Dr Example"
```

```bash
./appt.sh build appointments/2027-03-01-gp
```

`./appt.sh list` shows your appointments, newest first.

### Save your changes

Check the list from `git status`: every file in it should be one you meant to change.
Do not put health details in the message.

```bash
git status
```

```bash
git add -A
```

```bash
git commit -m "Update record"
```

```bash
git push
```

If the push is rejected, run `git pull --no-rebase`, then `git push` again.
If Git reports a conflict in `pdfs/`, run `./pdfs.sh`, then `git add -A`, `git commit --no-edit` and `git push`.

### Problems on your own computer

| What you see | What it means | What to do |
|---|---|---|
| `A record already exists in the record folder` | You already have a record | Edit the files in `record/`. Nothing was changed |
| `This repository is public on GitHub` or `This repository is not private on GitHub` | You are in the template, or your copy is public | In the template: [make your own copy](../README.md#make-your-copy). In your copy: follow [If your copy was ever public](security.md#if-your-copy-was-ever-public) |
| `Warning: could not check that this repository is private` | `./start.sh` could not ask GitHub | Look on GitHub. The label next to the name must say **Private** |
| `no Chromium found` | The browser that makes PDFs is missing | Run `uv run playwright install --with-deps chromium` |
| An error that names `pdfinfo` or `pdftotext` | poppler is missing | Install poppler. See [Install the tools](#install-the-tools) |
| A message that says `uv` is `not found` | uv is not installed, or the terminal is old | Open a new terminal. If that does not help, install uv again |
| `pdfs/ left unchanged` | One document failed to build | Fix the error shown above that line, then run `./pdfs.sh` again |
| `Please tell me who you are` from Git | Git does not know your name and email address | Follow [Tell Git who you are](#tell-git-who-you-are), then run the command again |
