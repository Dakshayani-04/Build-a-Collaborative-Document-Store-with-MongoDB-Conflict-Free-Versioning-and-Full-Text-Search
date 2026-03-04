Demo recording instructions

Prerequisites

- Node.js (16+)
- ffmpeg (for conversion to MP4)
- The frontend app running at `http://localhost:3000` (run your frontend with `npm run dev` or `docker-compose up frontend`)

Steps to record the demo

1. Open a terminal in the project root (where this README lives).
2. Install dependencies:

```bash
cd "C:/gpp tasks/Build a Real-Time Streaming RAG Application with FastAPI/demo"
npm install
npx playwright install chromium
```

3. Run the recorder (this will launch a headless Chromium, visit the frontend, optionally upload `sample_doc.txt`, run a query, and produce `videos/video.webm`):

```bash
npm run record
```

4. Convert to MP4 (requires `ffmpeg` installed and on PATH):

```bash
npm run convert
```

Output

- `demo/videos/video.webm` (raw recording)
- `demo/videos/video.mp4` (converted MP4)

Upload to YouTube

- Sign in to your YouTube account and click Upload → select the `demo/videos/video.mp4` file.
- Fill title/description and publish. After upload, copy the video URL and share it.

Notes and troubleshooting

- If the frontend is not running at `http://localhost:3000` update the URL in `record_demo.js` accordingly.
- If the file input in your UI uses a custom selector, adjust `uploadSelector` in `record_demo.js`.
- If you want visible browser (non-headless) for a nicer capture, change `chromium.launch()` to `chromium.launch({ headless: false })` in `record_demo.js` (this will still capture video).

Automated YouTube upload

This repository includes `upload_youtube.js` — a small Node.js script that uploads `demo/videos/video.mp4` to YouTube using the YouTube Data API.

Prerequisites

- A Google account with YouTube access
- Create OAuth 2.0 credentials: go to Google Cloud Console -> APIs & Services -> Credentials -> Create Credentials -> OAuth client ID. Use `Desktop` as the application type.
- Enable the YouTube Data API for your project.
- Download the JSON credentials and save it next to this README as `demo/credentials.json`.

First-time token generation

1. From the `demo` folder run:

```bash
node upload_youtube.js
```

2. The script will print an authorization URL. Open the URL in a browser, grant consent, and paste the resulting code back into the terminal.
3. The script stores the token in `demo/token.json` for future uploads.

Uploading the video
After `demo/videos/video.mp4` exists, run:

```bash
node upload_youtube.js demo/videos/video.mp4 --title "RAG Demo" --description "Automated demo of the RAG app" --privacy unlisted
```

Notes

- The script will output the uploaded video's YouTube URL after success.
- If you prefer a GUI-driven flow, generate the token.json using `node upload_youtube.js` once, then run the same command to upload any subsequent videos.

Security

- Keep `credentials.json` and `token.json` out of public repos. Do not commit them to GitHub.

If you want, I can also provide a step-by-step video showing the OAuth flow locally (that step cannot be automated from my environment because it requires your Google account interaction).
