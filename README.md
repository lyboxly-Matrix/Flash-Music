# Flash Music

Windows 本地音乐播放器。打开文件夹就能听，退出后记住歌单和播放位置。支持 CUE 整轨分曲播放和 FLAC 导出。

**[下载 FlashMusic.exe](https://github.com/lyboxly-Matrix/Flash-Music/releases/latest/download/FlashMusic.exe)** · Windows 10 / 11 · [版本记录](https://github.com/lyboxly-Matrix/Flash-Music/releases)

![极光峡湾全窗口截图，右侧为可收起的浮动歌单](preview/aurora.png)

## 四款极光

极光在星空下缓缓流动，播放时随音乐起伏。打开 **外观 → 极光** 选择风景，在 **外观 → 动效强度** 调节幅度。

| 极光峡湾 | 紫夜雪林 |
| :---: | :---: |
| ![绿色极光掠过峡湾](preview/aurora.gif) | ![紫色光幕映照雪林](preview/forest.gif) |
| **碧潮黑沙** | **绯光冰湖** |
| ![碧色极光在黑沙海岸上空旋转](preview/coast.gif) | ![绯红光幕在冰湖上空起伏](preview/ruby.gif) |

按 **Alt + →** 切换下一幅极光，按 **Ctrl + L** 隐藏或显示浮动歌单。

## 原版

选择 **外观 → 原版**，左侧固定显示歌单，右侧展示流体动效。[查看高清截图](preview/original.png)

![原版流体动效](preview/original.gif)

以上预览使用示例曲目，GIF 展示待机动效。

## 播放与导出

- **播放专辑**　打开音乐文件夹。有配套 CUE 文件时，可直接逐曲播放整轨专辑。
- **导出曲目**　右键选择「导出为 FLAC（无损）」，支持 Ctrl 或 Shift 多选。无损来源导出为 FLAC，有损来源按原格式复制。导出需安装 [FFmpeg](https://ffmpeg.org/download.html) 并加入 PATH。

<details>
<summary>源码运行与打包</summary>

使用 Windows、Python 3.11 和 PySide6，播放格式取决于系统的 Media Foundation 编解码器。在项目根目录运行以下命令。

```powershell
python -m pip install -r requirements.txt
python 源代码\main.py
```

运行 [build.bat](build.bat) 打包 EXE。配置保存在 `%LOCALAPPDATA%\FlashMusic\config.json`，可通过 `FLASHMUSIC_CONFIG_DIR` 指定独立目录。音乐文件仅在本机读取。

</details>
