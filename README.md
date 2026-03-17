# Meeting Transcriber

A minimalist meeting transcription app powered by [Deepgram](https://deepgram.com). Supports live microphone transcription and audio file upload, with speaker diarization and a clean web UI.

## Features

- **Live transcription** — streams microphone audio to Deepgram in real time
- **File upload** — transcribe any audio or video file
- **Speaker diarization** — automatically distinguishes between speakers
- **Speaker naming** — assign real names to speakers before saving
- **Audio preview** — play a 10-second clip per speaker to identify who is who
- **Save transcript** — downloads a plain text file formatted as `[Name] [timestamp] text`

## Prerequisites

- Python 3.8 or higher
- A [Deepgram API key](https://console.deepgram.com) (free tier includes $200 in credits)
- Chrome or Chromium (optional, for the desktop app launcher)

## Setup

**1. Clone the repository**

```bash
git clone https://github.com/your-username/meeting-transcriber.git
cd meeting-transcriber
```

**2. Install dependencies**

```bash
pip install -r requirements.txt
```

For live microphone transcription, also install:

```bash
pip install sounddevice
```

**3. Add your Deepgram API key**

```bash
cp .env.example .env
```

Open `.env` and replace the placeholder with your key:

```
DEEPGRAM_API_KEY=your_key_here
```

## Running

```bash
python3 main.py server
```

Then open [http://localhost:8000](http://localhost:8000) in your browser.

To use a different port:

```bash
python3 main.py server 9000
```

## Optional: desktop app launcher (Linux)

`launch.sh` starts the server and opens the UI as a standalone app window (using Chrome's app mode). It shuts the server down automatically when you close the window.

To add it to your application grid:

```bash
# Make the launcher executable
chmod +x launch.sh

# Create a desktop entry (replace /path/to with the actual path)
cat > ~/.local/share/applications/meeting-transcriber.desktop << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Meeting Transcriber
Comment=Live transcription and audio file upload powered by Deepgram
Exec=/path/to/meeting-transcriber/launch.sh
Icon=audio-input-microphone
Terminal=false
Categories=AudioVideo;Audio;
EOF

update-desktop-database ~/.local/share/applications/
```

## Project structure

```
meeting-transcriber/
├── main.py          # CLI entry point (server / live / file modes)
├── src/
│   ├── server.py    # FastAPI app: REST + WebSocket endpoints
│   ├── config.py    # Loads API key from .env
│   ├── live.py      # CLI live transcription (mic streaming)
│   └── transcribe.py# CLI file transcription
├── static/
│   └── index.html   # Single-page web UI
├── requirements.txt
└── .env.example
```

## Supported audio formats

MP3, WAV, M4A, FLAC, OGG, MP4, WebM — anything Deepgram accepts.
