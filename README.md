# 游戏 UI 原图提取 · game-ui-extract

从已认可的游戏界面截图或生成图中，直接提取按钮、图标和其他 UI。提取时保留原始像素尺寸、文字、颜色和细节。裁片有误抠时，从原图和蒙版找回。

## 下载与安装

**[下载完整 Skill ZIP 包](downloads/game-ui-extract.zip?raw=true)**

1. 下载并解压 ZIP，里面附有中文安装说明。
2. 将 `game-ui-extract` 文件夹放入自己的 Codex 技能目录：通常为 `~/.codex/skills/`；如果设置了 `CODEX_HOME`，则使用该目录下的 `skills/`。
3. 最终路径应为 `skills/game-ui-extract/SKILL.md`。已有同名目录请先备份，不直接覆盖。
4. 安装后在下一轮对话调用 `$game-ui-extract`；如果尚未发现技能，开启新对话重试。

也可将解压目录交给 Codex，说：

> 请安装这个 game-ui-extract skill，以后游戏 UI 抠图默认使用它。保留原图尺寸和细节，不要重新生成。

## 使用

提供原始界面图片后说：

> 使用 $game-ui-extract 把开始按钮、金币图标和设置按钮抠出来。保留原始像素尺寸与细节，导出透明 PNG 并回贴核对，不要重新生成。

技能会按原图坐标裁切，只修改透明蒙版，并检查输出 RGB 像素是否与原裁片一致。遇到错误蒙版会修正选择范围，不重绘 UI。

每项输出包括：透明素材 `asset.png`、原裁片、蒙版、坐标与尺寸清单、棋盘格/黑底/白底检查图，以及原位置定位图。

将一张合成图拆成游戏图层时，先补齐移走控件后露出的底图，单独检查缺口、残影和接缝，再在游戏里隐藏或移动前景确认旧位置完整。详见[运行底图补全](references/methods.md#运行底图补全)。

如果 UI 放回游戏后出现接缝、色边或轮廓发糊，请在同一画面临时隐藏可疑的半透明前景，确认问题出在哪一层。定位后可局部调整运行贴图的透明蒙版，再用空置、装填、运动和短屏画面复核。具体步骤见 [半透明叠层排查](references/methods.md#半透明叠层排查)。

## 依赖与检查

脚本使用 Python、Pillow、NumPy，通过 [uv](https://docs.astral.sh/uv/) 在隔离环境中准备依赖：

```bash
uv run --with pillow --with numpy python scripts/test_extract_ui.py
```

目前包含 7 项测试，覆盖尺寸与像素保留、透明度、背景选择、错误输入和不覆盖文件。

纯裁切、已有蒙版和纯色背景处理无需模型。复杂背景可选用 rembg 预测蒙版；首次使用需联网下载相应依赖与模型。ZIP 不包含运行时、依赖或模型权重。

详细操作见 [SKILL.md](SKILL.md)，方法说明见 [references/methods.md](references/methods.md)。

## 限制

遮挡和混合会丢失像素信息。提取时先找同一设计的干净来源，标注仍缺失的细节。底图的补全区域按重建记录。裁片、底图和游戏合成各自需要视觉检查。

## 来源

参考 [rembg-ops](https://github.com/0xDarkMatter/claude-mods/tree/main/skills/rembg-ops) 的原像素蒙版和边界连通去背景思路，针对游戏 UI 添加尺寸坐标记录、像素核对与禁止重生成规则。随附脚本独立实现，没有打包上游代码，无需另装 rembg-ops。
