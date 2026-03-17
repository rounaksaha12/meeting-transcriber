#!/usr/bin/env python3
"""
Meeting Transcriber — CLI entry point.

Usage:
  python main.py server                      # start the web UI (default: port 8000)
  python main.py live                        # live mic transcription (CLI)
  python main.py file <path/to/audio.mp3>   # transcribe an uploaded file (CLI)
"""
import asyncio
import sys
from src.config import DEEPGRAM_API_KEY


def usage():
    print(__doc__)
    sys.exit(1)


def main():
    if len(sys.argv) < 2:
        usage()

    mode = sys.argv[1]

    if mode == "server":
        import uvicorn
        port = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
        uvicorn.run("src.server:app", host="0.0.0.0", port=port, reload=True)

    elif mode == "live":
        from src.live import stream_microphone
        asyncio.run(stream_microphone(DEEPGRAM_API_KEY))

    elif mode == "file":
        if len(sys.argv) < 3:
            print("Error: provide a file path.\n  python main.py file <path>")
            sys.exit(1)
        from src.transcribe import transcribe_and_save
        out = asyncio.run(transcribe_and_save(DEEPGRAM_API_KEY, sys.argv[2]))
        print(f"\nDone. Output: {out}")

    else:
        usage()


if __name__ == "__main__":
    main()
