#!/usr/bin/env python3
"""
YouTube動画自動生成ツール
音声ファイルから字幕付きスライドショー動画を自動生成
"""
import argparse
import logging
import sys
from pathlib import Path
from typing import List, Dict, Tuple
import json

from pydub import AudioSegment
from pydub.silence import detect_nonsilent
from openai import OpenAI
from moviepy.editor import (
    AudioFileClip,
    ImageClip,
    TextClip,
    CompositeVideoClip,
    concatenate_videoclips,
)
from PIL import Image, ImageDraw, ImageFont
import requests

import config

# ロギング設定
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class AudioCleaner:
    """音声クリーニングクラス"""

    def __init__(self, audio_path: Path):
        self.audio_path = audio_path
        self.audio = AudioSegment.from_file(str(audio_path))

    def remove_silence(self) -> AudioSegment:
        """無音部分を除去"""
        if not config.AUDIO_CLEANING["remove_silence"]:
            logger.info("無音除去はスキップされました")
            return self.audio

        logger.info("無音部分を検出中...")
        nonsilent_ranges = detect_nonsilent(
            self.audio,
            min_silence_len=config.AUDIO_CLEANING["min_silence_len"],
            silence_thresh=config.AUDIO_CLEANING["silence_thresh"],
        )

        logger.info(f"{len(nonsilent_ranges)}個の非無音区間を検出")

        if not nonsilent_ranges:
            logger.warning("非無音区間が見つかりませんでした")
            return self.audio

        # 非無音部分を結合
        cleaned_audio = AudioSegment.empty()
        for start, end in nonsilent_ranges:
            cleaned_audio += self.audio[start:end]

        logger.info(
            f"無音除去完了: {len(self.audio)}ms → {len(cleaned_audio)}ms"
        )
        return cleaned_audio

    def save(self, output_path: Path, audio: AudioSegment = None):
        """クリーン済み音声を保存"""
        if audio is None:
            audio = self.audio
        audio.export(str(output_path), format="mp3")
        logger.info(f"音声を保存: {output_path}")


class TranscriptionService:
    """音声文字起こしサービス"""

    def __init__(self):
        if not config.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEYが設定されていません")
        self.client = OpenAI(api_key=config.OPENAI_API_KEY)

    def transcribe(self, audio_path: Path) -> Dict:
        """Whisper APIで音声を文字起こし"""
        logger.info(f"音声を文字起こし中: {audio_path}")

        with open(audio_path, "rb") as audio_file:
            response = self.client.audio.transcriptions.create(
                model=config.WHISPER_CONFIG["model"],
                file=audio_file,
                language=config.WHISPER_CONFIG["language"],
                response_format=config.WHISPER_CONFIG["response_format"],
                timestamp_granularities=["word"],
            )

        # レスポンスをdict形式で返す
        if isinstance(response, dict):
            result = response
        else:
            result = json.loads(response.model_dump_json())

        logger.info(f"文字起こし完了: {len(result.get('text', ''))}文字")
        return result

    def remove_fillers(self, transcription: Dict, audio: AudioSegment) -> Tuple[AudioSegment, List[Dict]]:
        """フィラーワードを除去"""
        if not config.AUDIO_CLEANING["remove_fillers"]:
            logger.info("フィラーワード除去はスキップされました")
            return audio, transcription.get("words", [])

        filler_words = config.AUDIO_CLEANING["filler_words"]
        words = transcription.get("words", [])

        if not words:
            logger.warning("ワードレベルのタイムスタンプが取得できませんでした")
            return audio, []

        logger.info(f"フィラーワードを検出中: {', '.join(filler_words)}")

        # フィラーワード以外のセグメントを収集
        kept_segments = []
        removed_count = 0

        for word_info in words:
            word = word_info.get("word", "").strip()
            # フィラーワードでない場合は保持
            if word not in filler_words:
                kept_segments.append(word_info)
            else:
                removed_count += 1

        logger.info(f"フィラーワード除去: {removed_count}個")

        # 音声のカットは複雑なため、ここでは字幕データのみをフィルタリング
        # 実際の音声カットが必要な場合は、より高度な処理が必要
        return audio, kept_segments


class ImageGenerator:
    """AI画像生成サービス"""

    def __init__(self):
        if not config.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEYが設定されていません")
        self.client = OpenAI(api_key=config.OPENAI_API_KEY)

    def generate_images_from_transcript(
        self, text: str, num_images: int = 3
    ) -> List[Path]:
        """文字起こしテキストから画像を生成"""
        logger.info(f"{num_images}枚の画像を生成中...")

        # テキストを分割してプロンプトを生成
        prompts = self._create_prompts(text, num_images)
        images = []

        for i, prompt in enumerate(prompts, 1):
            logger.info(f"画像 {i}/{num_images} を生成中...")
            image_path = self._generate_single_image(prompt, i)
            images.append(image_path)

        logger.info(f"全ての画像生成が完了: {len(images)}枚")
        return images

    def _create_prompts(self, text: str, num_images: int) -> List[str]:
        """テキストから画像生成プロンプトを作成"""
        # シンプルな実装: テキスト全体をもとに複数の視覚的プロンプトを生成
        # より高度な実装では、LLMを使ってテキストを分析し最適なプロンプトを生成

        base_prompt = f"A beautiful, professional illustration representing: {text[:500]}"

        prompts = [
            f"{base_prompt}, style: modern and clean",
            f"{base_prompt}, style: abstract and artistic",
            f"{base_prompt}, style: minimalist and elegant",
        ]

        return prompts[:num_images]

    def _generate_single_image(self, prompt: str, index: int) -> Path:
        """DALL-Eで1枚の画像を生成"""
        try:
            response = self.client.images.generate(
                model=config.IMAGE_GENERATION["dalle_model"],
                prompt=prompt,
                size=config.IMAGE_GENERATION["dalle_size"],
                quality=config.IMAGE_GENERATION["dalle_quality"],
                n=1,
            )

            image_url = response.data[0].url

            # 画像をダウンロード
            image_path = config.TEMP_DIR / f"generated_image_{index}.png"
            self._download_image(image_url, image_path)

            return image_path

        except Exception as e:
            logger.error(f"画像生成エラー: {e}")
            # フォールバック: 単色画像を生成
            return self._create_fallback_image(index)

    def _download_image(self, url: str, output_path: Path):
        """URLから画像をダウンロード"""
        response = requests.get(url)
        response.raise_for_status()

        with open(output_path, "wb") as f:
            f.write(response.content)

        logger.info(f"画像を保存: {output_path}")

    def _create_fallback_image(self, index: int) -> Path:
        """フォールバック用の単色画像を生成"""
        width = config.VIDEO_CONFIG["width"]
        height = config.VIDEO_CONFIG["height"]

        # グラデーション画像を作成
        image = Image.new("RGB", (width, height), color=(50, 50, 100))

        image_path = config.TEMP_DIR / f"fallback_image_{index}.png"
        image.save(image_path)

        logger.info(f"フォールバック画像を作成: {image_path}")
        return image_path


class VideoGenerator:
    """動画生成クラス"""

    def __init__(self):
        self.width = config.VIDEO_CONFIG["width"]
        self.height = config.VIDEO_CONFIG["height"]
        self.fps = config.VIDEO_CONFIG["fps"]

    def create_slideshow(
        self,
        audio_path: Path,
        images: List[Path],
        subtitles: List[Dict],
        output_path: Path,
    ):
        """スライドショー動画を作成"""
        logger.info("動画を生成中...")

        # 音声クリップを読み込み
        audio_clip = AudioFileClip(str(audio_path))
        total_duration = audio_clip.duration

        # 画像ごとの表示時間を計算
        slide_duration = total_duration / len(images)
        logger.info(f"スライドあたりの表示時間: {slide_duration:.2f}秒")

        # 各画像からビデオクリップを作成
        video_clips = []
        for i, image_path in enumerate(images):
            start_time = i * slide_duration

            # 画像クリップを作成
            image_clip = (
                ImageClip(str(image_path))
                .set_duration(slide_duration)
                .set_start(start_time)
                .resize(height=self.height)  # 高さを合わせる
                .set_position("center")
            )

            video_clips.append(image_clip)

        # 全画像を結合
        video = concatenate_videoclips(video_clips, method="compose")

        # 字幕を追加
        if subtitles:
            video = self._add_subtitles(video, subtitles, total_duration)

        # 音声を追加
        video = video.set_audio(audio_clip)

        # 動画を出力
        logger.info(f"動画を書き出し中: {output_path}")
        video.write_videofile(
            str(output_path),
            fps=self.fps,
            codec="libx264",
            audio_codec="aac",
            temp_audiofile=str(config.TEMP_DIR / "temp-audio.m4a"),
            remove_temp=True,
        )

        logger.info(f"動画生成完了: {output_path}")

    def _add_subtitles(
        self, video: CompositeVideoClip, words: List[Dict], total_duration: float
    ) -> CompositeVideoClip:
        """字幕を動画に追加"""
        logger.info(f"{len(words)}個の字幕を追加中...")

        # 字幕を時間ごとにグループ化（1秒ごとなど）
        subtitle_clips = []

        # シンプルな実装: 全テキストを1つの字幕として表示
        if words:
            full_text = " ".join([w.get("word", "") for w in words])

            txt_clip = (
                TextClip(
                    full_text,
                    fontsize=config.SUBTITLE_CONFIG["font_size"],
                    color=config.SUBTITLE_CONFIG["color"],
                    bg_color=config.SUBTITLE_CONFIG["bg_color"],
                    method="caption",
                    size=(self.width - 200, None),
                )
                .set_position(("center", self.height - 150))
                .set_duration(total_duration)
            )

            subtitle_clips.append(txt_clip)

        if subtitle_clips:
            return CompositeVideoClip([video] + subtitle_clips)

        return video


def main():
    """メイン処理"""
    parser = argparse.ArgumentParser(
        description="音声ファイルからYouTube動画を自動生成"
    )
    parser.add_argument(
        "audio_file",
        type=Path,
        help="入力音声ファイルのパス",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="出力動画ファイルのパス（省略時は自動生成）",
    )
    parser.add_argument(
        "-n",
        "--num-images",
        type=int,
        default=3,
        help="生成する画像の枚数（デフォルト: 3）",
    )

    args = parser.parse_args()

    # 入力ファイルの確認
    if not args.audio_file.exists():
        logger.error(f"音声ファイルが見つかりません: {args.audio_file}")
        sys.exit(1)

    # 出力パスの設定
    if args.output:
        output_path = args.output
    else:
        output_path = config.OUTPUT_DIR / f"{args.audio_file.stem}_video.mp4"

    try:
        # ステップ1: 音声クリーニング
        logger.info("=" * 50)
        logger.info("ステップ1: 音声クリーニング")
        logger.info("=" * 50)

        cleaner = AudioCleaner(args.audio_file)
        cleaned_audio = cleaner.remove_silence()
        cleaned_audio_path = config.TEMP_DIR / "cleaned_audio.mp3"
        cleaner.save(cleaned_audio_path, cleaned_audio)

        # ステップ2: 音声文字起こし
        logger.info("=" * 50)
        logger.info("ステップ2: 音声文字起こし")
        logger.info("=" * 50)

        transcription_service = TranscriptionService()
        transcription = transcription_service.transcribe(cleaned_audio_path)

        # フィラーワード除去
        cleaned_audio, filtered_words = transcription_service.remove_fillers(
            transcription, cleaned_audio
        )

        # ステップ3: 画像生成
        logger.info("=" * 50)
        logger.info("ステップ3: AI画像生成")
        logger.info("=" * 50)

        image_generator = ImageGenerator()
        images = image_generator.generate_images_from_transcript(
            transcription.get("text", ""), num_images=args.num_images
        )

        # ステップ4: 動画生成
        logger.info("=" * 50)
        logger.info("ステップ4: 動画生成")
        logger.info("=" * 50)

        video_generator = VideoGenerator()
        video_generator.create_slideshow(
            cleaned_audio_path, images, filtered_words, output_path
        )

        logger.info("=" * 50)
        logger.info(f"✓ 全ての処理が完了しました!")
        logger.info(f"✓ 出力動画: {output_path}")
        logger.info("=" * 50)

    except Exception as e:
        logger.error(f"エラーが発生しました: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
