"""歯磨き動画のAI解析テスト — Gemini APIで温度感を確認する"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

# .envからAPIキーを読み込み
ENV_PATH = Path(__file__).parent.parent / "プロトタイプv2" / ".env"
load_dotenv(ENV_PATH)

API_KEY = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    raise RuntimeError("GOOGLE_API_KEY or GEMINI_API_KEY not found in .env")

client = genai.Client(api_key=API_KEY)
MODEL = "gemini-2.5-flash"

OUTPUT_DIR = Path(os.environ.get("TEMP", "C:/tmp")) / "video_test_output"
VIDEO_DIR = Path(os.environ.get("TEMP", "C:/tmp")) / "video_test_videos"
OUTPUT_DIR.mkdir(exist_ok=True)
VIDEO_DIR.mkdir(exist_ok=True)

PROMPT = """あなたは消費者の歯磨き行動を分析するAIアナリストです。
この動画を観察し、以下の項目を構造化して抽出してください。

## 抽出項目

### 1. 基本情報
- 動画の長さ（推定）
- 撮影環境（洗面台、鏡前、等）
- 撮影アングル（正面、側面、鏡越し、等）

### 2. 使用アイテム
- 歯ブラシの種類（手動/電動）
- 歯磨き粉の使用有無
- その他のアイテム（コップ、フロス等）

### 3. 歯磨き行動の時系列
動画の中で観察できる行動を時系列で記述してください。
各ステップについて以下を記載：
- タイムスタンプ（おおよそ）
- 行動の内容
- 磨いている部位（前歯/奥歯/裏側/歯茎付近/舌 等）
- ブラシの動かし方（横磨き/縦磨き/回転/バス法風 等）

### 4. 特徴・気づき
- 磨く順序のパターン
- 各部位の滞在時間の偏り
- 力の入れ方の特徴
- 「ながら磨き」の有無
- 磨き飛ばしがありそうな部位
- その他、気になる行動特徴

### 5. 行動タイプの仮分類
この人の歯磨き行動を一言で表すとどんなタイプか？
（例：「前歯重点型」「まんべんなく型」「時短型」「丁寧型」等）

## 出力形式
JSON形式で出力してください。
"""


def download_video(url: str, filename: str) -> Path:
    """yt-dlpでYouTube動画をダウンロード"""
    output_path = VIDEO_DIR / filename
    if output_path.exists():
        print(f"  [skip] {filename} already exists")
        return output_path

    print(f"  Downloading {url} -> {filename}")
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--no-check-certificates",
        "-f", "mp4[height<=720]/best[height<=720]",
        "-o", str(output_path),
        "--no-playlist",
        url,
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    print(f"  [done] {output_path.name} ({output_path.stat().st_size / 1024 / 1024:.1f} MB)")
    return output_path


def analyze_video(video_path: Path) -> dict:
    """Gemini APIに動画を送って解析"""
    print(f"  Uploading {video_path.name} to Gemini...")
    video_file = client.files.upload(file=video_path)

    # 処理完了を待つ
    while video_file.state.name == "PROCESSING":
        print("  [waiting] Video still processing...")
        time.sleep(5)
        video_file = client.files.get(name=video_file.name)

    if video_file.state.name == "FAILED":
        raise RuntimeError(f"Video processing failed: {video_file.state}")

    print(f"  Analyzing with {MODEL}...")
    response = client.models.generate_content(
        model=MODEL,
        contents=[
            types.Content(
                role="user",
                parts=[
                    types.Part.from_uri(
                        file_uri=video_file.uri,
                        mime_type=video_file.mime_type,
                    ),
                    types.Part.from_text(text=PROMPT),
                ],
            )
        ],
        config=types.GenerateContentConfig(
            temperature=0.2,
            max_output_tokens=8192,
        ),
    )

    return {
        "video": video_path.name,
        "model": MODEL,
        "raw_response": response.text,
        "usage": {
            "prompt_tokens": response.usage_metadata.prompt_token_count,
            "output_tokens": response.usage_metadata.candidates_token_count,
            "total_tokens": response.usage_metadata.total_token_count,
        },
    }


def main():
    videos = [
        ("https://www.youtube.com/shorts/G65_QVwXquY", "toothbrush_01.mp4"),
        ("https://www.youtube.com/watch?v=r_JR86pTumM", "toothbrush_02.mp4"),
    ]

    print("=" * 60)
    print("歯磨き動画 AI解析テスト（Gemini API）")
    print("=" * 60)

    results = []
    for url, filename in videos:
        print(f"\n--- {filename} ---")
        try:
            video_path = download_video(url, filename)
            result = analyze_video(video_path)
            results.append(result)

            # 個別結果を保存
            out_file = OUTPUT_DIR / f"{video_path.stem}_analysis.json"
            with open(out_file, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            print(f"  [saved] {out_file.name}")

            # レスポンスのプレビュー
            print(f"\n  --- Response Preview (first 500 chars) ---")
            print(f"  {result['raw_response'][:500]}")
            print(f"  --- Tokens: {result['usage']} ---")

        except Exception as e:
            print(f"  [ERROR] {e}")
            results.append({"video": filename, "error": str(e)})

    # 全結果まとめ
    summary_file = OUTPUT_DIR / "test_summary.json"
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n\n[Summary saved] {summary_file}")


if __name__ == "__main__":
    main()
