# live

个人播放列表，定期由脚本生成。

## 订阅地址

**主用（国内可直连，更新即时生效）**

```
https://gh-proxy.com/https://raw.githubusercontent.com/yushengzhaox-beep/mylist/main/live.m3u
```

**备用（jsDelivr / Fastly 节点）**

```
https://fastly.jsdelivr.net/gh/yushengzhaox-beep/mylist@main/live.m3u
```

**原始地址（需代理，国内直连会被重置）**

```
https://raw.githubusercontent.com/yushengzhaox-beep/mylist/main/live.m3u
```

> `cdn.jsdelivr.net` 在国内多数网络下 DNS 被污染，用不了，必须写 `fastly.jsdelivr.net`。

## 播放器配置

**TiviMate**（Android TV）
设置 → 播放列表 → 添加播放列表 → M3U 播放列表 → 粘贴订阅地址
建好后进该播放列表的设置页，把自动更新改成每 6 小时或每天。

**OTT Navigator**
添加供应商 → 网络播放列表 → 填地址 → 列表设置里开自动更新。

**PotPlayer / VLC**（电脑，不支持自动更新）
粘贴地址后每次手动重开。

## 更新

改完 `live.m3u` 推到 main 即可。用 gh-proxy 链接的播放器会在下次自动更新时立刻拿到新版；用 jsDelivr 的要等 CDN 缓存过期（通常十几分钟）。

想从源头重新生成，双击 `update.bat`：

```
下载源 → 结构解析 → HTTP 探测 → ffprobe 解码验证 → 生成 live.m3u → 推送
```

首次使用需在本目录放 `.source.txt`，写入直播源地址（一行）。该文件已在 `.gitignore` 中，不会被提交。

## 说明

- 只保留 ffprobe 能真解出画面的地址，每个频道取响应最快的一条，不带备用
- 频道数随源有效性浮动
- 本仓库不含任何音视频内容，仅整理公开可访问的链接
