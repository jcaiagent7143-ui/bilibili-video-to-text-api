# B站视频转文字 API：用 Python 把 Bilibili 链接变成逐字稿和 SRT 字幕

> **披露：** 本示例调用的是我们自己做的付费 API [LinkDigest](https://linkdigest.dev/app/keys?ref=gh-bilibili-video-to-text-api)。新账号送 5 积分；下面的示例视频已经被读过（有缓存），照原样运行花 0 积分。

**解决的问题：** 很多 B站视频没有字幕，有字幕的也不方便用代码拿；这个脚本把视频链接发给 API，拿回带时间戳的逐字稿、画面文字和要点，也能直接导出 SRT 字幕文件。

[English below](#english)

## 步骤

1. 创建 Key：打开上面披露里的链接，登录后点 **Create an API key**。
2. 安装依赖，把 Key 放进环境变量（代码只从环境变量读 Key，不要写进代码里）：

   ```bash
   pip install requests
   export LINKDIGEST_API_KEY=ld_live_...
   ```

3. 读示例视频：

   ```bash
   python bilibili_to_text.py https://www.bilibili.com/video/BV1pGWT6DEg6
   ```

2026-12-11 实测输出（0.7 秒，已缓存，0 积分；有删减）：

```text
标题 title:   1.1什么是地理空间智能GeoAI
UP主 author:  时空数据小旭老师   发布 posted: 2026-11-10
时长 length:  316 s   逐字稿 transcript: asr
积分 credits: 0 (cached: True)

## 逐字稿 transcript
[00:00] 这一集只讲一件事,什么是地理空间智能,它又能帮我们解决什么问题,我们用一场暴雨来把它讲清楚。
[00:07] 想象一座城市,傍晚的天气预报说今晚会有一场特大暴雨,城市中间还穿过一条河。
[00:13] 市里的人最关心三件事,现在哪里已经淹了,接下来还会淹哪里,大家又应该怎么办?
...
[05:11] 然后生成没见过的情景来演练,最后给出该怎么办的决策。

## 画面文字 on-screen text
[00:00] 时空数据小仙老师
[00:07] 01 一场暴雨 / ① 暴雨来的太突然 ② 三个问题 ③ 同样水量
...

## 要点 key points
- 地理空间智能（GeoAI）是地理信息系统（GIS）与人工智能（AI）的结合。
- GIS负责将地理世界数字化，通过分层存储地图数据并记录对象的位置和属性。
...
```

完整输出：56 句逐字稿、12 条画面文字、10 条要点。注意画面文字把片头的「小旭」读成了「小仙」：OCR 会认错字，引用前请对照原视频。

## 导出 SRT 字幕

```bash
python bilibili_to_text.py --srt https://www.bilibili.com/video/BV1pGWT6DEg6 > video.srt
```

实测 `video.srt` 共 56 条：

```text
1
00:00:00,000 --> 00:00:07,600
这一集只讲一件事,什么是地理空间智能,它又能帮我们解决什么问题,我们用一场暴雨来把它讲清楚。

2
00:00:07,600 --> 00:00:13,700
想象一座城市,傍晚的天气预报说今晚会有一场特大暴雨,城市中间还穿过一条河。
```

每句的结束时间是下一句的开始时间（最后一句到视频结尾）；API 给的开始时间有些是按句子在识别片段里的位置估算的（`approx: true`），所以字幕时间是近似的。

## 长视频（网课、讲座）更便宜的读法

```bash
python bilibili_to_text.py --depth transcript https://www.bilibili.com/video/BV1pGWT6DEg6
python bilibili_to_text.py --depth script https://www.bilibili.com/video/BV1pGWT6DEg6
```

- `transcript`：完整逐字稿 + 大约每分钟一帧画面。
- `script`：只要文案（语音），不看画面。
- 示例视频已经完整读过，所以这两条命令实测也直接返回那次完整读取，0 积分。

## 输出 Markdown，直接给大模型

```bash
python bilibili_to_text.py --markdown https://www.bilibili.com/video/BV1pGWT6DEg6 > video.md
```

`video.md`（实测 5,161 字符）依次是标题和来源、要点（每条附原文引用）、逐字稿、画面文字、图片、读取范围说明：

```text
## Coverage

- **Speech transcribed:** 5:16 of 5:16 (ASR)
- **Longest stretch between sampled frames:** 221.2 s
- **Images:** 1 of 1 read
- **Key points with a quote found in the post:** 7 of 10 (not 2, 6, 9)
- **Not captured:** comments not read
```

## 用 curl

```bash
curl -s https://linkdigest.dev/api/v1/digest \
  -H "Authorization: Bearer $LINKDIGEST_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.bilibili.com/video/BV1pGWT6DEg6", "depth": "transcript"}'
```

返回 JSON：`title`、`author`、`transcript`（`[{t, text}]`）、`on_screen`、`key_points`、`raw_markdown`、`credits`、`cached`。读得久的先返回 `202` 和 `poll_url`，脚本会带 `wait=20` 去取，直到读完（新视频一般要一两分钟）。

## 价格

| 读法 | 价格 | 示例视频（5:16）没缓存时 |
|---|---|---|
| 默认 `full`（语音 + 画面 + 画面文字） | 1 积分 + 每开始 1 分钟 1 积分 | 7 积分 |
| `--depth transcript` | 1 积分 + 每开始 2 分钟 1 积分 | 4 积分 |
| `--depth script`（只要文案） | 每开始 2 分钟 1 积分 | 3 积分 |
| 别人已经读过的链接 | 0 | 0 |

免费的 5 积分：用 `--depth transcript` 大约能读一条 8 分钟的视频。`--max-credits N`：超过 N 积分就直接拒绝，不读也不扣费。

## 限制

- 不读评论和弹幕。
- 私密、已删除或还在审核中的视频会说明原因，不扣费。
- 不是每次都能读成功：2026-12-11 的 30 天统计里，B站 53 次读取有 84.9% 完整返回（抖音 99.7%）。读失败不扣费。
- 视频本身有 CC 字幕的话，也可以从 B站播放器接口自己取（AI 字幕一般要登录 Cookie）；这个 API 是直接识别语音，没有字幕的视频也能读。
- 想在 Claude Code / Cursor 里直接读 B站链接：同一个 API 也是 MCP 服务器，见 [linkdigest-mcp](https://github.com/jcaiagent7143-ui/linkdigest-mcp)。

完整 API 文档：[中文文档](https://linkdigest.dev/zh/docs?ref=gh-bilibili-video-to-text-api)。

---

## English

**Disclosure:** this example calls LinkDigest, a paid API that we make. A new account gets 5 free credits. The sample video has been read before, so running the commands exactly as written costs 0 credits.

**The problem:** many Bilibili videos have no subtitles, and the ones that do are awkward to fetch from code. This script sends a video link (BV link, `b23.tv` short link or share text) to an API and prints a timed transcript, the on-screen text and key points, or writes an SRT subtitle file.

1. Make a key: open the link in the disclosure at the top, sign in, press **Create an API key**.
2. `pip install requests` and `export LINKDIGEST_API_KEY=ld_live_...` (the script reads the key from the environment).
3. `python bilibili_to_text.py https://www.bilibili.com/video/BV1pGWT6DEg6`

Measured 2026-12-11 (output above): 0.7 s, cached, 0 credits; 56 transcript lines, 12 on-screen entries, 10 key points. The on-screen OCR misread the creator's name 小旭 as 小仙, so check quotes against the video.

- Subtitles: `--srt > video.srt` (56 cues; each cue ends where the next begins, so times are approximate).
- Long lectures: `--depth transcript` (whole transcript + about a frame a minute) or `--depth script` (speech only).
- Price: full = 1 credit + 1 per started minute; transcript = 1 + 1 per started 2 minutes; script = 1 per started 2 minutes; a link anyone has read before is free. This 5:16 sample would be 7 / 4 / 3 credits uncached. `--max-credits N` refuses a dearer read before reading, without charging.
- Reliability, 30 days to 2026-12-11: 84.9% of 53 Bilibili reads came back whole; failed reads are not charged. Comments and danmaku are not read.
- Claude Code / Cursor: the same API is an MCP server, [linkdigest-mcp](https://github.com/jcaiagent7143-ui/linkdigest-mcp).

## License

MIT
