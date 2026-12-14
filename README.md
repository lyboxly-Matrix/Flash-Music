# Flash Music

Windows 本地音乐播放器。打开文件夹就能听，退出后记住歌单和播放位置。支持 CUE 整轨分曲播放和 FLAC 导出。

**[下载 FlashMusic.exe](https://github.com/lyboxly-Matrix/Flash-Music/releases/latest/download/FlashMusic.exe)** · Windows 10 / 11 · [版本记录](https://github.com/lyboxly-Matrix/Flash-Music/releases)

![极光峡湾全窗口截图，右侧为可收起的浮动歌单](preview/aurora.png)

共 **12 款外观**。在「外观」菜单选择原版、极光或星云，选择会自动保存。**Alt + →** 循环切换 11 幅背景，**Ctrl + L** 收起或显示歌单。

## 七款星云

星点位置固定，三层云气以不同速度流动。音乐播放时，云气的明暗和起伏会随频谱变化。「创生之柱」将歌单移到左侧，避开柱顶。「三大星云」收起歌单后可看完整横幅。

| 创生之柱 | 宇宙悬崖 |
| :---: | :---: |
| ![创生之柱](preview/pillars.gif) | ![宇宙悬崖](preview/cliffs.gif) |
| **船帆座遗迹** | **三大星云** |
| ![船帆座遗迹](preview/vela.gif) | ![三大星云](preview/trio.gif) |
| **船底座星云** | **宇宙礁** |
| ![船底座星云](preview/carina.gif) | ![宇宙礁](preview/reef.gif) |

**蜘蛛星云**

![蜘蛛星云](preview/tarantula.gif)

影像来自 NASA、ESA/Webb 和 ESO，云气运动为模拟效果。[影像署名及授权](#星云影像来源)

## 四款极光

极光在星空下缓缓流动，播放时随音乐起伏。打开 **外观 → 极光** 选择风景，在 **外观 → 动效强度** 调节幅度。

| 极光峡湾 | 紫夜雪林 |
| :---: | :---: |
| ![绿色极光掠过峡湾](preview/aurora.gif) | ![紫色光幕映照雪林](preview/forest.gif) |
| **碧潮黑沙** | **绯光冰湖** |
| ![碧色极光在黑沙海岸上空旋转](preview/coast.gif) | ![绯红光幕在冰湖上空起伏](preview/ruby.gif) |

动效可选静态、柔和或强烈，极光和星云均适用。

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

## 星云影像来源

星云以望远镜观测图为固定底图，程序按云气分布叠加三层不同流速的气体，模拟光照与遮光变化。动效是艺术处理，并非真实天文延时摄影。图片经过缩放和窗口裁切。

- [蜘蛛星云](https://science.nasa.gov/asset/webb/tarantula-nebula-nircam-image/) · NASA, ESA, CSA, STScI, Webb ERO Production Team
- [船底座星云](https://science.nasa.gov/asset/hubble/the-carina-nebula-star-birth-in-the-extreme/) · NASA, ESA, N. Smith (UC Berkeley), Hubble Heritage Team (STScI/AURA), CTIO/NOIRLab
- [宇宙礁](https://science.nasa.gov/image-detail/49812591788-5432805837-o/) · NASA, ESA, STScI

- [创生之柱](https://esawebb.org/images/weic2216a/) · NASA, ESA, CSA, STScI; J. DePasquale, A. Koekemoer, A. Pagan (STScI)
- [宇宙悬崖](https://esawebb.org/images/weic2205a/) · NASA, ESA, CSA, and STScI
- [船帆座遗迹](https://www.eso.org/public/images/eso2214a/) · ESO/VPHAS+ team. Acknowledgement: Cambridge Astronomical Survey Unit
- [三大星云](https://www.eso.org/public/images/eso1719a/) · ESO
- [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · 已缩放、裁切并添加模拟云气动效
