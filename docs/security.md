# Keep your account and devices safe

Back to the [README](../README.md).

![Diagram: the public template holds the tool, a blank starter record and an invented example. You use it to make a private copy that holds your record. Only ideas and fixes go back, never health details.](images/diagram-private-and-public.png)

The public template can be seen by anyone. It holds the tool, a blank starter record and an invented example.
Your private copy holds your record, letters and PDF documents. Never fork the template and never make your copy public.
You can send ideas and fixes back to the template. Never send health details.


Anyone who gets into your GitHub account can read your record.

## Turn on two-factor authentication

<details>
<summary>Show: the steps to turn it on</summary>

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

</details>

## Add a passkey where you can

<details>
<summary>Show: the steps to add a passkey</summary>

A passkey lets you sign in with your fingerprint, your face, a PIN or a security key.

1. On the **Password and authentication** page, select **Add a passkey**.
   You should see: a page about adding a passkey. GitHub may ask for your password first.
2. Select **Add passkey** and follow the instructions from your device.
   You should see: a box to name the new passkey.
3. Select **Done**.
   You should see: the passkey in your list.

GitHub's guide: [Managing your passkeys](https://docs.github.com/en/authentication/authenticating-with-a-passkey/managing-your-passkeys).

</details>

## Passwords and recovery codes

- Use a strong password that you use nowhere else.
- Keep it in a password manager.
- Keep your GitHub recovery codes somewhere safe, away from the device you usually sign in with. A password manager or a printed copy in a locked place are two choices.
- Without a second sign-in step or a recovery code, you can lose access to your account.

GitHub's guide: [Recovery methods for two-factor authentication](https://docs.github.com/en/authentication/securing-your-account-with-two-factor-authentication-2fa/configuring-two-factor-authentication-recovery-methods).

## Your devices

- Lock your phone and computer with a PIN, password, fingerprint or face.
- Turn on disk encryption.
- Install updates.

## Downloaded PDFs and shared computers

- A downloaded PDF is an ordinary file. Anyone who can use that device may open it.
- Delete downloaded PDFs when you no longer need them. Empty the bin too.
- Check your email, cloud backup and printer for copies.
- Do not use a shared or public computer for your record. If you must, sign out of GitHub and delete any downloaded files before you leave.
- If you keep a copy of the folder on a computer, anyone who can use your account on that computer can read it.

## Check who can open your copy

<details>
<summary>Show: the list of checks</summary>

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

</details>

## If your copy was ever public

<details>
<summary>Show: what to do now</summary>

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

</details>
