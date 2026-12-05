# Medical record template

Keep your medical record as plain text files.
You write each fact once.
The tool builds a clear PDF for each professional you see.

![The one-page summary for a GP, built from the invented example record. It shows who the person is, why they are there, what they ask for, a short summary, medicines and things to follow up.](docs/images/gp-summary.png)

The picture shows a one-page summary built from an invented record. Robin Sample is not a real person.
It has the name, date of birth and health number, why Robin is there, what Robin is asking for, a short summary, medicines and things to follow up.

You need a free GitHub account, a computer with Linux, macOS or Windows with WSL, and to be comfortable with Git and a terminal.

> **Privacy warning: your copy holds medical records.**
> Make your copy **Private** and never change it to public.
> Never fork this repository. A fork of a public repository is public.
> GitHub stores everything that you push, including your record, letters and PDFs.
> Turn on two-factor authentication: see [Keep your account and devices safe](docs/security.md).

## Set up your copy

You do this once.

### Make your copy

On the [template page](https://github.com/modem7/medical-record-template), select **Use this template**, then **Create a new repository**.
Choose yourself as the owner, choose **Private** and create it.
Do not put health details in the name.
Check that the label **Private** is next to the name of your copy.
Before you type any real information, read [Keep your account and devices safe](docs/security.md).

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

### Create your record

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

```bash
./start.sh
```

You should see: `Copied the starter record into record/ and documents/index.yaml.`
If it says `This repository is public on GitHub`, nothing was copied.
You are in the template or in a public copy.
Make a private copy, or follow [If your copy was ever public](docs/security.md#if-your-copy-was-ever-public).

## Use it

1. Fill in the files in the `record/` folder with a plain text editor, not a word processor. Save each file before you run a command. Each file starts with notes and examples. On Windows with WSL, run `explorer.exe .` to see your folder.
2. Check your record. You should see: `Record is valid.`

   ```bash
   ./build.sh check
   ```

3. Build your PDFs into the `pdfs/` folder:

   ```bash
   ./pdfs.sh
   ```

4. Read every page of each PDF before you give it to anyone. Your personal record shows everything, including private notes.
5. [Save your changes](#save-your-changes).

## Save your changes

Run these in the folder of your copy.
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

If you also change files on GitHub or on another computer, run `git pull` before you start.

## More help

- [Guide](docs/guide.md): what goes in each file, who sees what, appointments, the optional AI assistant and what to do if something goes wrong.
- [Keep your account and devices safe](docs/security.md).
- [An invented example record](examples/robin-sample/).

## Privacy and limits

- This is not medical advice, and not a clinical record system.
- You are responsible for what your documents say and who you give them to.
- Your files are not encrypted. Anyone who can open your copy or your computer can read them.
- If you use an AI assistant, what you paste and the files it reads are sent to the company that runs it.
- If you delete a file, older versions of it stay in the history of your copy.
- Your copy has a check named `private` that fails if your copy is not private. It cannot make it private for you. The `test` check builds the invented example, not your record. Both checks may use your [GitHub Actions allowance](https://docs.github.com/en/billing/concepts/product-billing/github-actions).

## Contributing

Ideas and fixes are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md).
Never put real health information in an issue or pull request.

Licence: [MIT](LICENSE).
