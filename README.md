# MyRemote

A remote desktop app for Windows: see and control your own computers from anywhere.
It is a modified version of [RustDesk](https://github.com/rustdesk/rustdesk) with its own name,
icon and defaults. It is not made or endorsed by RustDesk.

## Build it

1. Put these files in a **public** GitHub repository (builds are free there).
2. Open **Actions → Build Windows app → Run workflow**.
3. When it finishes, open the run and download **MyRemote-Windows** at the bottom.

## Use it

1. Run the installer on both computers and choose **Install**.
2. On the computer you want to control: **Settings → Security**, set a strong permanent password.
3. On the other computer, enter that computer's ID, press **Connect**, and enter the password.

Windows may show "unknown publisher" because the app has no paid signing certificate.

## Change it

Edit `settings.json`: `app_name`, `accent_color`, and `server` with `server_key` if you run your own
[RustDesk server](https://github.com/rustdesk/rustdesk-server). Leave the last two empty to use
RustDesk's free public server. Replace the files in `icons/` to change the icon.

## What is different from RustDesk

- Name, icon and colour. No "Powered by" link, price-page link or slogan.
- One-time passwords have 10 characters instead of 6.
- 60 frames a second on direct connections instead of 30, and sharper pictures.
- The other screen fits your window, and its wallpaper is hidden to save data.

## Updates

This app does not update itself. For a newer version, including security fixes, put a newer RustDesk
commit ID in `rustdesk_commit` and build again.

## Licence

AGPL-3.0, the same as RustDesk (see `LICENSE`). Copyright © Purslane Tech Pte. Ltd. and RustDesk
contributors; changes are in `customize.py`. If you give the app to anyone, give them this source
code too, and keep the copyright notices.
