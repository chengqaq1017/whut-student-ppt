# WHUT Student PPT Skill

用于生成武汉理工大学学生项目汇报、课程展示和研究分享 PPT 的 Codex skill。

它会约束演示文稿采用中文、蓝白视觉系统和“总—分—总”叙事，并要求每页使用仓库内置的武汉理工大学校徽校名横版标识。生成完成后，还会执行结构检查和逐页视觉复核。

## 安装

### 方法一：让 Codex 安装（推荐）

在 Codex 中发送：

```text
请使用 $skill-installer 从 https://github.com/chengqaq1017/whut-student-ppt 安装这个 skill。
```

安装完成后，在下一条消息或新任务中即可调用 `$whut-student-ppt`。

### 方法二：手动安装

Windows PowerShell：

```powershell
$skillsDir = if ($env:CODEX_HOME) {
    Join-Path $env:CODEX_HOME "skills"
} else {
    Join-Path $env:USERPROFILE ".codex\skills"
}
New-Item -ItemType Directory -Force -Path $skillsDir | Out-Null
git clone https://github.com/chengqaq1017/whut-student-ppt.git `
    (Join-Path $skillsDir "whut-student-ppt")
```

macOS / Linux：

```bash
skills_dir="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$skills_dir"
git clone https://github.com/chengqaq1017/whut-student-ppt.git \
  "$skills_dir/whut-student-ppt"
```

若已经安装，可在对应目录中运行 `git pull` 更新。安装或更新后，建议新建一个 Codex 任务再使用。

## 使用

在提示词中显式调用该 skill，并尽量提供主题、场景、听众、演讲时长和已有材料。例如：

```text
使用 $whut-student-ppt，根据我提供的项目材料制作一份 10 分钟的中文答辩 PPT，
面向专业课教师，重点说明问题、方案、验证结果和下一步计划。
```

生成 `.pptx` 后，可在任意工作目录运行：

```bash
python <skill安装目录>/scripts/validate_pptx.py <演示文稿.pptx>
```

验证脚本只使用 Python 标准库，无需安装额外依赖。它会检查品牌图片是否在每页实际使用、是否保持原始比例和统一位置/尺寸，以及开篇与结尾是否包含必要的叙事信号。视觉质量仍需通过渲染后的图片或 PDF 逐页确认。

## 内容

- `SKILL.md`：技能说明与工作流程。
- `assets/whut-lockup.png`：武汉理工大学校徽校名横版标识。
- `references/`：叙事、内容与视觉规范。
- `scripts/validate_pptx.py`：检查每页是否实际使用校徽校名标识、品牌图形是否一致，以及开篇/结尾结构是否完整。

## 设计原则

- 全中文、蓝白配色、16:9 宽屏。
- 每页保留清晰的武汉理工大学校徽校名标识。
- 内容采用“总-分-总”叙事，优先用流程、时间线、对比和证据表达结论。
- 生成后必须渲染检查，避免文字溢出与版式遮挡。
