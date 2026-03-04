const fs = require('fs');
const path = require('path');
const readline = require('readline');
const {google} = require('googleapis');

const SCOPES = ['https://www.googleapis.com/auth/youtube.upload'];
const CREDENTIALS_PATH = path.join(__dirname, 'credentials.json');
const TOKEN_PATH = path.join(__dirname, 'token.json');

function ask(question) {
  const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
  return new Promise(resolve => rl.question(question, ans => { rl.close(); resolve(ans); }));
}

async function authorize() {
  if (!fs.existsSync(CREDENTIALS_PATH)) {
    throw new Error('Missing credentials.json. See demo/README_DEMO.md for setup.');
  }
  const content = JSON.parse(fs.readFileSync(CREDENTIALS_PATH, 'utf8'));
  const {client_secret, client_id, redirect_uris} = content.installed || content.web;
  const oAuth2Client = new google.auth.OAuth2(client_id, client_secret, redirect_uris[0]);

  if (fs.existsSync(TOKEN_PATH)) {
    const token = JSON.parse(fs.readFileSync(TOKEN_PATH, 'utf8'));
    oAuth2Client.setCredentials(token);
    return oAuth2Client;
  }

  const authUrl = oAuth2Client.generateAuthUrl({ access_type: 'offline', scope: SCOPES });
  console.log('Authorize this app by visiting this url:\n', authUrl);
  const code = await ask('Enter the code from that page here: ');
  const {tokens} = await oAuth2Client.getToken(code.trim());
  oAuth2Client.setCredentials(tokens);
  fs.writeFileSync(TOKEN_PATH, JSON.stringify(tokens, null, 2));
  console.log('Saved token to', TOKEN_PATH);
  return oAuth2Client;
}

async function upload(auth, filePath, opts) {
  const youtube = google.youtube({version: 'v3', auth});
  const fileSize = fs.statSync(filePath).size;
  const res = await youtube.videos.insert({
    part: ['snippet','status'],
    notifySubscribers: false,
    requestBody: {
      snippet: {
        title: opts.title || 'RAG Demo Video',
        description: opts.description || 'Automated demo of the Real-Time Streaming RAG Application',
        tags: opts.tags || ['RAG','FastAPI','demo']
      },
      status: {
        privacyStatus: opts.privacyStatus || 'unlisted'
      }
    },
    media: { body: fs.createReadStream(filePath) }
  }, {
    // Use the `onUploadProgress` event from Axios via googleapis
    onUploadProgress: evt => {
      const progress = (evt.bytesRead / fileSize) * 100;
      process.stdout.write(`Uploading: ${progress.toFixed(2)}%\r`);
    }
  });

  console.log('\nUpload complete. Video id:', res.data.id);
  console.log('Watch at: https://youtu.be/' + res.data.id);
  return res.data;
}

(async function main(){
  try {
    const args = require('minimist')(process.argv.slice(2));
    const file = args._[0] || path.join(__dirname, 'videos', 'video.mp4');
    if (!fs.existsSync(file)) {
      console.error('Video file not found:', file);
      process.exit(1);
    }
    const auth = await authorize();
    const info = await upload(auth, file, { title: args.title, description: args.description, privacyStatus: args.privacy || 'unlisted' });
    console.log('Uploaded:', info);
  } catch (err) {
    console.error('Error:', err.message || err);
    process.exit(1);
  }
})();
