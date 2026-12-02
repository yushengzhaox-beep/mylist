# 直播源订阅

个人自用 IPTV 播放列表，定期从自有订阅源清洗生成。

## 订阅地址

```
https://raw.githubusercontent.com/yushengzhaox-beep/mylist/main/live.m3u
```

国内网络拉 raw.githubusercontent 常常很慢或超时，用下面任一加速地址替换：

```
https://cdn.jsdelivr.net/gh/yushengzhaox-beep/mylist@main/live.m3u
https://ghfast.top/https://raw.githubusercontent.com/yushengzhaox-beep/mylist/main/live.m3u
https://gh-proxy.com/https://raw.githubusercontent.com/yushengzhaox-beep/mylist/main/live.m3u
```

## 播放器配置

**TiviMate**（Android TV）
设置 → 播放列表 → 添加播放列表 → M3U 播放列表 → 填入订阅地址
建好后进播放列表设置，把「自动更新」设为每天或每 6 小时。

**OTT Navigator**
添加供应商 → 网络播放列表 → 填地址 → 列表设置里开自动更新。

**PotPlayer / VLC**（电脑，不支持自动更新）
直接把地址粘进「打开 URL」，每次要手动重开。

## 更新方法

改 `live.m3u` 后推送到 main 分支即可，播放器到点会自动拉新版本。

想重新从源头生成（推荐），双击 `update.bat`：
下载 → 结构解析 → 可用性探测 → 解码验证 → 生成 live.m3u → 推送。

首次使用需要在本目录放一个 `.source.txt`，内容是你的直播源地址（一行，不要提交到仓库）。

## 说明

- 频道数随源的有效性浮动，生成时只保留 ffprobe 能真解出画面的地址
- 每个频道只保留响应最快的一条，不带备用
- 播放列表本身不含任何音视频内容，仅整理公开可访问的链接
- CDN 缓存通常 5–30 分钟，推送后不会立刻生效
