import json
from dataclasses import dataclass, field


def _normalize_keys(obj: any) -> any:
    """Recursively lower-case all dict keys for case-insensitive JSON access."""
    if isinstance(obj, dict):
        return {k.lower(): _normalize_keys(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_normalize_keys(item) for item in obj]
    return obj


@dataclass
class ScriptSegment:
    event_type: str       # "dialog" | "banner" | "marker"
    source_text: str      # body text
    character_original: str | None = None
    close_window: bool = False


# Character 2D ID → Character ID mapping (from Constants.cs C2dIdToCid)
_C2D_ID_TO_CID: dict[int, int] = {
    1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 8, 9: 9, 10: 10,
    11: 11, 12: 12, 13: 13, 14: 14, 15: 15, 16: 16, 17: 17, 18: 18, 19: 19, 20: 20,
    21: 21, 22: 21, 23: 21, 24: 21, 25: 21, 26: 21, 27: 22, 28: 23, 29: 24, 30: 25, 31: 26,
    32: 1, 33: 2, 34: 3, 35: 4, 36: 5, 37: 6, 38: 7, 39: 8, 40: 9, 41: 10,
    42: 11, 43: 12, 44: 13, 45: 14, 46: 15, 47: 16, 48: 17, 49: 18, 50: 19, 51: 20,
    52: 21, 53: 22, 54: 23, 55: 24, 57: 26, 58: 27, 59: 28, 60: 29, 61: 30, 62: 31,
    63: 32, 64: 33, 65: 34, 66: 35, 67: 36, 68: 37, 69: 38, 70: 39, 71: 40, 72: 41,
    73: 42, 74: 43, 75: 44, 76: 45, 77: 46, 78: 47, 79: 48, 80: 49, 81: 50, 82: 51,
    83: 52, 84: 53, 85: 54, 86: 55, 87: 56, 88: 57, 89: 58, 90: 59, 91: 60, 92: 61,
    93: 62, 94: 63, 95: 64, 96: 65, 97: 66, 98: 67, 99: 68, 100: 69, 101: 70, 102: 71,
    103: 72, 104: 73, 105: 74, 106: 75, 107: 22, 108: 23, 109: 76, 110: 77, 111: 78, 112: 79,
    113: 7, 114: 25, 115: 15, 116: 80, 117: 13, 118: 25, 119: 24, 120: 22, 121: 22, 122: 81,
    123: 82, 124: 83, 125: 84, 126: 13, 127: 2, 128: 24, 129: 85, 130: 25, 131: 86, 132: 87,
    133: 26, 134: 25, 135: 88, 136: 89, 137: 17, 138: 24, 139: 22, 140: 90, 141: 11, 142: 91,
    143: 23, 144: 4, 145: 8, 146: 18, 147: 26, 148: 16, 149: 23, 150: 22, 151: 23, 152: 24,
    153: 24, 154: 25, 155: 26, 156: 21, 157: 26, 158: 92, 159: 93, 160: 25, 161: 22, 162: 23,
    163: 23, 164: 24, 165: 22, 166: 23, 167: 24, 168: 25, 169: 26, 170: 94, 171: 95,
    900: 1, 901: 2, 902: 3, 903: 4, 904: 5, 905: 6, 906: 1, 907: 4, 908: 5, 909: 6,
    900000: 900000,
}

# Character ID → Character name (from Constants.cs CharacterIdToName)
_CHARACTER_NAMES: dict[int, str] = {
    1: "一歌", 2: "咲希", 3: "穗波", 4: "志步",
    5: "实乃理", 6: "遥", 7: "爱莉", 8: "雫",
    9: "心羽", 10: "杏", 11: "彰人", 12: "冬弥",
    13: "司", 14: "笑梦", 15: "宁宁", 16: "类",
    17: "奏", 18: "真冬", 19: "绘名", 20: "瑞希",
    21: "MIKU", 22: "RIN", 23: "LEN", 24: "LUKA", 25: "MEIKO", 26: "KAITO",
    27: "MIKU_LN", 28: "MIKU_MMJ", 29: "MIKU_VBS", 30: "MIKU_WS", 31: "MIKU_25",
}


def _get_character_id(talk: dict) -> int:
    """Derive character ID from talk data (voices or talkCharacters), replicating Talk.GetCharacterId()."""
    voices: list[dict] = talk.get("voices") or []
    talk_chars: list[dict] = talk.get("talkcharacters") or []

    if not voices and not talk_chars:
        return 0
    if (voices and talk_chars and len(voices) + len(talk_chars) > 1) or len(voices) > 1 or len(talk_chars) > 1:
        return 0

    if talk_chars and len(talk_chars) == 1:
        c2d = talk_chars[0].get("character2did", 0)
        cid = _C2D_ID_TO_CID.get(c2d, 0)
        if 1 <= cid <= 26:
            return cid
    elif voices and len(voices) == 1:
        c2d = voices[0].get("character2did", 0)
        cid = _C2D_ID_TO_CID.get(c2d, 0)
        if 1 <= cid <= 26:
            return cid

    return 0


def get_character_name(character_id: int) -> str | None:
    return _CHARACTER_NAMES.get(character_id)


def parse_game_script(json_str: str) -> list[ScriptSegment]:
    """Parse a GameScript JSON string into an ordered list of ScriptSegment.

    JSON structure (case-insensitive):
    {
        "snippets": [{"action": 1|6, "index": ..., ...}],
        "talkData": [{"body": "...", "windowDisplayName": "...", "whenFinishCloseWindow": 0|1, "talkCharacters": [...], "voices": [...]}],
        "specialEffectData": [{"effectType": 8|18, "stringVal": "...", ...}]
    }
    """
    data = _normalize_keys(json.loads(json_str))
    snippets: list[dict] = data.get("snippets", [])
    talks: list[dict] = data.get("talkdata", [])
    effects: list[dict] = data.get("specialeffectdata", [])

    segments: list[ScriptSegment] = []
    talk_idx = 0
    effect_idx = 0
    shaking = False

    # First pass: determine shake indices
    shake_indices: set[int] = set()
    _talk_idx = 0
    _eff_idx = 0
    for sn in snippets:
        action = sn.get("action", 0)
        if action == 1:
            if shaking:
                shake_indices.add(_talk_idx)
            _talk_idx += 1
        elif action == 6:
            if _eff_idx < len(effects):
                eff = effects[_eff_idx]
                et = eff.get("effecttype", 0)
                if et == 6:
                    shake_indices.add(_talk_idx - 1)
                    if eff.get("duration", 0) > 10:
                        shaking = True
                elif et == 26:
                    shaking = False
            _eff_idx += 1

    # Second pass: build segments (filter action 1 + action 6 types 8/18)
    for sn in snippets:
        action = sn.get("action", 0)
        if action == 1:
            if talk_idx < len(talks):
                talk = talks[talk_idx]
                cid = _get_character_id(talk)
                char_name = get_character_name(cid)
                segments.append(ScriptSegment(
                    event_type="dialog",
                    source_text=talk.get("body", ""),
                    character_original=char_name or talk.get("windowdisplayname", ""),
                    close_window=talk.get("whenfinishclosewindow", 0) == 1,
                ))
            talk_idx += 1
        elif action == 6:
            if effect_idx < len(effects):
                eff = effects[effect_idx]
                et = eff.get("effecttype", 0)
                if et == 8:
                    segments.append(ScriptSegment(
                        event_type="banner",
                        source_text=eff.get("stringval", ""),
                    ))
                elif et == 18:
                    segments.append(ScriptSegment(
                        event_type="marker",
                        source_text=eff.get("stringval", ""),
                    ))
            effect_idx += 1

    return segments


def parse_translation_txt(txt_content: str) -> list[dict]:
    """Parse a translation text file into a list of {character, body} dicts.

    Format:
    - Dialog lines: CharacterName：Body (colon-separated). \\N replaced with newline.
    - Effect lines: raw text.

    Returns list of dicts: {"character": str|None, "body": str}
    """
    lines = [l.strip() for l in txt_content.split("\n") if l.strip()]
    result: list[dict] = []
    for line in lines:
        if "：" in line:
            chara, body = line.split("：", 1)
            body = body.replace("\\N", "\n").replace("…", "...")
            result.append({"character": chara.strip(), "body": body})
        else:
            result.append({"character": None, "body": line})
    return result


def export_translation_txt(segments: list[dict]) -> str:
    """Export segments to translation TXT format.

    Each segment is a dict with keys: event_type, character_original, character_translated, translated_text.
    Format:
    - Dialog: CharacterName：Body (newlines as \\N)
    - Effect: raw body text
    """
    lines: list[str] = []
    for seg in segments:
        et = seg.get("event_type")
        if et == "dialog":
            chara = seg.get("character_translated") or seg.get("character_original", "")
            body = (seg.get("translated_text") or "").replace("\n", "\\N")
            lines.append(f"{chara}：{body}")
        else:
            body = (seg.get("translated_text") or "").replace("\n", "\\N")
            lines.append(body)
    return "\n".join(lines)
