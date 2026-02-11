import streamlit as st
import asyncio
import json
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

LOCAL_URL = "http://127.0.0.1:8001/mcp"
REMOTE_URL = "http://127.0.0.1:8002/mcp"


#CORE PROCESSING

async def process_request(user_input):

    # CONNECT LOCAL SERVER
    async with streamable_http_client(LOCAL_URL) as local_transport:
        local_read, local_write, _ = local_transport

        async with ClientSession(local_read, local_write) as local_client:
            await local_client.initialize()

            #Classify sensitivity
            classification = await local_client.call_tool(
                "classify_sensitivity",
                {"text": user_input}
            )

            data = json.loads(classification.content[0].text)
            sensitivity = data["sensitivity_level"]

            #HIGH
            if sensitivity == "HIGH":

                # Always redact first
                redacted = await local_client.call_tool(
                    "redact_pii",
                    {"text": user_input}
                )

                redacted_text = json.loads(
                    redacted.content[0].text
                )["redacted_text"]

            #MEDIUM
            elif sensitivity == "MEDIUM":

                redacted = await local_client.call_tool(
                    "redact_pii",
                    {"text": user_input}
                )

                redacted_text = json.loads(
                    redacted.content[0].text
                )["redacted_text"]

            #LOW
            else:
                redacted_text = user_input

    #REMOTE CALL
    async with streamable_http_client(REMOTE_URL) as remote_transport:
        remote_read, remote_write, _ = remote_transport

        async with ClientSession(remote_read, remote_write) as remote_client:
            await remote_client.initialize()

            remote = await remote_client.call_tool(
                "reason_about",
                {"query": redacted_text}
            )

            return sensitivity, remote.content[0].text


#STREAMLIT UI

st.title("🔒 Privacy-First MCP System")

user_input = st.text_area("Enter request")

if st.button("Process"):

    if user_input.strip():

        sensitivity, result = asyncio.run(
            process_request(user_input)
        )

        st.subheader("Sensitivity Level")
        st.code(sensitivity)

        st.subheader("Result")
        st.write(result)
