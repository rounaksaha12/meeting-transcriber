# Bug Fix Summary

## 1. Audio playback in speaker modal crashes on large files (`static/index.html`)

**Root cause:** `playAudioSlice` used the Web Audio API (`fetch` → `ArrayBuffer` →
`decodeAudioData`) to play 10-second clips. `decodeAudioData` decodes the *entire* audio
file into raw PCM in memory. For a 45 MB M4A (≈47 min meeting), the decoded PCM is
roughly **1 GB** of floats. Clicking a second speaker's play button decoded the file a
second time, exhausting browser memory and crashing the tab.

**Fix:** Replaced the Web Audio API approach with a plain `HTMLAudioElement`. The browser
streams the file from the blob URL and seeks to the requested timestamp with
`audio.currentTime`, never loading more than a small buffer into memory. A `setTimeout`
stops playback after 10 seconds.

Removed: `audioCache`, `activeAudioCtx`, `activeAudioSrc`.
Added: `activeAudioEl`, `activeStopTimer`.

---

## 2. Live transcription never produces output (`static/index.html`)

**Root cause:** `startLive()` is an `async` function. It called
`await navigator.mediaDevices.getUserMedia(...)` before creating the `AudioContext`.
Browsers only allow `AudioContext` to start in the "running" state when it is created
synchronously inside a user-gesture handler. After an `await`, the user-gesture context
is lost, so the `AudioContext` is created in the "suspended" state. A suspended context
never fires `ScriptProcessor.onaudioprocess`, so no audio was ever sent to the server.

**Fix:** Moved `new AudioContext({ sampleRate: 16000 })` to the very first line of
`startLive()`, before any `await`. Added an explicit `audioCtx.resume()` call afterwards
as a belt-and-suspenders guard.

---

## 3. `getUserMedia` failure leaves UI in broken state (`static/index.html`)

**Root cause:** If the user denied microphone access, `getUserMedia` threw and the
`async` function exited, but the Start button remained disabled and the recording badge
stayed visible.

**Fix:** Wrapped `getUserMedia` in a `try/catch`. On failure, the UI is reset to its
idle state and an alert explains the error.

---

## 4. WebSocket connection errors were silent (`static/index.html`)

**Root cause:** The live-transcription WebSocket had no `onerror` or `onclose` handlers.
If the server-side Deepgram connection failed, the browser received either nothing or an
`{"type":"error","message":"..."}` JSON message that was silently dropped.

**Fix:** Added `ws.onerror` (logs to console) and `ws.onclose` (calls `stopLive()` if
the connection drops while still recording). The `onmessage` handler now logs
`type: "error"` messages instead of silently ignoring them. The `onaudioprocess` guard
was strengthened to `!ws || ws.readyState !== WebSocket.OPEN`.

---

## 5. Null speaker/transcript fields crash the save modal (`static/index.html`)

**Root cause:** Deepgram's API marks `speaker` and `transcript` as optional (`null`
is valid). Several places assumed they were always set:
- `utt.transcript.slice(0, 140)` in `openSaveModal` → `TypeError` if `transcript` is `null`
- `seen.set(u.speaker, u)` used `null` as a Map key → `speakerColors[null % 6]` resolved
  to an unexpected index
- `nameMap[u.speaker]` in `confirmSave` could be `undefined`, producing `[undefined]` in
  the downloaded transcript

**Fix:**
- Normalized all utterances at parse time: `speaker ?? 0`, `transcript || ''`, `start ?? 0`
- `openSaveModal` now uses `u.speaker ?? 0` when building the `seen` Map and when
  referencing `speakerColors`
- `confirmSave` skips `NaN` keys from `parseInt`, uses `u.speaker ?? 0` for lookup, and
  falls back to a default name
- Wrapped the entire `openSaveModal` body in `try/catch` so any remaining edge case
  shows an alert rather than silently failing

---

## 6. `json.dump` crash on datetime objects in CLI transcript mode (`src/transcribe.py`)

**Root cause:** `json.dump({"transcript": ..., "raw": response}, ...)` serialized the
Deepgram `response.dict()` which can contain `datetime` objects. The default JSON
encoder doesn't handle `datetime`, raising `TypeError`.

**Fix:** Added `default=str` to `json.dump`, which serializes non-serializable types
(datetime, etc.) as strings.

---

## 7. Minor launch script improvements (`launch.sh`)

- Appended server stdout/stderr to `server.log` for easier debugging.
- Added an `echo "server is up"` confirmation after the readiness poll succeeds.
