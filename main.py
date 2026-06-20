from pathlib import Path

from yt_dlp import YoutubeDL


DEFAULT_DOWNLOAD_DIR = Path(__file__).resolve().parent / "downloads"


def _ensure_output_dir(output_path):
    output_dir = Path(output_path).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def _final_path(ydl, info, final_ext=None):
    downloaded_path = Path(ydl.prepare_filename(info)).resolve()
    if final_ext:
        return downloaded_path.with_suffix(f".{final_ext}")
    return downloaded_path


def _pick_resolution(url):
    """Show resolution menu. Returns (format_id, label) or (None,None) for auto."""
    with YoutubeDL({"quiet": True, "noplaylist": True}) as ydl:
        info = ydl.extract_info(url, download=False)

    heights = {}
    for f in info.get("formats", []):
        h = f.get("height")
        if not h or not f.get("vcodec") or f["vcodec"] == "none":
            continue
        if h not in heights:
            heights[h] = f
        else:
            curr = heights[h]
            cur_size = curr.get("filesize") or curr.get("filesize_approx") or 0
            new_size = f.get("filesize") or f.get("filesize_approx") or 0
            if new_size > cur_size:
                heights[h] = f

    sorted_heights = sorted(heights, reverse=True)
    if not sorted_heights:
        return None, None

    print("\nAvailable resolutions:")
    for i, h in enumerate(sorted_heights, 1):
        f = heights[h]
        size = f.get("filesize") or f.get("filesize_approx") or 0
        size_str = f"{size/1024/1024:.0f}MB" if size else "?"
        fps = f.get("fps") or 0
        fps_str = f" @{fps}fps" if fps > 30 else ""
        print(f"  {i}. {h}p{fps_str} - {size_str}")

    auto_idx = len(sorted_heights) + 1
    print(f"  {auto_idx}. Auto (highest available)")

    choice = input(f"\nResolution (1-{auto_idx}, Enter=auto): ").strip()
    if not choice:
        return None, None
    try:
        idx = int(choice) - 1
        if 0 <= idx < len(sorted_heights):
            h = sorted_heights[idx]
            return heights[h]["format_id"] + "+bestaudio/best", f"{h}p"
    except ValueError:
        pass
    return None, None


def download_youtube_mp3(url, output_path="downloads"):
    """
    Downloads the audio from a YouTube video as an MP3 file using yt-dlp.
    """
    try:
        output_dir = _ensure_output_dir(output_path)

        ydl_opts = {
            "format": "bestaudio/best",
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ],
            "outtmpl": str(output_dir / "%(title)s.%(ext)s"),
            "noplaylist": True,
        }

        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            bitrate = info.get("abr") or info.get("tbr", "?")
            final_path = _final_path(ydl, info, final_ext="mp3")

        print(f"✓ MP3: {bitrate}kbps")
        print(f"  Saved: {final_path}")
    except Exception as e:
        print(f"An error occurred: {e}")


def download_youtube_mp4(url, output_path="downloads", format_spec=None):
    """
    Downloads the video from a YouTube link as an MP4 file using yt-dlp.
    """
    try:
        output_dir = _ensure_output_dir(output_path)

        ydl_opts = {
            "format": format_spec or "bestvideo+bestaudio/best",
            # res first, then vp9 (highest bitrate at same res), then fps, then hdr
            "format_sort": ["res", "vcodec:vp9", "fps", "hdr:12"],
            "outtmpl": str(output_dir / "%(title)s.%(ext)s"),
            "merge_output_format": "mp4",
            "remux_video": "mp4",
            "noplaylist": True,
        }

        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            video = info if info.get("requested_formats") is None else info["requested_formats"][0]
            res = video.get("resolution") or f"{video.get('width', '?')}x{video.get('height', '?')}"
            codec = video.get("vcodec", "?")
            fps = video.get("fps", "?")
            final_path = _final_path(ydl, info, final_ext="mp4")

        print(f"✓ MP4: {res} @ {fps}fps [{codec}]")
        print(f"  Saved: {final_path}")
    except Exception as e:
        print(f"An error occurred: {e}")

# General usage
if __name__ == "__main__":
    print("Welcome to the YouTube Downloader!")
    print(f"Downloads folder: {DEFAULT_DOWNLOAD_DIR}")
    filetype = input("Type 'mp3' to download audio or 'mp4' to download video: ").strip().lower()
    if filetype not in ("mp3", "mp4"):
        print("Invalid option. Please type 'mp3' or 'mp4'.")
    else:
        video_url = input("Enter the YouTube video URL: ").strip()
        if filetype == "mp3":
            download_youtube_mp3(video_url, DEFAULT_DOWNLOAD_DIR)
        else:
            fmt, label = _pick_resolution(video_url)
            if label:
                print(f"Downloading {label}...")
            download_youtube_mp4(video_url, DEFAULT_DOWNLOAD_DIR, format_spec=fmt)
