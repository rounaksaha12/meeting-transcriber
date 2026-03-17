"""
Live transcription via WebSocket streaming to Deepgram (CLI mode).
"""
import asyncio
import sys
import signal

from deepgram import DeepgramClient
from deepgram.listen.v1.socket_client import ListenV1Results


async def stream_microphone(api_key: str):
    try:
        import sounddevice as sd
    except ImportError:
        print("sounddevice is required for live mode: pip install sounddevice")
        sys.exit(1)

    dg = DeepgramClient(api_key=api_key)
    stop_event = asyncio.Event()
    loop = asyncio.get_event_loop()
    loop.add_signal_handler(signal.SIGINT, stop_event.set)

    final_text = ""

    with dg.listen.v1.connect(
        model="nova-3",
        language="en-US",
        encoding="linear16",
        sample_rate="16000",
        smart_format="true",
        interim_results="true",
        punctuate="true",
    ) as socket:
        print("Listening... (Ctrl+C to stop)\n")

        CHUNK = 4096
        SAMPLE_RATE = 16000

        def audio_callback(indata, frames, time, status):
            if status:
                print(f"Audio status: {status}", file=sys.stderr)
            socket.send_media(bytes(indata))

        import sounddevice as sd
        with sd.RawInputStream(
            samplerate=SAMPLE_RATE,
            blocksize=CHUNK,
            dtype="int16",
            channels=1,
            callback=audio_callback,
        ):
            while not stop_event.is_set():
                msg = socket.recv()
                if isinstance(msg, ListenV1Results):
                    text = msg.channel.alternatives[0].transcript
                    if text:
                        if msg.is_final:
                            final_text += (" " if final_text else "") + text
                            print(f"\r{final_text}", flush=True)
                        else:
                            print(f"\r{final_text} [{text}]", end="", flush=True)

        socket.send_close_stream()

    print("\nDone.")
