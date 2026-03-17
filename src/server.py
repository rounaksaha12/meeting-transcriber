"""
FastAPI web server for the meeting transcriber.
"""
import asyncio
import json
from pathlib import Path

from fastapi import FastAPI, File, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from deepgram import AsyncDeepgramClient
from deepgram.listen.v1.socket_client import ListenV1Results

from src.config import DEEPGRAM_API_KEY

app = FastAPI(title="Meeting Transcriber")
app.mount("/static", StaticFiles(directory="static"), name="static")

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


@app.get("/", response_class=HTMLResponse)
async def root():
    return HTMLResponse(content=(Path("static") / "index.html").read_text())


# ---------------------------------------------------------------------------
# File transcription
# ---------------------------------------------------------------------------

@app.post("/api/transcribe")
async def transcribe_upload(file: UploadFile = File(...)):
    data = await file.read()
    dg = AsyncDeepgramClient(api_key=DEEPGRAM_API_KEY)

    response = await dg.listen.v1.media.transcribe_file(
        request=data,
        model="nova-3",
        language="en-US",
        smart_format=True,
        punctuate=True,
        utterances=True,
        diarize=True,
    )

    utterances = []
    try:
        raw = response.results.utterances or []
        for utt in raw:
            if utterances and utterances[-1]["speaker"] == utt.speaker:
                # merge consecutive same-speaker utterances
                utterances[-1]["transcript"] += " " + utt.transcript
                utterances[-1]["end"] = utt.end
            else:
                utterances.append({
                    "speaker": utt.speaker,
                    "transcript": utt.transcript,
                    "start": utt.start,
                    "end": utt.end,
                })
    except AttributeError:
        pass

    # Fallback flat transcript if no utterances
    flat = ""
    try:
        flat = response.results.channels[0].alternatives[0].transcript
    except (AttributeError, IndexError):
        pass

    out_path = UPLOAD_DIR / f"{Path(file.filename).stem}.json"
    out_path.write_text(json.dumps({"utterances": utterances, "transcript": flat}, indent=2))

    return {"utterances": utterances, "transcript": flat}


# ---------------------------------------------------------------------------
# Live transcription via WebSocket
# ---------------------------------------------------------------------------

@app.websocket("/ws/live")
async def live_transcription(websocket: WebSocket):
    """
    Browser connects here, streams raw PCM audio (Int16, 16 kHz, mono),
    receives JSON: {"type": "transcript", "text": "...", "is_final": bool}
    """
    await websocket.accept()
    dg = AsyncDeepgramClient(api_key=DEEPGRAM_API_KEY)

    try:
        async with dg.listen.v1.connect(
            model="nova-3",
            language="en-US",
            encoding="linear16",
            sample_rate="16000",
            smart_format="true",
            interim_results="true",
            punctuate="true",
            diarize="true",
        ) as socket:

            async def receive_from_deepgram():
                async for message in socket:
                    if isinstance(message, ListenV1Results):
                        text = message.channel.alternatives[0].transcript
                        if text:
                            # Extract speaker from first word (diarize=true)
                            words = message.channel.alternatives[0].words or []
                            speaker = int(words[0].speaker) if words and words[0].speaker is not None else 0
                            await websocket.send_json({
                                "type": "transcript",
                                "text": text,
                                "is_final": bool(message.is_final),
                                "speaker": speaker,
                                "start": message.start,
                            })

            dg_task = asyncio.create_task(receive_from_deepgram())

            try:
                while True:
                    audio_chunk = await websocket.receive_bytes()
                    await socket.send_media(audio_chunk)
            except WebSocketDisconnect:
                pass
            finally:
                dg_task.cancel()
                await socket.send_close_stream()

    except Exception as e:
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
