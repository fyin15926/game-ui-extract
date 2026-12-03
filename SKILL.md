---
name: game-ui-extract
description: Use when the user asks to extract, cut out, slice, or remove the background of existing game UI from a screenshot, approved mockup, or generated interface image, or troubleshoot seams, halos, or blurred outlines after compositing the extracted layers. 游戏 UI 抠图、按钮切图、画风拆件、进游戏后的底图缺口、边缘缺损和叠层问题。Not for creating new UI designs.
---

# 游戏 UI 原图提取

版本 v1.0.0

用户偏好：以后抠 UI 默认使用本技能。交付物来自指定原图的像素，保留原始像素尺寸、比例、文字、纹理、描边与可提取的阴影。以 rembg-ops 的原像素蒙版方法为基础，专门处理游戏界面切图；来源及差异见 [references/methods.md](references/methods.md)。

## 固定规则

- **原图提取禁止重新生成。** 使用已有原图像素和蒙版。发现裁片的文字、描边、阴影或主体被误抠除时，先从原裁片修回被删像素，保留设计原有镂空。原图确实被遮挡的主体细节，先找原透明素材、分层文件或同设计的无遮挡图。
- 原始 master 为 1:1 像素裁片，默认不缩放、不锐化、不调色、不变形、不裁去透明留边。只修改 alpha 蒙版，RGB 保持原裁片字节一致。已有透明度应保留或相乘，不能强制变不透明。
- 不覆盖源图、已有素材或同名输出；另建版本目录。原图缺失先查用户已有来源；找不到就请求原文件，不用缩略图放大充当原图。
- **用合成图拆层并接入游戏时，底图必须补齐。** 控件、道具或前景被移走后，在独立的运行底图上填补遮挡区，保留原图与透明裁片。补绘的底图像素按重建记录。单独交付透明裁片时，只检查裁片和蒙版。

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
6. 拆同一张合成图做游戏图层时，按[运行底图补全](references/methods.md#运行底图补全)修复前景移走后留下的区域。先单独打开游戏将使用的底图，隐藏所有拆出的前景，检查旧位置有没有透明缺口、残影、补图方块和断纹。确认底图合格才接入。
7. 用实际导入的资源复核合成画面。检查前景隐藏、移位、运动或变状态后露出的旧位置，比较常用和较短屏幕比例，放大查看边缘。紧贴其他物件的裁片另用浅底和深底检查。叠上半透明前景才发糊时，按[半透明叠层排查](references/methods.md#半透明叠层排查)定位并修正。

## 交付与接入

每项包含 `asset.png`、`source-crop.png`、`mask.png`、`manifest.json`、`review.png`、全图尺寸透明定位层及定位检查图。master 尺寸指 UI 原裁片尺寸，不是整张截图尺寸；完整坐标由定位层和 manifest 保留。

导入器需要二次幂尺寸时，保留 master，另输出透明补边副本并记录偏移，不拉伸图案。只有用户明确要求缩放才另建派生版，记录比例；不得替换 master。接入游戏仅在任务要求时做，分别设置图像显示大小与点击范围，依项目规则检查。

**接入验收**要求裁片无误抠除的缺边，独立底图无可见缺口、残影或接缝，游戏合成复查通过。透明裁片的 `visual_review` 通过只证明裁片已检查。运行素材若仍有上述问题，继续修补和复查。缺少可靠素材、无法补到可用时，将该层标为未通过，保留当前游戏资源并说明缺少什么。

交付说明列明各 UI 原始裁片尺寸、提取方式、实际检查结果和未解决部分。涉及底图时附底图单独检查与游戏合成的对照；记录补全区域及采用的素材来源。
