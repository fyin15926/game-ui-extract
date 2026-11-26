# 方法、来源与限制

## 来源

参考：[0xDarkMatter/claude-mods — rembg-ops](https://github.com/0xDarkMatter/claude-mods/tree/main/skills/rembg-ops)，2026-11-26 查阅。

本技能沿用它的原像素 alpha 蒙版、边界连通去底色、检查图思路；随附脚本独立实现，没有打包上游代码。没有沿用上游去阴影、alpha 二值化、强制主体不透明、用 CSS 重做阴影等选项，因为这里需要保留游戏原 UI。无需另外安装 rembg-ops。

## 原尺寸裁切与纯色背景

`crop` 保留完整矩形及原透明度，不代表已经去除背景。先检查原图，再选方法。`colorkey` 只适用于已确认的平底色；容差从 0 开始，根据实图增加，过大会吃掉相邻浅色描边。边界连通算法会保留封闭内部的同色区域：其中有可能是应保留的白字，也可能是真孔洞，必须根据图形语义修蒙版。

抗锯齿边缘已经与底色混合时，保持 RGB 的方案可能残留底色。不能静默去色边而宣称像素无损；报告限制，优先寻找原透明素材/分层文件。若用户明确授权颜色去污染，另建标明修复的派生版，保留原 master。

## 复杂背景：模型只预测蒙版

rembg 可作为可选蒙版引擎，不是精确 UI 分割保证。先裁出单个目标，避免模型把按钮上的图案当主体而删掉按钮本身。卡通素材可试 `isnet-anime`；其他素材可试 `birefnet-general`。按实图选择，不宣布某模型对所有 UI 最好。

使用独立环境生成候选灰度蒙版（首次使用会下载模型；不需要为简单裁切预下载）：

```bash
uv run --python 3.12 --with 'rembg[cpu,cli]' --with 'numba>=0.59.1' rembg i -m isnet-anime -om /absolute/source-crop.png /absolute/candidate-mask.png
```

若模型内部工作分辨率导致细字/细边丢失，改用原分辨率手工或几何蒙版修正。只允许编辑蒙版，保持主体 RGB 原样；几何选择是勾选原像素，不是重绘 UI。已有 rembg 输出的透明 PNG 只能提取其 alpha 作为候选蒙版，不直接拿生成/处理后的 RGB 替代源图。

检查 candidate-mask 的实际模式和尺寸；必要时明确提取灰度/alpha 通道到 L 模式，不自动 resize。先视觉检查，再交给 `extract_ui.py --method mask`。

## 无法原样提取时

被遮挡的按钮角、透过半透明 UI 看到的纹理和已经损失的小字，不存在通用无损恢复。查找同一设计的原素材或分层来源；仍找不到则完成可提取部分并明确剩余问题。不要因“今天要演示”而生成补角/重做文字，不把缩略图当原尺寸素材。

## 运行检查

```bash
uv run --with pillow --with numpy python <skill-dir>/scripts/test_extract_ui.py
```

自动检查保证裁片尺寸、RGB 不变、原 alpha 相乘、边界去色逻辑、错误输入拒绝和不覆盖输出。它不评价真实 UI 的蒙版质量；每张真实素材仍需视觉检查。
