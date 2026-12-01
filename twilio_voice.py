
import asyncio
import audioop
import base64
import json
import os

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.responses import Response

from google.genai import types


def create_twilio_router(client, model, knowledge_prompt):

    router = APIRouter()

    PUBLIC_BASE_URL = os.getenv(
        "PUBLIC_BASE_URL",
        "https://ajupy-voice-agent.onrender.com"
    ).rstrip("/")

    # ------------------------------------------
    # INCOMING CALL WEBHOOK
    # ------------------------------------------

    @router.post("/twilio/voice")
    async def incoming_call():

        websocket_url = (
            PUBLIC_BASE_URL
            .replace("https://", "wss://")
            .replace("http://", "ws://")
            + "/twilio/media"
        )

        twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Connect>
        <Stream url="{websocket_url}" />
    </Connect>
</Response>"""

        return Response(
            content=twiml,
            media_type="application/xml"
        )

    # ------------------------------------------
    # TWILIO MEDIA STREAM
    # ------------------------------------------

    @router.websocket("/twilio/media")
    async def twilio_media(websocket: WebSocket):

        await websocket.accept()

        print("Twilio phone connection established")

        stream_sid = None
        stream_ready = asyncio.Event()

        # Separate audio conversion states.
        input_rate_state = None
        output_rate_state = None

        try:

            live_config = types.LiveConnectConfig(
                response_modalities=["AUDIO"],

                output_audio_transcription=(
                    types.AudioTranscriptionConfig()
                ),

                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=(
                            types.PrebuiltVoiceConfig(
                                voice_name="Kore"
                            )
                        )
                    )
                ),

                system_instruction=(
                    "You are AJUPY AI, the official AJUPY "
                    "phone assistant. "

                    "Speak naturally, politely and clearly. "
                    "Keep phone responses concise. "

                    "Answer AJUPY service questions using "
                    "the knowledge base below. "

                    "Never invent prices, discounts, "
                    "guarantees or company policies. "

                    "If information is unavailable, say "
                    "that it needs confirmation from AJUPY. "

                    "Respond in the caller's language "
                    "whenever possible. "

                    "If the caller speaks Telugu, respond "
                    "in Telugu. "

                    "You are speaking over a phone call, "
                    "so avoid long answers. "

                    "\n\n" + knowledge_prompt()
                ),

                input_audio_transcription=(
                    types.AudioTranscriptionConfig()
                ),

                realtime_input_config=(
                    types.RealtimeInputConfig(
                        automatic_activity_detection=(
                            types.AutomaticActivityDetection(
                                disabled=False,
                                start_of_speech_sensitivity=(
                                    types.StartSensitivity
                                    .START_SENSITIVITY_HIGH
                                ),
                                end_of_speech_sensitivity=(
                                    types.EndSensitivity
                                    .END_SENSITIVITY_HIGH
                                ),
                                prefix_padding_ms=20,
                                silence_duration_ms=500
                            )
                        ),
                        activity_handling=(
                            types.ActivityHandling
                            .START_OF_ACTIVITY_INTERRUPTS
                        )
                    )
                )
            )

            async with client.aio.live.connect(
                model=model,
                config=live_config
            ) as session:

                print("Twilio connected to Gemini Live")

                # ----------------------------------
                # GEMINI AUDIO -> TWILIO PHONE
                # ----------------------------------

                async def send_gemini_audio():

                    nonlocal output_rate_state

                    while True:

                        async for message in session.receive():

                            if not message.server_content:
                                continue

                            content = message.server_content

                            if content.input_transcription:
                                text = (
                                    content.input_transcription.text
                                )
                                if text:
                                    print("CALLER:", text)

                            if content.output_transcription:
                                text = (
                                    content.output_transcription.text
                                )
                                if text:
                                    print("AJUPY:", text)

                            if content.model_turn:

                                for part in content.model_turn.parts:

                                    if not (
                                        part.inline_data
                                        and part.inline_data.data
                                    ):
                                        continue

                                    pcm24 = part.inline_data.data

                                    # Gemini PCM 24 kHz
                                    # Convert to PCM 8 kHz.
                                    pcm8, output_rate_state = (
                                        audioop.ratecv(
                                            pcm24,
                                            2,
                                            1,
                                            24000,
                                            8000,
                                            output_rate_state
                                        )
                                    )

                                    # PCM 8 kHz -> Twilio μ-law.
                                    ulaw_audio = audioop.lin2ulaw(
                                        pcm8,
                                        2
                                    )

                                    await stream_ready.wait()

                                    if not stream_sid:
                                        continue

                                    payload = base64.b64encode(
                                        ulaw_audio
                                    ).decode("ascii")

                                    await websocket.send_text(
                                        json.dumps({
                                            "event": "media",
                                            "streamSid": stream_sid,
                                            "media": {
                                                "payload": payload
                                            }
                                        })
                                    )

                            if content.turn_complete:
                                print(
                                    "AJUPY phone response completed"
                                )

                        await asyncio.sleep(0)

                gemini_task = asyncio.create_task(
                    send_gemini_audio()
                )

                try:

                    # ----------------------------------
                    # TWILIO PHONE -> GEMINI AUDIO
                    # ----------------------------------

                    while True:

                        raw_message = (
                            await websocket.receive_text()
                        )

                        data = json.loads(raw_message)

                        event = data.get("event")

                        if event == "connected":

                            print("Twilio media stream connected")

                        elif event == "start":

                            stream_sid = data.get(
                                "start", {}
                            ).get("streamSid")

                            stream_ready.set()

                            print(
                                "Twilio call started:",
                                stream_sid
                            )

                        elif event == "media":

                            payload = data.get(
                                "media", {}
                            ).get("payload")

                            if not payload:
                                continue

                            # Decode incoming μ-law audio.
                            ulaw_audio = base64.b64decode(
                                payload
                            )

                            # μ-law 8 kHz -> PCM 8 kHz.
                            pcm8 = audioop.ulaw2lin(
                                ulaw_audio,
                                2
                            )

                            # PCM 8 kHz -> PCM 16 kHz.
                            pcm16, input_rate_state = (
                                audioop.ratecv(
                                    pcm8,
                                    2,
                                    1,
                                    8000,
                                    16000,
                                    input_rate_state
                                )
                            )

                            await session.send_realtime_input(
                                audio=types.Blob(
                                    data=pcm16,
                                    mime_type="audio/pcm;rate=16000"
                                )
                            )

                        elif event == "stop":

                            print("Twilio call ended")
                            break

                finally:

                    gemini_task.cancel()

                    await asyncio.gather(
                        gemini_task,
                        return_exceptions=True
                    )

        except WebSocketDisconnect:

            print("Twilio disconnected")

        except Exception as error:

            print("TWILIO VOICE ERROR:", repr(error))

        finally:

            print("Twilio voice session ended")

    return router
