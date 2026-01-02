from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple

import grpc
from scipy.io import wavfile

from sid_query_client.protos.sid_query import sid_query_pb2, sid_query_pb2_grpc

DEFAULT_SAMPLE_RATE = 16000
DEFAULT_CHANNELS = 1


def _parse_metadata(text: str) -> Dict[str, str]:
    if not text or not text.strip():
        return {}
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"metadata must be JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("metadata must be a JSON object")
    return {str(key): str(value) for key, value in data.items()}


def _normalize_entity_id(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    return value if value else None


def _load_audio_bytes(
    audio_path: str | None,
    encoding: str | None,
    sample_rate: float | int | None,
    channels: float | int | None,
) -> Tuple[bytes, int, int, str]:
    if not audio_path:
        raise ValueError("audio is required")
    path = Path(audio_path)
    data = path.read_bytes()

    enc = (encoding or "wav").strip().lower()
    sr = int(sample_rate) if sample_rate else 0
    ch = int(channels) if channels else 0

    if enc in ("wav", "wav_pcm16", "wave") and (sr <= 0 or ch <= 0):
        # Try to read wav header for missing audio_format fields.
        try:
            sr_read, wav_data = wavfile.read(str(path))
            if sr <= 0:
                sr = int(sr_read)
            if ch <= 0:
                ch = 1 if getattr(wav_data, "ndim", 1) == 1 else int(wav_data.shape[1])
        except Exception:
            pass

    if sr <= 0:
        sr = DEFAULT_SAMPLE_RATE
    if ch <= 0:
        ch = DEFAULT_CHANNELS

    return data, sr, ch, enc


def _make_stub(
    target: str,
) -> Tuple[
    grpc.Channel,
    sid_query_pb2_grpc.SpeakerRegistryServiceStub,
    sid_query_pb2_grpc.SpeakerQueryServiceStub,
]:
    channel = grpc.insecure_channel(target)
    return (
        channel,
        sid_query_pb2_grpc.SpeakerRegistryServiceStub(channel),
        sid_query_pb2_grpc.SpeakerQueryServiceStub(channel),
    )


def _format_rpc_error(exc: grpc.RpcError) -> str:
    code = exc.code().name if exc.code() else "UNKNOWN"
    details = exc.details() or "no details"
    return f"RPC error {code}: {details}"


def _build_entity_info(
    entity_id: str | None, entity_type: str | None, metadata: Dict[str, str]
) -> sid_query_pb2.EntityInfo:
    entity = sid_query_pb2.EntityInfo()
    if entity_id:
        entity.entity_id = entity_id
    if entity_type:
        entity.entity_type = entity_type
    if metadata:
        entity.metadata.update(metadata)
    return entity


def register_entity(
    target: str,
    timeout: float,
    entity_id: str | None,
    entity_type: str | None,
    metadata_json: str,
    audio_path: str | None,
    encoding: str | None,
    sample_rate: float | int | None,
    channels: float | int | None,
) -> Tuple[str, str]:
    try:
        metadata = _parse_metadata(metadata_json)
        entity = _build_entity_info(_normalize_entity_id(entity_id), entity_type, metadata)
        audio_bytes, sr, ch, enc = _load_audio_bytes(audio_path, encoding, sample_rate, channels)
        audio_format = sid_query_pb2.AudioFormat(sample_rate=sr, channels=ch, encoding=enc)
        req = sid_query_pb2.RegisterEntityRequest(
            entity=entity,
            audio=audio_bytes,
            audio_format=audio_format,
        )
    except Exception as exc:
        return "", f"input error: {exc}"

    channel, stub, _ = _make_stub(target)
    try:
        resp = stub.RegisterEntity(req, timeout=timeout)
        return resp.entity_id, "ok"
    except grpc.RpcError as exc:
        return "", _format_rpc_error(exc)
    finally:
        channel.close()


def update_entity(
    target: str,
    timeout: float,
    entity_id: str,
    metadata_json: str,
    audio_path: str | None,
    encoding: str | None,
    sample_rate: float | int | None,
    channels: float | int | None,
    overwrite: bool,
) -> str:
    if not entity_id or not entity_id.strip():
        return "input error: entity_id is required"

    try:
        metadata = _parse_metadata(metadata_json)
        audio_bytes, sr, ch, enc = _load_audio_bytes(audio_path, encoding, sample_rate, channels)
        audio_format = sid_query_pb2.AudioFormat(sample_rate=sr, channels=ch, encoding=enc)
        req = sid_query_pb2.UpdateEntityRequest(
            entity_id=entity_id.strip(),
            audio=audio_bytes,
            audio_format=audio_format,
            overwrite=bool(overwrite),
        )
        if metadata:
            req.metadata.update(metadata)
    except Exception as exc:
        return f"input error: {exc}"

    channel, stub, _ = _make_stub(target)
    try:
        stub.UpdateEntity(req, timeout=timeout)
        return "ok"
    except grpc.RpcError as exc:
        return _format_rpc_error(exc)
    finally:
        channel.close()


def delete_entity(target: str, timeout: float, entity_id: str) -> str:
    if not entity_id or not entity_id.strip():
        return "input error: entity_id is required"
    req = sid_query_pb2.DeleteEntityRequest(entity_id=entity_id.strip())
    channel, stub, _ = _make_stub(target)
    try:
        resp = stub.DeleteEntity(req, timeout=timeout)
        return "ok" if resp.success else "not found"
    except grpc.RpcError as exc:
        return _format_rpc_error(exc)
    finally:
        channel.close()


def query_speaker(
    target: str,
    timeout: float,
    audio_path: str | None,
    encoding: str | None,
    sample_rate: float | int | None,
    channels: float | int | None,
    top_k: float | int | None,
    score_threshold: float,
    return_score: bool,
) -> Tuple[List[List[str]], str]:
    try:
        audio_bytes, sr, ch, enc = _load_audio_bytes(audio_path, encoding, sample_rate, channels)
        audio_format = sid_query_pb2.AudioFormat(sample_rate=sr, channels=ch, encoding=enc)
        config = sid_query_pb2.QueryConfig(
            top_k=int(top_k) if top_k else 5,
            score_threshold=float(score_threshold),
            return_score=bool(return_score),
        )
        req = sid_query_pb2.QuerySpeakerRequest(
            audio=audio_bytes, audio_format=audio_format, query_config=config
        )
    except Exception as exc:
        return [], f"input error: {exc}"

    channel, _, query_stub = _make_stub(target)
    try:
        resp = query_stub.QuerySpeaker(req, timeout=timeout)
    except grpc.RpcError as exc:
        return [], _format_rpc_error(exc)
    finally:
        channel.close()

    rows: List[List[str]] = []
    for match in resp.matches:
        entity = match.entity
        rows.append(
            [
                entity.entity_id,
                entity.entity_type,
                json.dumps(dict(entity.metadata), ensure_ascii=True),
                f"{match.score:.6f}" if return_score else "",
            ]
        )
    return rows, f"matches: {len(rows)}"


def list_entities_all(
    target: str,
    timeout: float,
    max_id: float | int | None,
    max_missing: float | int | None,
) -> Tuple[List[List[str]], str]:
    upper = int(max_id) if max_id else 10000
    missing_limit = int(max_missing) if max_missing else 200
    if upper <= 0:
        return [], "input error: max_id must be > 0"
    if missing_limit <= 0:
        return [], "input error: max_missing must be > 0"

    rows: List[List[str]] = []
    errors: List[str] = []
    channel, stub, _ = _make_stub(target)
    try:
        missing = 0
        for entity_id in range(1, upper + 1):
            req = sid_query_pb2.GetEntityRequest(entity_id=str(entity_id))
            try:
                resp = stub.GetEntity(req, timeout=timeout)
            except grpc.RpcError as exc:
                if exc.code() == grpc.StatusCode.NOT_FOUND:
                    missing += 1
                    if missing >= missing_limit:
                        break
                    continue
                errors.append(_format_rpc_error(exc))
                continue
            missing = 0
            entity = resp.entity
            if not entity.entity_id and not entity.entity_type and not entity.metadata:
                continue
            rows.append(
                [
                    entity.entity_id,
                    entity.entity_type,
                    json.dumps(dict(entity.metadata), ensure_ascii=True),
                ]
            )
    finally:
        channel.close()

    status = f"found {len(rows)} entities (scanned up to {upper})"
    if errors:
        status = f"{status}; {len(errors)} errors"
    return rows, status
