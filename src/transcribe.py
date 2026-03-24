"""
File transcription via Deepgram pre-recorded API.
"""
import asyncio
import json
import os
from datetime import datetime
from pathlib import Path

from deepgram import AsyncDeepgramClient


async def transcribe_file(api_key: str, file_path: str) -> dict:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    dg = AsyncDeepgramClient(api_key=api_key)

    with open(path, "rb") as f:
        data = f.read()

    print(f"Transcribing {path.name}...")
    response = await dg.listen.v1.media.transcribe_file(
        request=data,
        model="nova-3",
        language="en-US",
        smart_format=True,
        punctuate=True,
        paragraphs=True,
        utterances=True,
        diarize=True,
    )
    return response.dict()


def extract_transcript(response: dict) -> str:
    try:
        return response["results"]["channels"][0]["alternatives"][0]["transcript"]
    except (KeyError, IndexError):
        return ""


async def transcribe_and_save(api_key: str, file_path: str, output_dir: str = "transcripts") -> str:
    response = await transcribe_file(api_key, file_path)
    transcript = extract_transcript(response)

    os.makedirs(output_dir, exist_ok=True)
    out_path = Path(output_dir) / f"{Path(file_path).stem}.json"

    with open(out_path, "w") as f:
        json.dump({"transcript": transcript, "raw": response}, f, indent=2, default=str)

    print(f"Transcript saved to {out_path}")
    return str(out_path)
