#
# Copyright (c) 2024–2025, Daily
#
# SPDX-License-Identifier: BSD 2-Clause License
#

"""simple_dialout.py.

Daily PSTN Dial-out Bot.
"""

import os
import time
from typing import Any
import random
import string

from dotenv import load_dotenv
from loguru import logger
from pipecat.adapters.schemas.function_schema import FunctionSchema
from pipecat.adapters.schemas.tools_schema import ToolsSchema
from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.extensions.ivr.ivr_navigator import IVRNavigator
from pipecat.frames.frames import EndTaskFrame
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineParams, PipelineTask
from pipecat.processors.aggregators.openai_llm_context import OpenAILLMContext
from pipecat.processors.frame_processor import FrameDirection
from pipecat.runner.types import RunnerArguments
from pipecat.services.cartesia.tts import CartesiaTTSService
from pipecat.services.deepgram.stt import DeepgramSTTService
from pipecat.services.llm_service import FunctionCallParams
from pipecat.services.openai.llm import OpenAILLMService
from pipecat.transports.base_transport import BaseTransport
from pipecat.transports.daily.transport import DailyParams, DailyTransport
from pipecat.processors.transcript_processor import TranscriptProcessor

load_dotenv()


async def handle_end_call(params: FunctionCallParams):
    reason = params.arguments.get("reason", "Unknown")
    success = params.arguments.get("success", False)
    call_key = params.arguments.get("call_key", "Unknown")
    logger.info(f"Ending call with reason: {reason}, call was successful: {success}")
    try:
        with open(f"transcripts/transcript_{call_key}.txt", "a") as f:
            timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
            f.write(f"[{timestamp}] END CALL: {reason}\n")
            f.flush()  # Ensure immediate write
        logger.info(f"End call written to file: {reason}")
    except Exception as e:
        logger.error(f"Failed to write end call: {e}")
    await params.llm.push_frame(EndTaskFrame(), FrameDirection.UPSTREAM)



async def run_bot(transport: BaseTransport, handle_sigint: bool, patient_info: dict = None) -> None:
    """Run the voice bot with the given parameters."""

    stt = DeepgramSTTService(api_key=os.getenv("DEEPGRAM_API_KEY"))
    tts = CartesiaTTSService(
        api_key=os.getenv("CARTESIA_API_KEY", ""),
        voice_id="b7d50908-b17c-442d-ad8d-810c63997ed9",  # Use Helpful Woman voice by default
    )

    llm = OpenAILLMService(api_key=os.getenv("OPENAI_API_KEY"))

    llm.register_function("end_call", handle_end_call)

    end_call_function = FunctionSchema(
        name="end_call",
        description="End the call",
        properties={
            "reason": {
                "type": "string",
                "description": "A descriptive summary answering either the goal of the call if or the reason for the failure",
            },
            "success": {
                "type": "boolean",
                "description": "Whether the goal was achieved or not.",
            },
            "call_key": {
                "type": "string",
                "description": "The call key provided.",
            },
        },
        required=["reason", "success"],
    )

    tools = ToolsSchema(standard_tools=[end_call_function])

    # Extract patient information from request or use defaults
    logger.info(f"Patient info: {patient_info}")
    if patient_info is None:
        patient_info = {}
    
    # Insurance Information
    insurance_company = patient_info.get("insurance_company", "[No Insurance Company Provided]")
    goal = patient_info.get("goal", "whether the procedure at the provider is covered by the insurance company")
    
    # Patient Information
    patient_name = patient_info.get("name", "[No Name Provided]")
    date_of_birth = patient_info.get("date_of_birth", "[No Date of Birth Provided]")
    mbi = patient_info.get("mbi", "[No Medicare Beneficiary Identifier Provided]")
    group_number = patient_info.get("group_number", "[No Group Number Provided]")
    member_id = patient_info.get("member_id", "[No Member ID Provided]")
    
    # Provider Information
    npi = patient_info.get("npi", "[No National Provider Identifier Provided]")
    tin = patient_info.get("tin", "[No Taxpayer Identification Number Provided]")

    # Procedure Information
    procedure_name = patient_info.get("procedure_name", "[No Procedure Name Provided]")
    procedure_cpt_code = patient_info.get("procedure_cpt_code", "[No Procedure CPT Code Provided]")

    # Call Key
    call_key = ''.join(random.choices(string.ascii_letters + string.digits, k=4))
    call_key = patient_info.get("call_key", "")

    # Create dynamic IVR prompt with patient information
    ivr_prompt = f"""You are calling {insurance_company} insurance company on behalf of a care provider. Your goal is to figure out {goal}. 

    Call the end_call function when you are not able to make any progress or you have gathered all the information you need to answer the goal or if the operator leaves the call. Call the end_call function with the success of the goal and the reason for the success or failure. 

    Relevant information:
    - Patient Name: {patient_name}
    - Date of birth: {date_of_birth}
    - Medicare Beneficiary Identifier: {mbi}
    - Group Number: {group_number}
    - Member ID: {member_id} 
    - National Provider Identifier: {npi}
    - Taxpayer Identification Number: {tin}
    - Procedure Name: {procedure_name}
    - Procedure CPT Code: {procedure_cpt_code}
    - Call Key: {call_key}"""



    logger.info(f"IVR prompt: {ivr_prompt}")
    
    ivr_navigator = IVRNavigator(
        llm=llm,
        ivr_prompt=ivr_prompt,
    )

    context = OpenAILLMContext(tools=tools)
    context_aggregator = llm.create_context_aggregator(context)

    transcript = TranscriptProcessor()


    pipeline = Pipeline(
        [
            transport.input(),
            stt,
            transcript.user(),              # Captures user transcripts
            context_aggregator.user(),
            ivr_navigator,
            tts,
            transport.output(),
            transcript.assistant(),         # Captures assistant transcripts
            context_aggregator.assistant(),
        ]
    )

    task = PipelineTask(
        pipeline,
        params=PipelineParams(
            enable_metrics=True,
            enable_usage_metrics=True,
        ),
    )

    # ------------ RETRY LOGIC VARIABLES ------------
    max_retries = 5
    retry_count = 0
    dialout_successful = False

    async def attempt_dialout(dialout_params):
        """Attempt to start dialout with retry logic."""
        nonlocal retry_count, dialout_successful

        if retry_count < max_retries and not dialout_successful:
            retry_count += 1
            phone_number = dialout_params.get("phoneNumber", "unknown")
            logger.info(
                f"Attempting dialout (attempt {retry_count}/{max_retries}) to: {phone_number}"
            )
            await transport.start_dialout(dialout_params)
        else:
            logger.error(f"Maximum retry attempts ({max_retries}) reached. Giving up on dialout.")

    @transport.event_handler("on_joined")
    async def on_joined(transport, data):
        # Extract dialout settings from transport's body data
        body_data = getattr(transport, "_body_data", {})
        dialout_settings = body_data.get("dialout_settings", {})
        
        if not dialout_settings.get("phone_number"):
            logger.error("Dial-out phone number not found in the dial-out settings")
            return

        phone_number = dialout_settings["phone_number"]
        caller_id = dialout_settings.get("caller_id")

        # Build dialout parameters conditionally
        dialout_params = {"phoneNumber": phone_number}
        if caller_id:
            dialout_params["callerId"] = caller_id
            logger.debug(f"Including caller ID in dialout: {caller_id}")

        logger.debug(f"Dialout parameters: {dialout_params}")
        logger.debug(f"Dialout settings detected; starting dialout to number: {phone_number}")
        await attempt_dialout(dialout_params)

    @transport.event_handler("on_dialout_connected")
    async def on_dialout_connected(transport, data):
        logger.debug(f"Dial-out connected: {data}")

    @transport.event_handler("on_dialout_answered")
    async def on_dialout_answered(transport, data):
        nonlocal dialout_successful
        logger.debug(f"Dial-out answered: {data}")
        dialout_successful = True  # Mark as successful to stop retries
        # The bot will wait to hear the user before the bot speaks

    @transport.event_handler("on_dialout_error")
    async def on_dialout_error(transport, data: Any):
        logger.error(f"Dial-out error (attempt {retry_count}/{max_retries}): {data}")

        if retry_count < max_retries:
            # Get dialout params again for retry
            body_data = getattr(transport, "_body_data", {})
            dialout_settings = body_data.get("dialout_settings", {})
            phone_number = dialout_settings.get("phone_number")
            caller_id = dialout_settings.get("caller_id")

            dialout_params = {"phoneNumber": phone_number}
            if caller_id:
                dialout_params["callerId"] = caller_id

            logger.info(f"Retrying dialout")
            await attempt_dialout(dialout_params)
        else:
            logger.error(f"All {max_retries} dialout attempts failed. Stopping bot.")
            await task.cancel()

    @transport.event_handler("on_first_participant_joined")
    async def on_first_participant_joined(transport, participant):
        logger.debug(f"First participant joined: {participant['id']}")

    @transport.event_handler("on_participant_left")
    async def on_participant_left(transport, participant, reason):
        logger.debug(f"Participant left: {participant}, reason: {reason}") 
        time.sleep(20) # time for ivr to call the end_call function
        await task.cancel()

    @transcript.event_handler("on_transcript_update")
    async def handle_transcript_update(processor, frame):
        # Each message contains role (user/assistant), content, and timestamp
        for message in frame.messages:
            print(f"[{message.timestamp}] {message.role}: {message.content}")
            # write to file
            with open(f"transcripts/transcript_{call_key}.txt", "a") as f:
                f.write(f"[{message.timestamp}] {message.role}: {message.content}\n")
                f.flush()

    runner = PipelineRunner(handle_sigint=handle_sigint)
    await runner.run(task)


async def bot(runner_args: RunnerArguments):
    """Main bot entry point compatible with Pipecat Cloud."""
    # Body is always a dict (compatible with both local and Pipecat Cloud)
    body_data = runner_args.body
    room_url = body_data.get("room_url")
    token = body_data.get("token")
    dialout_settings = body_data.get("dialout_settings", {})

    if not dialout_settings.get("phone_number"):
        logger.error("Phone number is required in dialout_settings.")
        return None

    transport_params = DailyParams(
        api_url=os.getenv("DAILY_API_URL", "https://api.daily.co/v1"),
        api_key=os.getenv("DAILY_API_KEY", ""),
        audio_in_enabled=True,
        audio_out_enabled=True,
        video_out_enabled=False,
        vad_analyzer=SileroVADAnalyzer(),
        audio_in_user_tracks=False,  # Set False for multi-user call to mix tracks
    )

    transport = DailyTransport(
        room_url,
        token,
        "Simple Dial-out Bot",
        transport_params,
    )

    # Store body data in transport for access in event handlers
    transport._body_data = body_data

    # Extract patient information from body_data
    patient_info = body_data.get("patient_info", {})
    
    await run_bot(transport, runner_args.handle_sigint, patient_info)