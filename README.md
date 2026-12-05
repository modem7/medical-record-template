# Medical record template

## What this is

This is a template for keeping your own medical record as plain text files.
You write each fact once.
The tool builds a clear document for each professional you see.

![The one-page summary for a GP, built from the invented example record. It shows who the person is, why they are there, what they ask for, a short summary, medicines and things to follow up.](docs/images/gp-summary.png)

The picture shows a one-page summary built from an invented record. Robin Sample is not a real person.
At the top are the name, date of birth and health number.
Then come why Robin is there, what Robin is asking for and a short summary.
Then come medications and things to chase.
The last part says what else the full document holds.

![Diagram: your record builds a GP document, a physiotherapist document, a communication sheet, a test results sheet and your personal record.](docs/images/diagram-one-record.png)

You write your record once, in plain text files.
The picture shows what the tool builds for the invented example.
There is a GP document with a one-page summary, and a physiotherapist document.
There is also a communication sheet, a test results sheet and a personal record.

**Who it is for:** anyone who finds it hard to explain their health in an appointment, or who wants one place for the facts.

**What you need:**

- A free GitHub account.
- A computer with Linux, macOS, or Windows with WSL.
- To be comfortable with Git and a terminal. You set up, build and save your record by typing commands.
- Time to type your details into text files.

> **Privacy warning: your copy holds medical records.**
> Keep your copy private.
> Read the next two sections before you type any real information.

## Keep your copy private

- Make your copy with the **Use this template** button.
- Choose **Private** when you make it.
- Never fork this repository to make your copy. A fork of a public repository is public.
- Never change your copy to public.

![Diagram: the public template holds the tool, a blank starter record and an invented example. You use it to make a private copy that holds your record. Only ideas and fixes go back, never health details.](docs/images/diagram-private-and-public.png)

The public template can be seen by anyone. It holds the tool, a blank starter record and an invented example.
Your private copy holds your record, letters and PDF documents. Never fork the template and never make your copy public.
You can send ideas and fixes back to the template. Never send health details.

The steps to make your copy are in [Make your copy](#make-your-copy).

**What GitHub receives.** GitHub stores everything that you push to your copy on GitHub's servers.
This includes your record, your letters, your notes and your PDF documents.
Your files are also on your own computer, in the folder of your copy.
The automatic checks in your copy (GitHub Actions) also run on GitHub's servers.

**What an AI provider receives.** The AI assistant is optional.
If you use one, the text that you paste and the files that it reads are sent to the company that runs it.

Your copy has a check named `private`.
It runs when you push, when the repository is made public, and once a day.
It fails if your copy is not private.
It cannot make your copy private for you.
GitHub may count these runs against your [GitHub Actions allowance](https://docs.github.com/en/billing/concepts/product-billing/github-actions).
Your copy also has a check named `test`.
It runs when you push to the `main` branch and on pull requests. It tests the tool and builds the invented example, not your record.
These runs use GitHub Actions minutes from the same allowance.

## Keep your account and devices safe

Anyone who gets into your GitHub account can read your record.

### Turn on two-factor authentication

1. Select your profile picture on GitHub.
   You should see: a menu.
2. Select **Settings**.
   You should see: your account settings.
3. Select **Password and authentication**.
   You should see: your password and sign-in options. If two-factor authentication is already on, go to the passkey steps below.
4. Select **Enable two-factor authentication**.
   You should see: instructions for setting up a second sign-in step.
5. Follow the instructions on the screen to the end.
   You should see: two-factor authentication shown as turned on.

GitHub's guide: [Configuring two-factor authentication](https://docs.github.com/en/authentication/securing-your-account-with-two-factor-authentication-2fa/configuring-two-factor-authentication).

### Add a passkey where you can

A passkey lets you sign in with your fingerprint, your face, a PIN or a security key.

1. On the **Password and authentication** page, select **Add a passkey**.
   You should see: a page about adding a passkey. GitHub may ask for your password first.
2. Select **Add passkey** and follow the instructions from your device.
   You should see: a box to name the new passkey.
3. Select **Done**.
   You should see: the passkey in your list.

GitHub's guide: [Managing your passkeys](https://docs.github.com/en/authentication/authenticating-with-a-passkey/managing-your-passkeys).

### Passwords and recovery codes

- Use a strong password that you use nowhere else.
- Keep it in a password manager.
- Keep your GitHub recovery codes somewhere safe, away from the device you usually sign in with. A password manager or a printed copy in a locked place are two choices.
- Without a second sign-in step or a recovery code, you can lose access to your account.

GitHub's guide: [Recovery methods for two-factor authentication](https://docs.github.com/en/authentication/securing-your-account-with-two-factor-authentication-2fa/configuring-two-factor-authentication-recovery-methods).

### Your devices

- Lock your phone and computer with a PIN, password, fingerprint or face.
- Turn on disk encryption.
- Install updates.

### Downloaded PDFs and shared computers

- A downloaded PDF is an ordinary file. Anyone who can use that device may open it.
- Delete downloaded PDFs when you no longer need them. Empty the bin too.
- Check your email, cloud backup and printer for copies.
- Do not use a shared or public computer for your record. If you must, sign out of GitHub and delete any downloaded files before you leave.
- The folder of your copy holds every file. Anyone who can use your account on that computer can read them.

### Check who can open your copy

Do these checks when you set up, and again from time to time.
Remove anything that you do not recognise or no longer use.

| Check | Where to look | GitHub's guide |
|---|---|---|
| People | Your copy, **Settings**, **Collaborators** | [Collaborators](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/inviting-collaborators-to-a-personal-repository) |
| Deploy keys | Your copy, **Settings**, **Deploy keys** | [Deploy keys](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/reviewing-your-deploy-keys) |
| Installed GitHub Apps | Account **Settings**, **Applications**, **Installed GitHub Apps** | [Installed apps](https://docs.github.com/en/apps/using-github-apps/reviewing-and-modifying-installed-github-apps) |
| Authorised apps | Account **Settings**, **Applications**, **Authorized GitHub Apps** and **Authorized OAuth Apps** | [Authorised OAuth apps](https://docs.github.com/en/apps/oauth-apps/using-oauth-apps/reviewing-your-authorized-oauth-apps) |
| SSH keys | Account **Settings**, **SSH and GPG keys** | [SSH keys](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/reviewing-your-ssh-keys) |
| Access tokens | Account **Settings**, **Developer settings**, **Personal access tokens** | [Access tokens](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens) |
| Where you are signed in | Account **Settings**, **Sessions** | [Sessions](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/viewing-and-managing-your-sessions) |
| Recent activity | Account **Settings**, **Security log** | [Security log](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/reviewing-your-security-log) |

An app that can read your repository can read your record.

### If your copy was ever public

Assume that other people have seen and copied what was in it.
Making it private again does not remove those copies.

1. On your copy, select **Settings**.
   You should see: the general settings of your copy.
2. In the **Danger Zone** at the bottom, select **Change visibility** and choose to make it private.
   You should see: a box that asks you to confirm.
3. Confirm each message until you select **Make this repository private**.
   You should see: the label **Private** next to the name of your copy.
4. Change any password, key or token that was written in any file.
   You should see: the old one no longer works.
5. Read [Removing sensitive data from a repository](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).
   You should see: what can stay behind, such as forks, clones and cached pages.
6. Contact [GitHub Support](https://support.github.com) and ask what they can remove.
   You should see: a confirmation that your request was sent.

Forks that were made while your copy was public stay public.
You may want to ask for advice about anyone else whose details were in the files.

## Set up your copy

You do this once, on your own computer.
You make a private copy on GitHub, download it, install the tools and create your blank record.
After that, you edit the files on your computer and send your changes to GitHub with Git.

You need to be comfortable with Git and a terminal.
Every step below is a command that you type, or a button on GitHub.

The commands for Linux, macOS and Windows are the same after the first steps.
On Windows you use WSL, which is Linux inside Windows.

### Make your copy

1. While signed in to GitHub, open the [template page](https://github.com/modem7/medical-record-template).
   You should see: the list of files, with a **Use this template** button above it.
2. Select **Use this template**.
   You should see: a menu.
3. Select **Create a new repository**.
   You should see: a form for a new repository.
4. Choose yourself as the **Owner**.
   You should see: your user name in the **Owner** box.
5. Type a name for your copy. Do not put health details in the name.
   You should see: a message that the name is available.
6. Choose **Private**.
   You should see: **Private** selected.
7. Leave **Include all branches** turned off.
   You should see: the option still off.
8. Select **Create repository from template**.
   You should see: your new copy, with the label **Private** next to its name.

GitHub's guide: [Creating a repository from a template](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-repository-from-a-template).

### Windows only: install WSL

Run one of these two blocks, in the program named above it.

1. Open PowerShell as administrator and run:

   ```powershell
   wsl --install
   ```

   Or open Command Prompt as administrator and run:

   ```bat
   wsl --install
   ```

   You should see: messages that Windows is installing Linux.
2. Restart your computer.
   You should see: Ubuntu opening, or Ubuntu in the Start menu.
3. Open Ubuntu.
   You should see: a window that asks for a new user name, or a Linux terminal.
4. If it asks, type a new user name and password.
   You should see: a Linux terminal. Do all later steps here.

Microsoft's guide: [Install WSL](https://learn.microsoft.com/en-us/windows/wsl/install).

### Install the tools

1. Install poppler, Git and curl.

   On Linux (Ubuntu or Debian) and WSL:

   ```bash
   sudo apt update && sudo apt install -y poppler-utils git curl fonts-crosextra-carlito
   ```

   On macOS, with [Homebrew](https://brew.sh):

   ```bash
   brew install poppler git
   brew install --cask font-carlito
   ```

   You should see: the terminal ready for the next command, with no error.
2. Install uv, which runs Python for you:

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

   You should see: a message that uv was installed. [uv's guide](https://docs.astral.sh/uv/getting-started/installation/) lists other ways to install it.
3. Close the terminal and open a new one.
   You should see: a new, empty terminal.
4. Install the GitHub command line tool by following [cli.github.com](https://cli.github.com).
   You should see: a version number when you run `gh --version`.
5. Sign in:

   ```bash
   gh auth login
   ```

   Choose **GitHub.com** and **HTTPS**, and answer yes when it asks to use your GitHub sign-in for Git.
   You should see: after you answer the questions, a message that you are logged in.

`./start.sh` uses this tool to check that your copy is private.
Without it, `./start.sh` can only warn you.

### Tell Git who you are

Git puts a name and an email address on every change that you save.
Anyone who can open your copy can see them.
You can use the private no-reply address shown in your GitHub email settings.

1. Set your name:

   ```bash
   git config --global user.name "Your Name"
   ```

   You should see: no error.
2. Set your email address:

   ```bash
   git config --global user.email "you@example.com"
   ```

   You should see: no error.

### Download your copy

Replace `YOUR-NAME/YOUR-COPY` with your user name and the name of your copy.

1. Download your copy:

   ```bash
   gh repo clone YOUR-NAME/YOUR-COPY
   ```

   You should see: a new folder with the name of your copy.
2. Go into the folder:

   ```bash
   cd YOUR-COPY
   ```

   You should see: the folder name in your terminal line, or no error.
3. Install the Python parts:

   ```bash
   uv sync
   ```

   You should see: a list of installed packages.
4. Install the browser that makes the PDFs:

   ```bash
   uv run playwright install --with-deps chromium
   ```

   You should see: download messages, then the terminal ready again. It may ask for your password.

### Create your blank record

1. Create your blank record:

   ```bash
   ./start.sh
   ```

   You should see: `Copied the starter record into record/ and documents/index.yaml.`
   If you see `This repository is public on GitHub`, you are in the template or in your own copy that is public. Nothing was copied. In the template: make your own private copy with **Use this template**, clone that copy and run `./start.sh` there. In your own copy: follow [If your copy was ever public](#if-your-copy-was-ever-public).
2. Check it:

   ```bash
   ./build.sh check
   ```

   You should see: `Record is valid.`
3. Build the documents once, to check that everything works:

   ```bash
   ./build.sh all
   ```

   You should see: lines that start with `wrote`. A line before them may count items never marked for any audience.
4. Save your blank record to GitHub. Follow [Save your changes](#save-your-changes).
   You should see: your message beside the files on your copy on GitHub.

### Open and edit your files

Your record is a set of text files in the folder of your copy.
Open them in any plain text editor. Do not use a word processor: it can change the files.

- On Linux, open the folder in your file manager, or use an editor such as `nano` in the terminal.
- On macOS, run `open .` in the folder to see it in Finder.
- On Windows with WSL, your copy is inside Linux. Run `explorer.exe .` in the folder to see it in Windows.

Save each file in your editor before you run a command.

### Save your changes

Your changes are only on your computer until you push them to GitHub.
Save to GitHub every time you finish.
Run these commands in the folder of your copy.

1. See what changed:

   ```bash
   git status
   ```

   You should see: a list of the files that you changed. Check that every file in it is one you meant to change.
2. Choose the files to save:

   ```bash
   git add -A
   ```

   You should see: no error.
3. Record the change. Do not put health details in the message:

   ```bash
   git commit -m "Update record"
   ```

   You should see: a count of the files that changed.
4. Send it to GitHub:

   ```bash
   git push
   ```

   You should see: lines that end with the name of your branch.
5. Open your copy on GitHub.
   You should see: your message beside the files you changed.

If you also change files on GitHub or on another computer, run `git pull` before you start.
It brings those changes to this computer.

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

A full invented example is in [`examples/robin-sample/`](examples/robin-sample/).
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

![The communication sheet built from the invented example record.](docs/images/communication-sheet.png)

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

![Diagram: a table of what you write on an entry and which documents can show it.](docs/images/diagram-who-sees-what.png)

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

![The first page of the GP document built from the invented example record.](docs/images/gp-page1.png)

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

![Diagram: four steps in a circle. Prepare a sheet, attend, record what happened, then update your record.](docs/images/diagram-appointment-cycle.png)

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
The assistant follows [AGENTS.md](AGENTS.md): it keeps your original text, updates your record and asks about anything unclear.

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
| `This repository is public on GitHub` or `This repository is not private on GitHub` | You are in the template, or your copy is public | In the template: make your own private copy with **Use this template**, clone it and run `./start.sh` there. See [Make your copy](#make-your-copy). In your copy: follow [If your copy was ever public](#if-your-copy-was-ever-public) |
| `Warning: could not check that this repository is private` | `./start.sh` could not ask GitHub | Look on GitHub. The label next to the name must say **Private** |
| `no Chromium found` | The browser that makes PDFs is missing | Run `uv run playwright install --with-deps chromium` |
| An error that names `pdfinfo` or `pdftotext` | poppler is missing | Install poppler. See [Install the tools](#install-the-tools) |
| A message that says `uv` is `not found` | uv is not installed, or the terminal is old | Open a new terminal. If that does not help, install uv again. See [Install the tools](#install-the-tools) |
| `the one-page summary runs to` more than one page | The summary is too long | Shorten summary lines, asks or medicine notes |
| `pdfs/ left unchanged` | One document failed to build | Fix the error shown above that line, then run `./pdfs.sh` again |
| A red cross on the `private` check | Your copy may not be private | Open the check and read the message. Make your copy private |
| `rejected` when you run `git push` | Your copy on GitHub has changes that this computer does not have | Run `git pull`, then `git push` again |
| `Please tell me who you are` from Git | Git does not know your name and email address | Follow [Tell Git who you are](#tell-git-who-you-are), then run the command again |

## Privacy and limits

- This is not medical advice.
- This is not a clinical record system. It does not replace the records that your clinicians keep.
- There is no encryption. Your files are plain text. Anyone who can open your copy or your computer can read them.
- You are responsible for what your documents say and who you give them to.
- Use **Use this template**, choose **Private**, and never fork.
- GitHub stores everything that you push on GitHub's servers.
- Text that you paste into an AI assistant goes to that provider.
- If you delete a file, older versions of it remain in the history of your copy.

## Contributing

Ideas and fixes are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md).
Never put real health information in an issue or pull request.
The maintainer copies accepted changes into the source of this template by hand.

Licence: [MIT](LICENSE).
