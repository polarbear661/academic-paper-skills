# Academic Paper Revision & Word Publishing Skills

面向科研工作者的两套**跨论文、跨期刊可复用 AI Skill**，适用于 **Antigravity / Claude Code / Codex** 等支持 `.agents/skills/` 规范的 AI 助手。

它们构成一条完整的「**内容返修质控 → 出版级 Word 交付**」流水线：

| Skill 名称 | 定位 | 核心能力 |
|---|---|---|
| [`academic-revision-sync`](./academic-revision-sync/) | **返修与三稿同步** | 权威底稿锁定、单一事实源（`master_facts.json`）与数字对照总账、正文/SI/回复信三稿联动、逐图目视核验图注、顶刊审稿回复信 12 条规范（原话 0 偏差、去 AI 腔、四步说服法、偏弱指标三明治语境法、就地嵌图）、一键自动审计脚本 |
| [`academic-docx-publish-audit`](./academic-docx-publish-audit/) | **Word 出版级导出与终审** | Markdown 一键转出版级 `.docx`（正文/SI/回复信三模式）、100% Word 原生 XML 上下标、三线表、审稿人批注框与删除线对照、320 DPI 控体积自动嵌图、Word XML 深度验收、`.docx`/`.xlsx`/`.pptx` 作者元数据无损统一 |

---

## 快速安装（课题组通用）

### 1. 安装 Skill 到本机全局目录

- **Windows（PowerShell）**：双击或在仓库目录右键运行：
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\install_windows.ps1
  ```
  *(或手动将 `academic-revision-sync` 与 `academic-docx-publish-audit` 两个文件夹复制到 `C:\Users\<你的用户名>\.agents\skills\`)*

- **macOS / Linux（Terminal）**：
  ```bash
  bash ./install_macos_linux.sh
  ```
  *(或手动将两个文件夹复制到 `~/.agents/skills/`)*

### 2. 安装可选 Python 依赖（仅 Word 导出与 XML 验收脚本需要）

`academic-revision-sync` 的审计脚本仅使用 Python 标准库（**零外部依赖**）；
若需使用 `academic-docx-publish-audit` 的 Word 导出与 XML 校验脚本，请安装：

```bash
pip install python-docx pillow
```

---

## 日常使用方式

安装后**无需死记命令**，新开对话后直接用自然语言描述任务即可自动触发：

- **论文返修与三稿同步**：
  > “按 `academic-revision-sync` 帮我做这轮返修：旧稿在 `v1/`，新模型结果在 `results_v2/`，审稿意见在 `review.md`。先锁定底稿和数字对照表，再同步改正文、SI 和回复信，并跑完一致性审计。”

- **导出出版级 Word 与投稿终审**：
  > “用 `academic-docx-publish-audit` 把三份 Markdown 导出成投稿 Word，SI 自动嵌入 `figs_si/` 里的图，所有 `.docx`/`.xlsx` 作者属性统一设为 `YourName`，并完成 XML 验收。”

---

## 更新方式

当仓库有新版本规范或脚本优化时，在本地仓库目录执行：

```bash
git pull
```

然后重新运行一次本机对应的安装脚本（`install_windows.ps1` 或 `install_macos_linux.sh`）即可覆盖更新。

---

## 目录结构

```text
academic-paper-skills/
├── README.md
├── .gitignore
├── install_windows.ps1
├── install_macos_linux.sh
├── academic-revision-sync/
│   ├── SKILL.md
│   ├── references/
│   │   ├── response_writing_protocol.md
│   │   └── compliance_and_sync_checklist.md
│   └── scripts/
│       └── audit_revision_sync.py
└── academic-docx-publish-audit/
    ├── SKILL.md
    ├── references/
    │   └── submission_final_checklist.md
    └── scripts/
        ├── md_to_academic_docx.py
        ├── audit_docx_xml.py
        └── patch_office_metadata.py
```
