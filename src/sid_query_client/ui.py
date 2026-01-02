from __future__ import annotations

import os

import gradio as gr

from sid_query_client.inferencers.speaker import (
    delete_entity,
    list_entities_all,
    query_speaker,
    register_entity,
    update_entity,
)


def _env_float(name: str, default: float) -> float:
    value = os.getenv(name)
    if not value:
        return default
    try:
        return float(value)
    except ValueError:
        return default


DEFAULT_TARGET = os.getenv("SID_QUERY_GRPC_TARGET", "127.0.0.1:50051")
DEFAULT_TIMEOUT = _env_float("SID_QUERY_GRPC_TIMEOUT", 10.0)


def build_demo() -> gr.Blocks:
    with gr.Blocks() as demo:
        gr.Markdown("# Sid Query Voiceprint CRUD")
        gr.Markdown(
            "Register, update, delete, and inspect voiceprint entities via the "
            "SpeakerRegistryService gRPC API."
        )

        with gr.Row():
            target = gr.Textbox(label="gRPC Target", value=DEFAULT_TARGET)
            timeout = gr.Number(label="RPC Timeout (s)", value=DEFAULT_TIMEOUT, precision=2)

        with gr.Tabs():
            with gr.Tab("Create"):
                audio = gr.Audio(label="Audio", type="filepath")
                with gr.Row():
                    entity_id = gr.Textbox(label="Entity ID (optional)")
                    entity_type = gr.Textbox(label="Entity Type", value="person")
                metadata = gr.Textbox(
                    label="Metadata (JSON object)",
                    lines=4,
                    placeholder='{"name":"alice","note":"sample"}',
                )
                with gr.Row():
                    encoding = gr.Dropdown(
                        ["wav", "pcm16"], value="wav", label="Audio Encoding"
                    )
                    sample_rate = gr.Number(
                        label="Sample Rate (0 = auto)", value=0, precision=0
                    )
                    channels = gr.Number(label="Channels (0 = auto)", value=0, precision=0)
                create_btn = gr.Button("Register")
                create_entity_id = gr.Textbox(label="Entity ID")
                create_status = gr.Textbox(label="Status")
                create_btn.click(
                    register_entity,
                    inputs=[
                        target,
                        timeout,
                        entity_id,
                        entity_type,
                        metadata,
                        audio,
                        encoding,
                        sample_rate,
                        channels,
                    ],
                    outputs=[create_entity_id, create_status],
                )

            with gr.Tab("Query"):
                query_audio = gr.Audio(label="Audio", type="filepath")
                with gr.Row():
                    query_encoding = gr.Dropdown(
                        ["wav", "pcm16"], value="wav", label="Audio Encoding"
                    )
                    query_sample_rate = gr.Number(
                        label="Sample Rate (0 = auto)", value=0, precision=0
                    )
                    query_channels = gr.Number(
                        label="Channels (0 = auto)", value=0, precision=0
                    )
                with gr.Row():
                    query_top_k = gr.Number(label="Top N", value=5, precision=0)
                    query_score_threshold = gr.Number(label="Score Threshold", value=0.0)
                    query_return_score = gr.Checkbox(label="Return Score", value=True)
                query_btn = gr.Button("Query")
                query_table = gr.Dataframe(
                    headers=["entity_id", "entity_type", "metadata", "score"],
                    datatype=["str", "str", "str", "str"],
                    row_count=(0, "dynamic"),
                )
                query_status = gr.Textbox(label="Status")
                query_btn.click(
                    query_speaker,
                    inputs=[
                        target,
                        timeout,
                        query_audio,
                        query_encoding,
                        query_sample_rate,
                        query_channels,
                        query_top_k,
                        query_score_threshold,
                        query_return_score,
                    ],
                    outputs=[query_table, query_status],
                )

            with gr.Tab("Update"):
                update_entity_id = gr.Textbox(label="Entity ID")
                update_audio = gr.Audio(label="Audio", type="filepath")
                update_metadata = gr.Textbox(
                    label="Metadata (JSON object)",
                    lines=4,
                    placeholder='{"tag":"new"}',
                )
                with gr.Row():
                    update_encoding = gr.Dropdown(
                        ["wav", "pcm16"], value="wav", label="Audio Encoding"
                    )
                    update_sample_rate = gr.Number(
                        label="Sample Rate (0 = auto)", value=0, precision=0
                    )
                    update_channels = gr.Number(
                        label="Channels (0 = auto)", value=0, precision=0
                    )
                overwrite = gr.Checkbox(label="Overwrite existing features", value=False)
                update_btn = gr.Button("Update")
                update_status = gr.Textbox(label="Status")
                update_btn.click(
                    update_entity,
                    inputs=[
                        target,
                        timeout,
                        update_entity_id,
                        update_metadata,
                        update_audio,
                        update_encoding,
                        update_sample_rate,
                        update_channels,
                        overwrite,
                    ],
                    outputs=update_status,
                )

            with gr.Tab("Delete"):
                delete_entity_id = gr.Textbox(label="Entity ID")
                delete_btn = gr.Button("Delete")
                delete_status = gr.Textbox(label="Status")
                delete_btn.click(
                    delete_entity,
                    inputs=[target, timeout, delete_entity_id],
                    outputs=delete_status,
                )

            with gr.Tab("List"):
                gr.Markdown(
                    "Listing scans IDs using GetEntity and stops after consecutive misses. "
                    "Adjust limits if your IDs are sparse."
                )
                with gr.Row():
                    list_max_id = gr.Number(label="Max ID to Scan", value=10000, precision=0)
                    list_max_missing = gr.Number(
                        label="Stop After Missing", value=200, precision=0
                    )
                list_btn = gr.Button("List All")
                list_table = gr.Dataframe(
                    headers=["entity_id", "entity_type", "metadata"],
                    datatype=["str", "str", "str"],
                    row_count=(0, "dynamic"),
                )
                list_status = gr.Textbox(label="Status")
                list_btn.click(
                    list_entities_all,
                    inputs=[target, timeout, list_max_id, list_max_missing],
                    outputs=[list_table, list_status],
                )
    return demo
