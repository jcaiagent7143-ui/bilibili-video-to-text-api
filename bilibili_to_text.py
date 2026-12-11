"""B站视频转文字：把 Bilibili 链接变成带时间戳的逐字稿、画面文字和要点，也可以导出 SRT 字幕。
Bilibili video to text: a timed transcript, on-screen text and key points from a link; or an SRT file.

    export LINKDIGEST_API_KEY=ld_live_...
    python bilibili_to_text.py https://www.bilibili.com/video/BV1pGWT6DEg6
    python bilibili_to_text.py --depth transcript https://www.bilibili.com/video/BV1pGWT6DEg6   # 长视频更便宜
    python bilibili_to_text.py --srt https://www.bilibili.com/video/BV1pGWT6DEg6 > video.srt
    python bilibili_to_text.py --markdown https://www.bilibili.com/video/BV1pGWT6DEg6 > video.md

链接可以是 BV 号链接、b23.tv 短链，或 App 里复制的整段分享文字。
"""
import argparse
import os
import sys

import requests

API = "https://linkdigest.dev/api/v1/digest"


def read_link(link, **options):
    """POST 链接；超过约 20 秒没读完会返回 202，再用 poll_url 取结果。"""
    key = os.environ.get("LINKDIGEST_API_KEY")
    if not key:
        sys.exit("先设置 Key：export LINKDIGEST_API_KEY=ld_live_...")
    headers = {"Authorization": f"Bearer {key}"}
    resp = requests.post(API, json={"url": link, **options}, headers=headers, timeout=90)
    while resp.status_code == 202:  # 还在读：等这个任务（每次最多 20 秒）
        job = resp.json()
        poll = job.get("poll_url") or f"{API}/{job['jobId']}"
        resp = requests.get(poll, params={"wait": 20}, headers=headers, timeout=90)
    body = resp.json()
    if resp.status_code != 200:
        # 402 = 积分不够（没有扣费）；422 post_gone = 视频私密、已删除或审核中（没有扣费）
        sys.exit(f"HTTP {resp.status_code} {body.get('error_code') or ''}: {body.get('error')}")
    return body


def clock(seconds):
    return f"{int(seconds) // 60:02d}:{int(seconds) % 60:02d}"


def srt_time(seconds):
    ms = int(round(seconds * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def to_srt(d):
    """每句的结束时间取下一句的开始时间（最后一句取视频时长）。"""
    segs = d["transcript"]
    end_of_video = d.get("duration_seconds") or (segs[-1]["t"] + 5 if segs else 0)
    blocks = []
    for i, seg in enumerate(segs):
        end = segs[i + 1]["t"] if i + 1 < len(segs) else end_of_video
        blocks.append(f"{i + 1}\n{srt_time(seg['t'])} --> {srt_time(end)}\n{seg['text']}\n")
    return "\n".join(blocks)


def main():
    parser = argparse.ArgumentParser(description="B站视频转文字 / Bilibili video to text")
    parser.add_argument("link", help="B站链接、b23.tv 短链或整段分享文字 / a Bilibili link or share text")
    parser.add_argument("--depth", choices=["full", "transcript", "script"], default="full",
                        help="full（默认）/ transcript（长视频：完整逐字稿 + 约每分钟一帧）/ script（只要文案）")
    parser.add_argument("--srt", action="store_true", help="输出 SRT 字幕 / print SRT subtitles")
    parser.add_argument("--markdown", action="store_true", help="输出整篇 Markdown / print the whole read as Markdown")
    parser.add_argument("--max-credits", type=int, help="超过这个积分就拒绝（不扣费）/ refuse a read above this")
    args = parser.parse_args()

    options = {} if args.depth == "full" else {"depth": args.depth}
    if args.max_credits:
        options["max_credits"] = args.max_credits

    d = read_link(args.link, **options)
    if args.srt:
        print(to_srt(d))
        return
    if args.markdown:
        print(d["raw_markdown"])
        return
    print(f"标题 title:   {d['title']}")
    print(f"UP主 author:  {d['author']}   发布 posted: {d.get('posted_at') or '?'}")
    print(f"时长 length:  {d.get('duration_seconds')} s   逐字稿 transcript: {d.get('transcript_source')}")
    print(f"积分 credits: {d['credits']} (cached: {d.get('cached')})")
    print("\n## 逐字稿 transcript")
    for seg in d["transcript"]:
        print(f"[{clock(seg['t'])}] {seg['text']}")
    if d.get("on_screen"):
        print("\n## 画面文字 on-screen text")
        for item in d["on_screen"]:
            print(f"[{clock(item['t'])}] {item['text']}")
    print("\n## 要点 key points")
    for point in d["key_points"]:
        print(f"- {point}")


if __name__ == "__main__":
    main()
