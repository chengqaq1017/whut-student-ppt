# WHUT Student PPT Skill

用于生成武汉理工大学学生项目汇报、课程展示和研究分享 PPT 的 Codex skill。

## 内容

- `SKILL.md`：技能说明与工作流程。
- `assets/whut-lockup.png`：武汉理工大学校徽校名横版标识。
- `references/`：叙事、内容与视觉规范。
- `scripts/validate_pptx.py`：检查每页是否嵌入校徽校名标识，以及开篇/结尾结构是否完整。

## 使用方式

将本仓库中的 `whut-student-ppt` 目录安装到 Codex skills 目录后，在需要制作项目汇报或答辩 PPT 时调用该 skill。

## 设计原则

- 全中文、蓝白配色、16:9 宽屏。
- 每页保留清晰的武汉理工大学校徽校名标识。
- 内容采用“总-分-总”叙事，优先用流程、时间线、对比和证据表达结论。
- 生成后必须渲染检查，避免文字溢出与版式遮挡。
