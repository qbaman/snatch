# Snatch <sub>by <a href="https://github.com/qbaman">aman</a> and <a href="https://github.com/Bail3y24">bailey</a></sub>

Save a video link as MP4 or extract its audio as MP3 on your own Windows PC. Snatch is free for personal use. Only download material you own or have permission to save, and follow the site's terms.

[Download the Windows project ZIP](https://github.com/qbaman/snatch/archive/refs/heads/main.zip) · [iPhone setup](#iphone-shortcut)

![Snatch in MP4 mode](docs/video.png)

Snatch runs locally. There's no hosted version, Snatch account, analytics or upload feature. Your computer contacts the source site to fetch media. Friends can download the ZIP and run their own copies.

## First launch on Windows 10 or 11

1. Open **Terminal** or **PowerShell** from Start. Paste each line separately and accept the installer prompts. Skip tools you already have. Python runs Snatch, FFmpeg includes ffprobe and handles conversion and merging, and Deno helps yt-dlp read YouTube links.

   ~~~powershell
   winget install -e --id Python.Python.3.12
   winget install -e --id Gyan.FFmpeg
   winget install -e --id DenoLand.Deno
   ~~~

   If Windows can't find winget, install or update **App Installer** in Microsoft Store. Close Terminal after installation. Restart Windows if the new commands aren't found.

2. Download the ZIP above, right-click it and choose **Extract All**. Use a short local folder like C:\Snatch. Open the extracted folder.
3. Double-click **run.cmd**. The first launch downloads the pinned yt-dlp package into a private Python environment in this folder. Keep the command window open while using Snatch. If the browser doesn't open, visit [127.0.0.1:8731](http://127.0.0.1:8731).
4. Paste one YouTube, Instagram, X/Twitter or TikTok video link. Choose **MP4** or **MP3**. Click **Change** to select another folder for this session, or leave it at Downloads. Click **Download** and wait for the saved filename before closing the window.

MP4 defaults to the best available quality. Optional limits apply to frame height. Snatch keeps the original aspect ratio, copies compatible video streams and adds no watermark. Existing marks remain. Turn off **Include audio** for silent clips. Some high-quality codecs need a player such as VLC. Progress is approximate and may restart for separate audio tracks.

MP3 uses high-quality variable bitrate encoding. Conversion can't restore information missing from the source.

![Snatch in MP3 mode](docs/audio.png)

## iPhone Shortcut

**Your PC must be on, awake and running phone.cmd.** This Shortcut starts a download to the PC's selected folder. The file stays on the PC.

### Connect your devices once

1. Install [Tailscale](https://tailscale.com/download) on the PC and iPhone and sign in to the same private network. Keep both connected. Tailscale is optional for desktop use.
2. Close any running Snatch command window. Double-click **phone.cmd** instead. This opens the desktop UI and enables a second local listener for the Shortcut.
3. In PowerShell run `tailscale serve --bg http://127.0.0.1:8732`. Follow any prompts to enable HTTPS. Copy the private HTTPS address printed by Tailscale. Use **Serve** only. Never enable Funnel or forward a router port. Keep access limited to your devices.
4. Press **Win + R**, enter `notepad "%USERPROFILE%\.snatch-token"` and copy the text to your phone privately. Anyone with this key and network access can trigger downloads. Don't share your configured Shortcut or screenshots of the key.

### Build the Shortcut

1. In **Shortcuts**, tap **+**, name it **Save to PC**, open Details and enable **Show in Share Sheet**. Accept URLs and text.
2. Add **Get URLs from Input** using **Shortcut Input**, then **Get Item from List** set to **First Item**.
3. Add **Get Contents of URL**. Set its URL to your private HTTPS address with `/download` appended once. Expand the options and choose **POST**.
4. Under **Headers**, add `Authorization` with value `Bearer YOUR_TOKEN`. Replace YOUR_TOKEN with the copied text, keeping the space.
5. Set **Request Body** to **JSON**. Add a Text field named `url` and select the **First Item** variable as its value. Add a Text field named `fmt` containing `mp4` or `mp3`. For silent video add a Boolean field named `audio` switched off.
6. Add **Get Dictionary Value** for `message` from the response, then **Show Result**. Share a video link and choose **Save to PC**. “Started on PC” confirms acceptance. Check the desktop page for completion or errors. Only one download runs at a time.

To disable phone access, close phone.cmd and use run.cmd. If this is your only Serve configuration, run `tailscale serve --https=443 off` to remove the route. To rotate the key, close Snatch, delete the .snatch-token file and reopen phone.cmd.

## When a link fails

- **Sites change.** Close Snatch, double-click **update.cmd** and reopen Snatch. This upgrades yt-dlp and its default dependencies. The original pin applies to fresh installs.
- **Private, age-restricted or login-only posts** may require authorized access. Check the link in your browser first. Snatch never asks for or saves social media passwords.
- **Optional browser cookies** grant access to signed-in sessions, potentially across multiple sites. Only use this on your own trusted PC with a dedicated browser profile. Close Snatch and the browser, open Command Prompt in the project folder and run `set SNATCH_BROWSER=firefox` followed by `run.cmd` in that same window. This passes yt-dlp's `--cookies-from-browser firefox` option for that session. Close the terminal to return to normal. Avoid using this with phone mode. Never export or share cookie files. Browser security may prevent access, and cookies don't guarantee a download.
- **Network or site errors** can result from outages, rate limits or blocked connections. Try later. A failed request alone doesn't mean you need cookies.
- **No matching stream** means you can try Best available, or disable audio if the source is silent. For conversion problems check that `ffmpeg -version` and `ffprobe -version` work in a new terminal.

## Local checks

After first launch, run `.venv\Scripts\python -m unittest` from the project directory. The tests generate a one-second portrait clip and use a local HTTP server, yt-dlp and FFmpeg to check audio selection, aspect ratio, progress and filename collisions.
