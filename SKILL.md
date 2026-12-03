---
name: game-ui-extract
description: Use when the user asks to extract, cut out, slice, or remove the background of existing game UI from a screenshot, approved mockup, or generated interface image, or troubleshoot seams, halos, or blurred outlines after compositing the extracted layers. 游戏 UI 抠图、按钮切图、画风拆件及进游戏后的叠层问题。Not for creating new UI designs.
---

# 游戏 UI 原图提取

用户偏好：以后抠 UI 默认使用本技能。交付物来自指定原图的像素，保留原始像素尺寸、比例、文字、纹理、描边与可提取的阴影。以 rembg-ops 的原像素蒙版方法为基础，专门处理游戏界面切图；来源及差异见 [references/methods.md](references/methods.md)。

## 固定规则

- **禁止重新生成。** 不调用 imagegen、图生图、生成式填充、超分重绘，不用 SVG/CSS 重画、重排文字、复制纹理或补画遮挡部分来冒充提取。赶时间、模型抠坏了、尺寸不合适，都不能改为重生成。用户后续明确要求重设计时才作为独立任务处理。
- 原始 master 为 1:1 像素裁片，默认不缩放、不锐化、不调色、不变形、不裁去透明留边。只修改 alpha 蒙版，RGB 保持原裁片字节一致。已有透明度应保留或相乘，不能强制变不透明。
- 不覆盖源图、已有素材或同名输出；另建版本目录。原图缺失先查用户已有来源；找不到就请求原文件，不用缩略图放大充当原图。
- 半透明光晕混入复杂背景、遮挡部分没有可唯一恢复的数据。保留可见部分，标出限制；不要宣称无损还原，也不要自行制作“演示重建版”。

## 操作

1. 查看指定原图，读取真实像素尺寸；浏览器显示尺寸不是原图尺寸。定位用户要的 UI，记录左上角坐标与 `x,y,w,h`，包含相关描边/阴影的边界。坐标原点是源图左上，裁片范围为 `[x,x+w) × [y,y+h)`。目标不明确才询问；已明确就继续。
2. 选择方法（先读 [references/methods.md](references/methods.md) 的对应部分）：

   | 原图条件 | 方法 |
   |---|---|
   | 已透明或整个矩形就是 UI | `crop`，完整保留原 alpha |
   | 已确认单一平底色，轮廓闭合 | `colorkey`，显式指定底色；仅去除与边界连通的背景 |
   | 复杂背景或多个控件相邻 | 先裁目标，再用 rembg/SAM 或手工选择得到**灰度蒙版**；修正蒙版后用 `mask` 应用回原裁片 |

   细字、浅色装饰和内部孔洞逐项检查；不要给整张游戏图运行一次去背景就视为完成。蒙版错了应修蒙版，不修绘原图。
3. 使用随附脚本输出，依赖通过 uv 隔离运行，无须全局安装：

   ```bash
   uv run --with pillow --with numpy python <skill-dir>/scripts/extract_ui.py /absolute/interface.png --box 100 1500 240 80 --method mask --mask /absolute/button-mask.png --out /absolute/ui-extracted/start-v1
   ```

   `<skill-dir>` 是本 SKILL.md 所在目录。蒙版必须与裁片同尺寸，L/1 模式，白留黑去；尺寸不符不能自动缩放。先准备裁片可用 `--method crop` 输出到另一个新目录。纯色底示例参数：`--method colorkey --background 255 0 255 --tolerance 0`。没有指定背景不可猜测。
4. 检查 `review.png`：原裁片、棋盘格、黑底、白底四列，素材均 1:1。查看原生尺寸、必要的放大细节，以及实际游戏显示尺寸。核对文字、浅色高光、细描边、内部镂空、阴影及边缘残色。
5. 检查 `manifest.json` 中尺寸、坐标、源图指纹、`rgb_changed_pixels=0`；将 `position-overlay.png` 按原位置对齐。`placement-check.png` 只是叠在原截图上的定位检查，会重复合成半透明边缘，**不能证明背景已抠干净**。通过视觉检查后，在 manifest 的 `visual_review` 写入真实结论和发现的问题，不能只凭像素检查标记通过。
6. 当裁片会在游戏里与其他图层组合时，用实际导出的资源复查。先单独看底图，找原控件残影、补图方块和断开的色块边缘，再把裁片放回实际场景。对同一组重叠素材检查静止、运动以及常用和较短的屏幕比例，沿裁片外围和内部拼接线放大看。锁标这类紧挨其他物件的裁片，另看放大后的浅底和深底，确认蒙版没有带入相邻物件。将问题记录到相应素材和状态。
7. 主体单看清楚、叠上半透明前景后才发糊时，在同一画面临时隐藏可疑层，确认是哪层遮住描边。按 [半透明叠层排查](references/methods.md#半透明叠层排查) 局部修正对应的运行贴图蒙版，再复核完整画面。

## 交付与接入

每项包含 `asset.png`、`source-crop.png`、`mask.png`、`manifest.json`、`review.png`、全图尺寸透明定位层及定位检查图。master 尺寸指 UI 原裁片尺寸，不是整张截图尺寸；完整坐标由定位层和 manifest 保留。

导入器需要二次幂尺寸时，保留 master，另输出透明补边副本并记录偏移，不拉伸图案。只有用户明确要求缩放才另建派生版，记录比例；不得替换 master。接入游戏仅在任务要求时做，分别设置图像显示大小与点击范围，依项目规则检查。

交付说明列明各 UI 原始裁片尺寸、提取方式、实际检查结果和未解决部分。不要把“像素未变”说成“分离完全准确”。
