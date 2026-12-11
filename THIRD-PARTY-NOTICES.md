# 第三方声明

本技能随包带了三样东西。其余全部 MIT，见 LICENSE。

## scripts/vendor/driver.js、media.mjs、render.mjs —— MIT

版权归 nicobailon，来自 [visual-explainer](https://github.com/nicobailon/visual-explainer) 技能（v0.16.0）。`render.mjs` 有改动：Chromium 探测（`VE_CHROME`、playwright 缓存、系统 Chrome）、`--vertical`、`--cover`、`--cues`、`--clean`、从 `~/.cache/explainer-video` 回落导入 playwright-core，以及版式重叠检查。`driver.js` 和 `media.mjs` 与上游逐字节一致。许可文本：`scripts/vendor/LICENSE`。

## assets/vendor/gsap.min.js —— GreenSock "no charge" 许可

GSAP 3.15.1，版权 2008–2026 GreenSock。2025 年 Webflow 收购 GreenSock 后任何用途免费，含商用；是自定义许可，不是 OSI 许可——不得单独转售，不得用来做竞争的动画工具。作为依赖随包和 `npm install gsap` 是同一种用法。详见 `assets/vendor/GSAP-LICENSE.txt`、https://gsap.com/standard-license。

## assets/bgm/qiufengci.mp3 —— 公有领域

《秋风词》，古琴曲。公有领域；见 `assets/bgm/README.txt`。

## 可选的 Python 依赖（用户自行安装，不随包）

edge-tts（GPL-3.0）、faster-whisper（MIT）、pypinyin（MIT）、numpy（BSD-3）、pyJianYingDraft（MIT，用于剪映草稿导出）。它们作为工具被调用；这里不包含它们的任何代码。

## 借用的思路，致谢

虚拟时钟 deck 来自 visual-explainer（上面已随包）。默认时序和垃圾片特征是 [motionmaxxing](https://github.com/Tejashmakwana/motionmaxxing)（Apache-2.0）的测量结果，用的是数字不是代码。镜头配方的想法和剪映导出跟随 [video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft)（Apache-2.0）。`reference.py` 用 numpy 重新实现了 [rea-video](https://github.com/JuneYaooo/rea-video)（Apache-2.0）的节奏读取。字幕规范跟随 Remotion 的 captions 技能。`@名` 引用、实体去重成别名、共用角色表、分镜快照跟随 [huobao-drama](https://github.com/chatfire-AI/huobao-drama)（CC BY-NC-SA 4.0）的工作流设计——不用它的代码，只借它的思路；批量、图文、情绪配乐、一致性以同样方式跟随 ViMax、waoowaoo、Pixelle-Video、jellyfish。
