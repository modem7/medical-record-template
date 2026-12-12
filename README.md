# Medical record template

Keep your medical record as plain text files.
You write each fact once.
The tool builds a clear PDF for each professional you see.

![The one-page summary for a GP, built from the invented example record. It shows who the person is, why they are there, what they ask for, a short summary, medicines and things to follow up.](docs/images/gp-summary.png)

The picture shows a one-page summary built from an invented record. Robin Sample is not a real person.
It has the name, date of birth and health number, why Robin is there, what Robin is asking for, a short summary, medicines and things to follow up.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/diagram-one-record-dark.svg">
  <img alt="Diagram: your record builds a GP document, a physiotherapist document, a communication sheet, a test results sheet and your personal record." src="docs/images/diagram-one-record.svg">
</picture>

Your record is the only place you write each fact. The tool builds every document from it.

You need a free GitHub account and a web browser.
You do not need to install anything.
You edit text files on the GitHub website, and GitHub builds your PDFs.

> **Privacy warning: your copy holds medical records.**
> Make your copy **Private** and never change it to public.
> Never fork this repository. A fork of a public repository is public.
> GitHub stores everything that you save, including your record, letters and PDFs.
> Turn on two-factor authentication: see [Keep your account and devices safe](docs/security.md).

## Set up your copy

You do this once.

### Make your copy

1. On the [template page](https://github.com/modem7/medical-record-template), select **Use this template**, then **Create a new repository**.
2. Choose yourself as the owner. Do not put health details in the name.
3. Choose **Private**, then select **Create repository from template**.
4. Check that the label **Private** is next to the name of your copy.
5. Before you type any real information, read [Keep your account and devices safe](docs/security.md).

### Wait for the first build

1. In your copy, select **Actions**.
2. Wait for a green tick next to the run of `record`. This takes about a minute.
3. If there is no `record` run, select `record` in the list on the left, then **Run workflow**, then **Run workflow** again.

Your copy now has a blank record in the `record/` folder and the first PDFs in the `pdfs/` folder.

## Use it

1. Open a file in the `record/` folder and select the pencil (**Edit file**). Each file starts with notes and examples.
2. Type your changes. Then select **Commit changes...**.
3. Choose **Commit directly to the `main` branch**, then select **Commit changes**. Do not put health details in the message.
   Do not choose a new branch or a pull request: nothing is built there, and no report is written.
4. Select **Actions** and wait for the result of the `record` run.
5. After a green tick, open the `pdfs/` folder. Read every page of each PDF before you give it to anyone.
   Read the `omitted.txt` file beside the PDFs: it lists what each document leaves out. It is for you only.
   Your personal record shows everything, including private notes.
6. After a red cross, open `BUILD-REPORT.md` in your copy. It says what to fix, and whether the PDFs are new or old.
   If the report does not explain it, see [If something goes wrong](docs/guide.md#if-something-goes-wrong).

Nobody checks the page layout before the PDFs are saved. Check it yourself.

The [guide](docs/guide.md) says how to add letters and prepare for appointments.

## More help

- [Guide](docs/guide.md): what goes in each file, who sees what, appointments, the optional AI assistant and what to do if something goes wrong.
- [Keep your account and devices safe](docs/security.md).
- [Work on your own computer](docs/guide.md#work-on-your-own-computer-optional), if you prefer that.
- [An invented example record](examples/robin-sample/).

## Privacy and limits

- This is not medical advice, and not a clinical record system.
- You are responsible for what your documents say and who you give them to.
- Your files are not encrypted. Anyone who can open your copy can read them.
- If you use an AI assistant, what you paste and the files it reads are sent to the company that runs it.
- Old versions of your files, old PDFs and old build reports stay in the history of your copy, even after you delete them.
- Your copy has a check named `private` that fails if your copy is not private. It cannot make it private for you.
- The `record` workflow builds your record on GitHub and saves the result to your copy. It stops if your copy is not private.
- Both `private` and `record` use your [GitHub Actions allowance](https://docs.github.com/en/billing/concepts/product-billing/github-actions). The `test` check runs only in the template.

## Contributing

Ideas and fixes are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md).
Never put real health information in an issue or pull request.

Licence: [MIT](LICENSE).
