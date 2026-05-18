# 動画AI解析 技術検証（歯磨き行動）

花王×ハミガキ案件に向けた、Gemini APIによる動画解析の技術検証。

## 検証概要

- **モデル**: Gemini 2.5 Flash
- **方式**: 動画ファイルをGemini Files APIに直接アップロード → 解析
- **対象**: 歯磨き動画 3本（YouTube教材2本 + リアル消費者セルフ撮影1本）

## 検証レベルと結果

| レベル | 内容 | YouTube教材 | リアル自撮り | 判定 |
|--------|------|-------------|-------------|------|
| Lv1 | 物体認識（歯ブラシ種類、歯磨き粉、環境） | ✅ | ✅ | 問題なし |
| Lv2 | 行動認識（タイムスタンプ付き時系列） | ✅ 8-9ステップ | ✅ 14ステップ | 問題なし |
| Lv3 | 詳細行動（部位・動かし方・力加減） | ✅ | ✅ | 十分な精度 |

## コスト感

- 1動画あたり約16,000〜22,500トークン
- Gemini 2.5 Flash で **1動画あたり数円**
- n=300でも数千円レベル

## ファイル構成

```
video_test/
├── test_video_analysis.py   # メインの検証スクリプト
├── results/                 # 解析結果JSON
│   ├── toothbrush_01_analysis.json
│   ├── toothbrush_02_analysis.json
│   └── ryoki_toothbrush_analysis.json
├── .gitignore
└── README.md
```

## 実行方法

```bash
pip install google-genai python-dotenv yt-dlp
# .env に GOOGLE_API_KEY を設定
python test_video_analysis.py
```

## 結論

Gemini 2.5 Flash は、リアルな消費者セルフ撮影動画でも Lv3（部位・動かし方・力加減）レベルまで認識可能。花王への提案として「AI動画解析は技術的に実現可能」と言える結果。
