# Student PPT Skill

用于将主题或已有材料整理为可直接演讲的学生演示文稿，适用于课程汇报、答辩、竞赛展示、项目汇报和研究分享。

该 skill 默认生成结构清晰的中文 PPTX，采用“总—分—总”叙事，强调证据链、可编辑内容和逐页渲染复核。未收到明确要求时，不添加学校、组织、徽标或个人身份信息。

> 仓库地址保留了历史路径名称，但安装后的 skill 名称和调用方式均为 `$student-ppt`。

## 使用 Codex 安装

在 Codex 中发送：

```text
请使用 $skill-installer 从 https://github.com/chengqaq1017/whut-student-ppt 安装这个 skill。
```

安装完成后，新建一个 Codex 任务，再使用 `$student-ppt`。

## 手动安装

### Windows PowerShell

```powershell
$skillsDir = if ($env:CODEX_HOME) {
    Join-Path $env:CODEX_HOME "skills"
} else {
    Join-Path $env:USERPROFILE ".codex\skills"
}

New-Item -ItemType Directory -Force -Path $skillsDir | Out-Null
git clone https://github.com/chengqaq1017/whut-student-ppt.git `
    (Join-Path $skillsDir "student-ppt")
```

### macOS / Linux

```bash
skills_dir="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$skills_dir"
git clone https://github.com/chengqaq1017/whut-student-ppt.git \
  "$skills_dir/student-ppt"
```

安装后请新建一个 Codex 任务，使 skill 被重新发现。

## 更新

Windows PowerShell：

```powershell
$skillPath = if ($env:CODEX_HOME) {
    Join-Path $env:CODEX_HOME "skills\student-ppt"
} else {
    Join-Path $env:USERPROFILE ".codex\skills\student-ppt"
}

git -C $skillPath pull --ff-only
```

macOS / Linux：

```bash
git -C "${CODEX_HOME:-$HOME/.codex}/skills/student-ppt" pull --ff-only
```

## 使用示例

```text
使用 $student-ppt，根据我提供的项目材料制作一份 10 分钟的中文答辩 PPT。
听众是专业课教师，重点说明问题、方案、验证结果和下一步计划。
```

建议同时提供：

- 主题和使用场景
- 目标听众
- 演讲时长或期望页数
- 已有材料、数据和引用来源
- 模板、品牌或配色要求（如有）

## 验证生成的 PPTX

```bash
python <skill安装目录>/scripts/validate_pptx.py <演示文稿.pptx>
```

若用户提供的品牌图片需要逐页出现：

```bash
python <skill安装目录>/scripts/validate_pptx.py \
  <演示文稿.pptx> --brand-image <品牌图片.png>
```

验证脚本使用 Python 标准库，检查 PPTX 文件结构、页面尺寸、开篇与结尾的叙事信号；指定品牌图片时，还会检查图片是否逐页使用、保持比例且位置一致。版式、对比度和可读性仍需通过渲染后的图片或 PDF 逐页确认。
